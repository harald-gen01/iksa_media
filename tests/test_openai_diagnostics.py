"""Los intentos externos conservan diagnóstico útil sin cuerpos sensibles."""

import json

import pytest

from produccion.agents.openai_executor import (
    OpenAIExecutionError,
    OpenAIExecutor,
    request_timeout,
    safe_diagnostic,
)
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.orchestration.engine import WorkflowEngine


class FakeAPIError(Exception):
    status_code = 400
    code = "invalid_request_error"
    request_id = "req_test-123"


def test_long_structured_roles_have_explicit_timeout():
    assert request_timeout("research_producer") == 900.0
    assert request_timeout("visual_producer") == 300.0
    assert request_timeout("claim_auditor") == 300.0
    assert request_timeout("music_producer") == 300.0
    assert request_timeout("writer") == 60.0


def test_safe_diagnostic_omits_remote_message():
    result = safe_diagnostic(FakeAPIError("secret remote body"))
    assert result == (
        "FakeAPIError;http=400;code=invalid_request_error;request=req_test-123"
    )
    assert "secret" not in result


def test_executor_exposes_only_safe_failure(tmp_path, monkeypatch):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    profile = ChannelProfile(name="Prueba")
    state = engine.store.create(
        ProjectState(
            title="Prueba",
            root=tmp_path / "video",
            channel_id=profile.channel_id,
            channel_profile=profile,
        )
    )
    settings = Settings(
        openai_api_key="test-only-key",
        openai_model_idea_producer="test-model",
    )
    executor = OpenAIExecutor(registry, settings)
    request = engine.prepare(
        state,
        "idea_producer",
        {"ideas": ["prueba"], "audience_context": "prueba"},
        executor,
    )

    async def fail(*args, **kwargs):
        raise FakeAPIError("secret remote body")

    monkeypatch.setattr("produccion.agents.openai_executor.Runner.run", fail)
    with pytest.raises(OpenAIExecutionError) as captured:
        executor.run(request)
    assert "secret" not in str(captured.value) + captured.value.diagnostic
    assert "http=400" in captured.value.diagnostic
    with pytest.raises(ValueError, match="Diagnóstico seguro"):
        engine.run(
            state.root,
            "idea_producer",
            {"ideas": ["prueba"], "audience_context": "prueba"},
            executor,
        )
    attempt = next((state.root / "10_manifiestos/ejecuciones").glob("*.json"))
    saved = json.loads(attempt.read_text(encoding="utf-8"))
    assert saved["diagnostic"].startswith("FakeAPIError;http=400")
    assert "secret" not in attempt.read_text(encoding="utf-8")

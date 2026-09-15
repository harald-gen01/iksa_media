"""El router registra un perfil y conserva el proveedor efectivo por tarea."""

import json

import pytest
from profile_helpers import PAYLOAD, profiled_project

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.gemini_executor import GeminiExecutionError, GeminiExecutor
from produccion.agents.openai_executor import OpenAIExecutor
from produccion.agents.router import ProviderRouter
from produccion.storage.execution_profiles import load_profile


def test_router_constructs_effective_provider_and_rejects_drift(tmp_path, monkeypatch):
    engine, state, settings, _ = profiled_project(tmp_path)
    router = ProviderRouter(engine.registry, settings)

    def fake(self, request):
        result = SimulatedExecutor(self.registry).run(request)
        return result.model_copy(update={"executor": request.executor, "model": request.model})

    monkeypatch.setattr(OpenAIExecutor, "run", fake)
    saved = engine.run(state.root, "idea_producer", PAYLOAD, router)
    assert next(iter(saved.tasks.values())).executor == "openai"
    assert isinstance(router.for_role(saved, "validator"), GeminiExecutor)
    settings.role_models["writer"] = settings.role_models["writer"].model_copy(
        update={"model": "different"}
    )
    with pytest.raises(ValueError, match="perfil fijado"):
        engine.run(state.root, "research_producer", None, router)
    assert load_profile(saved).roles["writer"].model == "test-model"


def test_gemini_failure_persists_unknown_without_retry(tmp_path, monkeypatch):
    from profile_helpers import RoutedFake, approve_brief

    engine, state, settings, profile = profiled_project(tmp_path)
    fake = RoutedFake(engine.registry, profile)
    engine.run(state.root, "idea_producer", PAYLOAD, fake)
    approve_brief(engine, engine.advance(state.root, fake))
    engine.run(state.root, "writer", None, fake)
    calls = []

    def fail(self, request):
        calls.append(request)
        raise GeminiExecutionError("gemini_timeout")

    monkeypatch.setattr(GeminiExecutor, "run", fail)
    router = ProviderRouter(engine.registry, settings)
    with pytest.raises(ValueError, match="sin resultado válido"):
        engine.run(state.root, "validator", None, router)
    with pytest.raises(ValueError, match="reintentar"):
        engine.run(state.root, "validator", None, router)
    assert len(calls) == 1
    path = state.root / "10_manifiestos/ejecuciones" / f"{calls[0].request_id}.json"
    assert json.loads(path.read_text())["status"] == "UNKNOWN_EXTERNAL_RESULT"


def test_router_blocks_commercial_real_before_call(tmp_path, monkeypatch):
    from produccion.domain.workflow_mode import WorkflowMode

    engine, state, settings, _ = profiled_project(tmp_path)
    state.workflow_mode = WorkflowMode.COMMERCIAL
    executor = ProviderRouter(engine.registry, settings).for_role(state, "idea_producer")
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No consumir"))
    with pytest.raises(ValueError, match="Hitos B–D"):
        engine.prepare(state, "idea_producer", PAYLOAD, executor)

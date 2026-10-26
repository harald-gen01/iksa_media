"""Reanudación, configuración y adaptador de modelos del Hito 7."""

import json
from types import SimpleNamespace

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.hito7_simulated import host
from produccion.agents.openai_executor import OpenAIExecutor
from produccion.config import Settings
from produccion.domain.hito7 import HostOutput
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.project_store import ProjectStore


def test_saved_response_is_reused_after_commit_failure(hito7_project, monkeypatch):
    registry, root, engine, executor = hito7_project(complete=False)
    save = engine.store.save
    monkeypatch.setattr(engine.store, "save", lambda *a, **kw: (_ for _ in ()).throw(OSError()))
    with pytest.raises(OSError):
        engine.run(root, "host_segments_writer", None, executor)
    monkeypatch.setattr(engine.store, "save", save)
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir modelo"))
    state = WorkflowEngine(registry).run(root, "host_segments_writer", None, executor)
    assert state.active_host_segments_id
    assert ProjectStore().verify(root)[1] == []


def test_hito7_journal_recovers(hito7_project, monkeypatch):
    registry, root, engine, executor = hito7_project(complete=False)
    monkeypatch.setattr(engine.store, "_commit", lambda *a: (_ for _ in ()).throw(OSError()))
    with pytest.raises(OSError):
        engine.run(root, "music_producer", None, executor)
    state = ProjectStore().recover(root)
    before = (root / "project.json").read_bytes()
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir modelo"))
    assert WorkflowEngine(registry).run(root, "music_producer", None, executor) == state
    assert (root / "project.json").read_bytes() == before


def test_unknown_openai_result_needs_explicit_retry(hito7_project, monkeypatch):
    registry, root, engine, _ = hito7_project(real=True, complete=False)
    executor = SimulatedExecutor(registry)
    executor.name, executor.model = "openai", "test-model"
    monkeypatch.setattr(executor, "run", lambda _: (_ for _ in ()).throw(RuntimeError("secret")))
    with pytest.raises(ValueError, match="sin resultado válido"):
        engine.run(root, "music_producer", None, executor)
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir sin autorización"))
    with pytest.raises(ValueError, match="reintentar"):
        engine.run(root, "music_producer", None, executor)


def test_each_hito7_model_comes_from_model_env(tmp_path):
    variables = {
        "host_segments_writer": "OPENAI_MODEL_HOST_SEGMENTS_WRITER",
        "music_producer": "OPENAI_MODEL_MUSIC_PRODUCER",
        "packaging_producer": "OPENAI_MODEL_PACKAGING_PRODUCER",
        "metadata_producer": "OPENAI_MODEL_METADATA_PRODUCER",
    }
    (tmp_path / ".env").write_text("\n".join(f"{var}=wrong" for var in variables.values()))
    with pytest.raises(ValueError, match="HOST_SEGMENTS"):
        Settings.load(tmp_path, {}).model_for("host_segments_writer")
    (tmp_path / ".env_modelos").write_text(
        "\n".join(f"{var}=model-{role}" for role, var in variables.items())
    )
    settings = Settings.load(tmp_path, {})
    assert {role: settings.model_for(role) for role in variables} == {
        role: f"model-{role}" for role in variables
    }


def test_host_openai_contract_with_intercepted_provider(hito7_project, monkeypatch):
    registry, root, engine, _ = hito7_project(real=True, complete=False)
    executor = OpenAIExecutor(
        registry,
        Settings(
            openai_api_key="test-only-secret",
            openai_model_host_segments_writer="test-host-model",
        ),
    )
    calls = []

    async def fake_run(agent, input, max_turns, run_config):
        instructions, input = input[0]["content"][0]["text"], input[1]["content"]
        data = json.loads(input)
        assert agent.name == "host_segments_writer" and agent.output_type is HostOutput
        assert agent.model == "test-host-model" and max_turns == 1
        assert not agent.tools and not agent.handoffs and run_config.tracing_disabled
        assert "test-only-secret" not in input + instructions
        calls.append(data)
        return SimpleNamespace(final_output=host(data["input"]))

    monkeypatch.setattr("produccion.agents.openai_executor.Runner.run", fake_run)
    state = engine.run(root, "host_segments_writer", None, executor)
    assert len(calls) == 1 and state.active_host_segments_id
    assert engine.run(root, "host_segments_writer", None, executor) == state
    assert len(calls) == 1

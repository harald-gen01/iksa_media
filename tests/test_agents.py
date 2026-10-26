import json
from dataclasses import replace
from types import SimpleNamespace

import pytest
from agents import AgentOutputSchema
from pydantic import ValidationError
from typer.testing import CliRunner

from produccion.agents.contracts import IdeaOutput
from produccion.agents.executor import SimulatedExecutor
from produccion.agents.openai_executor import OpenAIExecutor
from produccion.agents.registry import AgentRegistry, catalog
from produccion.cli import app
from produccion.config import Settings, system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.event_log import EventLog
from produccion.storage.project_store import EVENTS, ProjectStore

PAYLOAD = {"ideas": ["Tema de prueba", "Otra idea"], "audience_context": "Público general"}


@pytest.fixture
def setup(tmp_path):
    registry = AgentRegistry(system_root())
    store = ProjectStore()
    profile = ChannelProfile(name="Canal de prueba")
    state = store.create(
        ProjectState(
            title="Prueba de agente",
            root=tmp_path / "video",
            channel_id=profile.channel_id,
            channel_profile=profile,
        )
    )
    return state, registry, WorkflowEngine(registry, store)


def test_catalog_instructions_and_strict_output_schemas():
    registry = AgentRegistry(system_root())
    assert len(registry.specs) == 25
    files = {
        p.relative_to(system_root()).as_posix()
        for p in (system_root() / "agentes").rglob("*.md")
        if p.name != "README.md"
    }
    assert {s.instructions_path for s in registry.specs.values()} == files
    for spec in registry.specs.values():
        assert registry.instructions(spec.agent_id).strip()
        assert spec.output_type.model_json_schema()["additionalProperties"] is False
        if spec.execution == "model":
            schema = AgentOutputSchema(spec.output_type).json_schema()
            assert schema["additionalProperties"] is False


def test_registry_rejects_missing_duplicate_and_external_paths(tmp_path):
    spec = catalog()[0]
    with pytest.raises(ValueError, match="duplicado"):
        AgentRegistry(system_root(), [spec, spec])
    with pytest.raises(ValueError, match="ausentes"):
        AgentRegistry(tmp_path, [spec])
    with pytest.raises(ValueError, match="fuera"):
        AgentRegistry(system_root(), [replace(spec, instructions_path="/etc/hosts")])


def test_valid_output_transaction_and_repeat_without_execution(setup):
    state, registry, engine = setup
    executor = SimulatedExecutor(registry)
    saved = engine.run(state.root, "idea_producer", PAYLOAD, executor)
    assert saved.stage == WorkflowState.RESEARCH
    assert len(saved.artifacts) == len(saved.tasks) == 1
    artifact = next(iter(saved.artifacts.values()))
    data = json.loads((state.root / artifact.path).read_text())
    assert data["executor"] == "simulated"
    assert "SIMULACIÓN" in data["output"]["initial_hypothesis"]
    assert engine.store.verify(state.root)[1] == []

    def should_not_run(request):
        pytest.fail("No debe ejecutar una tarea terminada")

    executor.run = should_not_run
    before = (state.root / "project.json").read_bytes()
    assert engine.run(state.root, "idea_producer", PAYLOAD, executor) == saved
    assert (state.root / "project.json").read_bytes() == before
    assert len(EventLog(state.root / EVENTS).read()) == 2


@pytest.mark.parametrize("failure", ["missing", "extra", "wrong_request", "wrong_agent"])
def test_invalid_output_preserves_manifest_and_artifacts(setup, failure):
    state, registry, engine = setup
    base = SimulatedExecutor(registry)

    class InvalidExecutor(SimulatedExecutor):
        def run(self, request):
            result = base.run(request)
            if failure == "missing":
                del result.output["central_question"]
            elif failure == "extra":
                result.output["approve_script"] = True
            elif failure == "wrong_request":
                result.request_id = "f" * 64
            else:
                result.agent_id = "writer"
            return result

    before = (state.root / "project.json").read_bytes()
    with pytest.raises(ValueError, match="rechazada"):
        engine.run(state.root, "idea_producer", PAYLOAD, InvalidExecutor(registry))
    assert (state.root / "project.json").read_bytes() == before
    assert sorted(path.name for path in (state.root / "01_investigacion").iterdir()) == [
        "aportes",
        "fuentes",
    ]
    assert engine.store.load(state.root).stage == WorkflowState.IDEA


def test_invalid_input_does_not_invoke_executor(setup):
    state, registry, engine = setup
    executor = SimulatedExecutor(registry)
    executor.run = lambda _: pytest.fail("No debe llamar al proveedor")
    with pytest.raises(ValidationError):
        engine.run(state.root, "idea_producer", {"ideas": []}, executor)
    assert not (state.root / "10_manifiestos/ejecuciones").exists()


def test_stale_result_and_changed_instructions_rejected(setup, monkeypatch):
    state, registry, engine = setup
    executor = SimulatedExecutor(registry)
    request = engine.prepare(state, "idea_producer", PAYLOAD, executor)
    result = executor.run(request)
    updated = engine.store.save(state.model_copy(update={"title": "Nuevo título"}), 0)
    with pytest.raises(ValueError, match="obsoleta"):
        engine.apply_result(updated, request, result)
    monkeypatch.setattr(registry, "instruction_hash", lambda _: "f" * 64)
    with pytest.raises(ValueError, match="instrucciones cambiaron"):
        engine.apply_result(state, request, result)
    assert not engine.store.load(state.root).artifacts


@pytest.mark.parametrize(
    "stage",
    [
        WorkflowState.AWAITING_BRIEF_APPROVAL,
        WorkflowState.AWAITING_SCRIPT_APPROVAL,
        WorkflowState.PRODUCTION,
    ],
)
def test_checkpoints_and_other_stages_have_no_hito3_actions(setup, stage):
    state, registry, engine = setup
    hypothetical = state.model_copy(update={"stage": stage})
    assert engine.next_actions(hypothetical) == []
    with pytest.raises(ValueError, match="habilitado"):
        engine.prepare(hypothetical, "idea_producer", PAYLOAD, SimulatedExecutor(registry))


def test_unintegrated_agent_is_not_executable(setup):
    state, registry, engine = setup
    with pytest.raises(ValueError, match="habilitado"):
        engine.prepare(
            state, "writer", {"request": "Escribe", "artifacts": []}, SimulatedExecutor(registry)
        )


def test_ready_result_reused_when_save_failed(setup, monkeypatch):
    state, registry, engine = setup
    executor = SimulatedExecutor(registry)
    save = engine.store.save

    def interrupted(*args, **kwargs):
        raise OSError("interrupted")

    monkeypatch.setattr(engine.store, "save", interrupted)
    with pytest.raises(OSError):
        engine.run(state.root, "idea_producer", PAYLOAD, executor)
    monkeypatch.setattr(engine.store, "save", save)
    executor.run = lambda _: pytest.fail("La respuesta válida debe reutilizarse")
    assert (
        engine.run(state.root, "idea_producer", PAYLOAD, executor).stage == WorkflowState.RESEARCH
    )


def test_artifact_and_manifest_recovered_together(setup, monkeypatch):
    state, registry, engine = setup
    original = EventLog.append

    def interrupted(*args, **kwargs):
        raise OSError("interrupted")

    monkeypatch.setattr(EventLog, "append", interrupted)
    with pytest.raises(OSError):
        engine.run(state.root, "idea_producer", PAYLOAD, SimulatedExecutor(registry))
    monkeypatch.setattr(EventLog, "append", original)
    restored = engine.store.recover(state.root)
    assert restored.stage == WorkflowState.RESEARCH
    assert engine.store.verify(state.root)[1] == []
    assert len(restored.artifacts) == 1


def test_unknown_external_result_requires_explicit_retry(setup):
    state, registry, engine = setup

    class FailingExecutor:
        name = "openai"
        model = "test-model"
        calls = 0

        def model_for(self, agent_id):
            return self.model

        def run(self, request):
            self.calls += 1
            raise RuntimeError("secret-value")

    executor = FailingExecutor()
    with pytest.raises(ValueError, match="sin resultado válido") as error:
        engine.run(state.root, "idea_producer", PAYLOAD, executor)
    assert "secret-value" not in str(error.value)
    with pytest.raises(ValueError, match="reintentar"):
        engine.run(state.root, "idea_producer", PAYLOAD, executor)
    assert executor.calls == 1
    with pytest.raises(ValueError):
        engine.run(state.root, "idea_producer", PAYLOAD, executor, retry=True)
    assert executor.calls == 2
    assert len(list((state.root / "10_manifiestos/ejecuciones").glob("*.json"))) == 2


def test_openai_adapter_contract_and_isolation(setup, monkeypatch):
    state, registry, engine = setup
    with pytest.raises(ValueError, match="Configura"):
        OpenAIExecutor(registry, Settings())
    settings = Settings(
        openai_api_key="test-only-key",
        openai_model_idea_producer="test-configured-model",
    )
    executor = OpenAIExecutor(registry, settings)
    request = engine.prepare(state, "idea_producer", PAYLOAD, executor)
    simulated = SimulatedExecutor(registry).run(request)

    async def fake_run(agent, input, max_turns, run_config):
        input_items = input
        instructions, input = input[0]["content"][0]["text"], input[1]["content"]
        # Solo las instrucciones llevan punto de guardado en la caché explícita.
        assert input_items[0]["content"][0]["prompt_cache_breakpoint"] == {"mode": "explicit"}
        assert agent.model_settings.prompt_cache_options == {"mode": "explicit", "ttl": "30m"}
        assert agent.name == "idea_producer"
        assert agent.output_type is IdeaOutput
        assert not agent.tools and not agent.handoffs
        assert agent.model == "test-configured-model"
        assert run_config.tracing_disabled and not run_config.trace_include_sensitive_data
        assert max_turns == 1
        assert "test-only-key" not in input + instructions
        assert json.loads(input)["channel_profile"]["name"] == state.channel_profile.name
        return SimpleNamespace(final_output=IdeaOutput.model_validate(simulated.output))

    monkeypatch.setattr("produccion.agents.openai_executor.Runner.run", fake_run)
    result = executor.run(request)
    assert result.executor == "openai"
    assert result.model == settings.model_for("idea_producer")
    assert result.request_id == request.request_id


def test_cli_simulated_execution(setup, tmp_path):
    state, _, _ = setup
    payload = tmp_path / "input.json"
    payload.write_text(json.dumps(PAYLOAD))
    result = CliRunner().invoke(
        app,
        [
            "agente",
            "ejecutar",
            "--id",
            "idea_producer",
            "--ruta",
            str(state.root),
            "--entrada",
            str(payload),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Ejecutor: simulado" in result.output
    assert "Etapa: RESEARCH" in result.output

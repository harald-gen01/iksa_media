import pytest
from typer.testing import CliRunner

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.cli import app
from produccion.config import system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine


def approval_checkpoint(tmp_path, checkpoint):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    profile = ChannelProfile(name="Canal de pruebas")
    state = engine.store.create(
        ProjectState(
            title="Aprobación no interactiva",
            root=tmp_path / "video",
            channel_id=profile.channel_id,
            channel_profile=profile,
        )
    )
    executor = SimulatedExecutor(registry)
    engine.run(
        state.root,
        "idea_producer",
        {"ideas": ["Idea simulada"], "audience_context": "Prueba"},
        executor,
    )
    state = engine.advance(state.root, executor)
    if checkpoint == "guion":
        brief = state.artifacts[state.active_brief_id]
        engine.record_approval(
            state.root, "brief", brief.version, brief.sha256, "usuario", state.revision
        )
        state = engine.advance(state.root, executor)
    return engine, state


@pytest.mark.parametrize(
    ("checkpoint", "expected_stage"),
    [("brief", WorkflowState.WRITING), ("guion", WorkflowState.PRODUCTION)],
)
def test_confirmar_registers_approval_without_prompt(tmp_path, checkpoint, expected_stage):
    engine, state = approval_checkpoint(tmp_path, checkpoint)
    key = engine.approval_target(state, checkpoint)
    artifact = state.artifacts[key]
    result = CliRunner().invoke(
        app,
        [
            "aprobar",
            checkpoint,
            "--ruta",
            str(state.root),
            "--version",
            str(artifact.version),
            "--sha256",
            artifact.sha256,
            "--confirmar",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "¿Apruebas" not in result.output
    assert engine.store.load(state.root).stage == expected_stage

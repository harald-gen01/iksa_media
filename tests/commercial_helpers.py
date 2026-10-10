"""Escenarios comerciales locales; la aprobación manual solo acorta los escenarios."""

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.engine import WorkflowEngine


def commercial_flow(tmp_path, executor_type=SimulatedExecutor):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    profile = ChannelProfile(name="Prueba comercial")
    state = engine.store.create(
        ProjectState(
            title="Prueba comercial",
            root=tmp_path / "comercial",
            channel_id=profile.channel_id,
            channel_profile=profile,
            workflow_mode=WorkflowMode.COMMERCIAL,
        )
    )
    executor = executor_type(registry)
    engine.run(
        state.root,
        "idea_producer",
        {
            "ideas": ["Prueba local"],
            "audience_context": "Prueba sin APIs",
        },
        executor,
    )
    engine.advance(state.root, executor)
    return engine, state.root, executor


def approve_brief(engine, root):
    state = engine.store.load(root)
    brief = state.artifacts[state.active_brief_id]
    return engine.record_approval(
        root, "brief", brief.version, brief.sha256, "usuario de prueba", state.revision
    )


def awaiting_commercial_audit(tmp_path, executor_type=SimulatedExecutor):
    engine, root, executor = commercial_flow(tmp_path, executor_type)
    approve_brief(engine, root)
    engine.run(root, "writer", None, executor)
    engine.run(root, "validator", None, executor)
    return engine, root, executor

"""Flujo multiproveedor sin red para pruebas de persistencia."""

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import OPENAI_MODEL_FIELDS, Settings, system_root
from produccion.domain.execution_profile import build_profile
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.execution_profiles import ensure_profile

PAYLOAD = {"ideas": ["Prueba"], "audience_context": "Prueba"}


def profiled_project(tmp_path, *, simulated=False):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    channel = ChannelProfile(name="Prueba")
    state = engine.store.create(
        ProjectState(
            title="Prueba",
            root=tmp_path / "video",
            channel_id=channel.channel_id,
            channel_profile=channel,
        )
    )
    settings = Settings(
        role_models={
            role: {
                "provider": "gemini" if role in ("validator", "claim_auditor") else "openai",
                "model": "test-model",
            }
            for role in OPENAI_MODEL_FIELDS
        },
        openai_api_key="test-key",
        gemini_api_key="test-key",
        production_review_model="test-model",
    )
    profile = build_profile(state, registry, settings, simulated=simulated)
    state = ensure_profile(state, profile, engine.store)
    return engine, state, settings, profile


class RoutedFake:
    def __init__(self, registry, profile):
        self.registry, self.profile = registry, profile

    def for_role(self, state, role):
        executor = SimulatedExecutor(self.registry)
        executor.name, executor.model = (
            self.profile.roles[role].provider,
            self.profile.roles[role].model,
        )
        original = executor.run

        def run(request):
            result = original(request)
            if role == "research_producer":
                result.web_sources = ["https://example.invalid/demo"]
            if role == "claim_auditor":
                from produccion.domain.source_retrieval import SourceRetrieval

                result.source_retrievals = [
                    SourceRetrieval(url="https://example.invalid/demo", status="retrieved")
                ]
            return result

        executor.run = run
        return executor


def approve_brief(engine, state):
    key = engine.approval_target(state, "brief")
    ref = state.artifacts[key]
    return engine.record_approval(
        state.root, "brief", ref.version, ref.sha256, "prueba", state.revision
    )

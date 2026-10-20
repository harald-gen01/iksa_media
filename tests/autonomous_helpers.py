"""Motor comercial con proveedores ficticios y política de consumo registrada."""

from consumption_helpers import policy
from profile_helpers import PAYLOAD, RoutedFake

from produccion.agents.registry import AgentRegistry
from produccion.config import OPENAI_MODEL_FIELDS, Settings, system_root
from produccion.domain.execution_profile import build_profile
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.execution_profiles import ensure_profile


class EditorialScenario(RoutedFake):
    def __init__(self, registry, profile, verdicts=("APROBADO",), audit_failures=()):
        super().__init__(registry, profile)
        self.verdicts, self.audit_failures = verdicts, set(audit_failures)
        self.requests = []

    def for_role(self, state, role):
        executor = super().for_role(state, role)
        executor.verdicts = self.verdicts
        original = executor.run

        def run(request):
            self.requests.append(request)
            result = original(request)
            if role == "claim_auditor" and state.validator_round in self.audit_failures:
                result.output["claims"][0]["verdict"] = "SIN_RESPALDO"
                result.output["overall_verdict"] = "RECHAZADO"
            return result

        executor.run = run
        return executor


def real_editorial(
    tmp_path, monkeypatch, *, verdicts=("APROBADO",), audit_failures=(), image_model=None
):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    channel = ChannelProfile(name="Prueba de autonomía")
    state = engine.store.create(
        ProjectState(
            title="Prueba sin red",
            root=tmp_path / "comercial",
            channel_id=channel.channel_id,
            channel_profile=channel,
            workflow_mode="comercial_automatico",
        )
    )
    settings = Settings(
        elevenlabs_model_id="test-audio",
        openai_model_image_generator=image_model,
        role_models={
            role: {
                "provider": "gemini" if role in ("validator", "claim_auditor") else "openai",
                "model": "test-review" if role in ("validator", "claim_auditor") else "test-author",
            }
            for role in OPENAI_MODEL_FIELDS
        },
        production_review_model="test-review",
    )
    profile = build_profile(state, registry, settings)
    state = ensure_profile(state, profile, engine.store)
    state = policy(state.root)
    router = EditorialScenario(registry, profile, verdicts, audit_failures)
    engine.run(state.root, "idea_producer", PAYLOAD, router)
    state = engine.advance(state.root, router)
    ref = state.artifacts[state.active_brief_id]
    engine.record_approval(state.root, "brief", ref.version, ref.sha256, "usuario", state.revision)
    return engine, state.root, router

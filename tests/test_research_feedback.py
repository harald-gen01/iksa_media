"""Un brief con URLs no consultadas vuelve a Investigación con diagnóstico, sin bloquear."""

from autonomous_helpers import EditorialScenario
from consumption_helpers import policy
from profile_helpers import PAYLOAD

from produccion.agents.registry import AgentRegistry
from produccion.config import OPENAI_MODEL_FIELDS, Settings, system_root
from produccion.domain.execution_profile import build_profile
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.execution_profiles import ensure_profile

REAL = "https://example.invalid/demo"
GUESSED = "https://example.invalid/reconstruida.pdf"


class GuessingResearch(EditorialScenario):
    """La primera investigación cita una URL que no consultó; las siguientes, no."""

    def for_role(self, state, role):
        executor = super().for_role(state, role)
        original = executor.run

        def run(request):
            result = original(request)
            if role == "research_producer":
                first = "diagnosis" not in request.input or not request.input["diagnosis"]
                result.output["fuentes"][0]["url"] = GUESSED if first else REAL
                result.web_sources = ["https://example.invalid/otra"] if not first else [REAL]
            return result

        executor.run = run
        return executor


def project(tmp_path):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    channel = ChannelProfile(name="Prueba")
    state = engine.store.create(
        ProjectState(
            title="Prueba",
            root=tmp_path / "video",
            channel_id=channel.channel_id,
            channel_profile=channel,
            workflow_mode="comercial_automatico",
        )
    )
    roles = {
        role: {
            "provider": "gemini" if role in ("validator", "claim_auditor") else "openai",
            "model": "test-review" if role in ("validator", "claim_auditor") else "test-author",
        }
        for role in OPENAI_MODEL_FIELDS
    }
    profile = build_profile(state, registry, Settings(role_models=roles, production_review_model="test"))
    state = ensure_profile(state, profile, engine.store)
    policy(state.root)
    router = GuessingResearch(registry, profile)
    engine.run(state.root, "idea_producer", PAYLOAD, router)
    return engine, state.root, router


def test_unobserved_source_returns_to_research_and_then_is_accepted(tmp_path):
    engine, root, router = project(tmp_path)
    state = engine.run(root, "research_producer", None, router)
    assert state.stage == "RESEARCH" and state.active_brief_id is None
    report = artifact_document(state, state.active_diagnosis_id)
    assert state.artifacts[state.active_diagnosis_id].kind == "research_source_rejection"
    assert [f["url"] for f in report["failures"]] == [GUESSED]
    assert report["observed_urls"] == [REAL]

    state = engine.run(root, "research_producer", None, router)
    assert state.stage == "AWAITING_BRIEF_APPROVAL" and state.brief_version == 1
    research = [a for a in load_ledger(state).attempts if a.agent_id == "research_producer"]
    assert len(research) == 2 and len({a.work_key for a in research}) == 2

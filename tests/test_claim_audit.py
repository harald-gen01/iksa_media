"""Mapa factual independiente: cobertura numérica, fuentes y persistencia."""

import json

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine


def awaiting_audit(tmp_path, executor_type=SimulatedExecutor):
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    profile = ChannelProfile(name="Auditoría local")
    state = engine.store.create(
        ProjectState(
            title="Mapa factual",
            root=tmp_path / "video",
            channel_id=profile.channel_id,
            channel_profile=profile,
        )
    )
    executor = executor_type(registry)
    engine.run(
        state.root,
        "idea_producer",
        {"ideas": ["Prueba"], "audience_context": "Contrato local"},
        executor,
    )
    state = engine.advance(state.root, executor)
    artifact = state.artifacts[state.active_brief_id]
    engine.record_approval(
        state.root, "brief", artifact.version, artifact.sha256, "prueba", state.revision
    )
    engine.run(state.root, "writer", None, executor)
    engine.run(state.root, "validator", None, executor)
    return engine, state.root, executor


def test_claim_audit_maps_approved_script_and_repeats(audio_project, monkeypatch):
    audio, root, _ = audio_project(text="Apple reportó 55 millones en la simulación.")
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    state = engine.store.load(root)
    assert state.active_claim_audit_id == "mapa_afirmaciones_v001"
    artifact = state.artifacts[state.active_claim_audit_id]
    audit = json.loads((root / artifact.path).read_text())["output"]
    assert audit["overall_verdict"] == "APROBADO"
    assert audit["claims"][0]["source_ids"] == ["simulada"]
    before = (root / "project.json").read_bytes()
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir auditor"))
    assert engine.run(root, "claim_auditor", None, executor) == state
    assert (root / "project.json").read_bytes() == before


@pytest.mark.parametrize("failure", ["numeric_gap", "foreign_source", "wrong_url"])
def test_invalid_claim_map_never_advances(tmp_path, failure):
    class Invalid(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            if request.agent_id != "claim_auditor":
                return result
            claim = result.output["claims"][0]
            if failure == "numeric_gap":
                claim["script_excerpt"] = "Apple reportó"
            elif failure == "foreign_source":
                claim["source_ids"] = ["ausente"]
            else:
                claim["source_urls"] = ["https://example.invalid/otra"]
            return result

    engine, root, executor = awaiting_audit(tmp_path, Invalid)

    before = (root / "project.json").read_bytes()
    with pytest.raises(ValueError, match="claim_|numeric_claim"):
        engine.run(root, "claim_auditor", None, executor)
    state = engine.store.load(root)
    assert state.active_claim_audit_id is None
    assert (root / "project.json").read_bytes() == before


def test_rejected_audit_returns_to_writer_with_diagnosis(tmp_path):
    class Rejected(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            if request.agent_id == "claim_auditor":
                result.output["claims"][0]["verdict"] = "SIN_RESPALDO"
                result.output["overall_verdict"] = "RECHAZADO"
            return result

    engine, root, executor = awaiting_audit(tmp_path, Rejected)
    rejected = engine.run(root, "claim_auditor", None, executor)
    assert rejected.stage.value == "WRITING"
    payload = engine.build_payload(rejected, "writer")
    assert payload["claim_audit"]["artifact_id"] == rejected.active_claim_audit_id
    corrected = engine.run(root, "writer", None, executor)
    assert corrected.stage.value == "VALIDATING"
    assert corrected.active_claim_audit_id is None


def test_new_script_approval_invalidates_and_versions_derivatives(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)
    old = engine.store.load(root)
    old_cuts = old.active_cuts_id
    reopened = old.model_copy(deep=True)
    reopened.stage = WorkflowState.WRITING
    engine.store.save(reopened, old.revision)
    executor = SimulatedExecutor(audio.registry)
    engine.run(root, "writer", None, executor)
    engine.run(root, "validator", None, executor)
    checkpoint = engine.run(root, "claim_auditor", None, executor)
    script = checkpoint.artifacts[checkpoint.active_script_id]
    production = engine.record_approval(
        root, "guion", script.version, script.sha256, "prueba", checkpoint.revision
    )
    assert production.active_cuts_id is None
    assert old_cuts in production.artifacts
    recut = audio.cut(root)
    assert recut.active_cuts_id == "cortes_v002"
    assert recut.artifacts["v002_corte_001"].path == "03_cortes/v002_corte_001.txt"

"""Ciclo editorial completo hasta promoción o un brief que vuelve al usuario."""

import pytest
from autonomous_helpers import real_editorial

from produccion.orchestration.engine import WorkflowEngine
from produccion.storage.promotion_checks import validate_promotion


def test_rewrite_then_independent_audit_and_promotion(tmp_path, monkeypatch):
    engine, root, router = real_editorial(
        tmp_path, monkeypatch, verdicts=("REESCRIBIR", "APROBADO")
    )
    state = engine.advance(root, router)
    assert state.stage == "PRODUCTION" and state.script_version == 2
    assert state.validator_round == 2 and [a.checkpoint for a in state.approvals] == ["brief"]
    promotion = validate_promotion(state)
    assert promotion.execution == "real" and promotion.schema_version == 2
    assert promotion.script.executor == "openai" and promotion.diagnosis.executor == "gemini"
    assert promotion.claim_audit.executor == "gemini"
    assert promotion.execution_profile_sha256 == state.artifacts[state.execution_profile_id].sha256
    before = (root / "project.json").read_bytes()
    assert WorkflowEngine(engine.registry).advance(root, router) == state
    assert (root / "project.json").read_bytes() == before


def test_factual_rejection_delivers_both_diagnoses_to_writer(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch, audit_failures=(1,))
    state = engine.advance(root, router)
    assert state.stage == "PRODUCTION" and state.script_version == 2
    rewrite = [r for r in router.requests if r.agent_id == "writer"][1]
    assert rewrite.input["diagnosis"] is not None and rewrite.input["claim_audit"] is not None
    assert "RECHAZADO" in rewrite.input["claim_audit"]["content"]
    assert validate_promotion(state).validator_round == 2


@pytest.mark.parametrize("reason", ["validator", "claims"])
def test_exhaustion_requires_new_human_brief_without_fourth_round(tmp_path, monkeypatch, reason):
    verdicts = (
        ("REESCRIBIR", "REESCRIBIR", "REPLANTEAR") if reason == "validator" else ("APROBADO",)
    )
    failures = (1, 2, 3) if reason == "claims" else ()
    engine, root, router = real_editorial(
        tmp_path, monkeypatch, verdicts=verdicts, audit_failures=failures
    )
    state = engine.advance(root, router)
    assert state.stage == "AWAITING_BRIEF_APPROVAL" and state.brief_version == 2
    assert state.validator_round == 3 and state.active_promotion_id is None
    assert len([r for r in router.requests if r.agent_id == "validator"]) == 3
    calls = len(router.requests)
    assert engine.advance(root, router) == state and len(router.requests) == calls
    with pytest.raises(ValueError):
        engine.run(root, "writer", None, router)
    ref = state.artifacts[state.active_brief_id]
    reset = engine.record_approval(
        root, "brief", ref.version, ref.sha256, "usuario", state.revision
    )
    assert reset.editorial_cycle == 2 and reset.validator_round == 0
    router.verdicts, router.audit_failures = ("APROBADO",), set()
    assert engine.advance(root, router).script_version == 4


def test_third_round_observations_promotes_without_fourth(tmp_path, monkeypatch):
    engine, root, router = real_editorial(
        tmp_path, monkeypatch, verdicts=("REESCRIBIR", "REESCRIBIR", "APROBADO CON OBSERVACIONES")
    )
    state = engine.advance(root, router)
    assert state.stage == "PRODUCTION" and validate_promotion(state).validator_round == 3

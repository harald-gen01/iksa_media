"""Rechazar permisos fabricados, cambios de modo y evidencia obsoleta."""

import pytest
from commercial_helpers import approve_brief, awaiting_commercial_audit, commercial_flow

from produccion.domain.models import ApprovalRecord
from produccion.domain.states import WorkflowState as S
from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.invalidation import invalidate_script_derivatives
from produccion.storage.authorization import require_authorized_input
from produccion.storage.project_store import digest
from produccion.storage.promotion_checks import validate_promotion


def test_store_rejects_mode_change_and_bypass(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    state = engine.store.load(root)
    with pytest.raises(ValueError, match="modo"):
        engine.store.save(
            state.model_copy(update={"workflow_mode": WorkflowMode.SUPERVISED}), state.revision
        )
    with pytest.raises(ValueError, match="aprobación"):
        engine.store.save(state.model_copy(update={"stage": S.WRITING}), state.revision)
    approve_brief(engine, root)
    state = engine.run(root, "writer", None, executor)
    candidate = state.model_copy(update={"stage": S.PRODUCTION})
    with pytest.raises(ValueError, match="auditoría"):
        engine.store.save(candidate, state.revision)


@pytest.mark.parametrize("change", ["sha", "cycle", "policy", "source_hash", "project"])
def test_promotion_tampering_even_with_updated_record_hash(tmp_path, change):
    engine, root, executor = awaiting_commercial_audit(tmp_path)
    state = engine.run(root, "claim_auditor", None, executor)
    record = state.artifacts[state.active_promotion_id]
    promotion = validate_promotion(state).model_dump(mode="json")
    if change == "sha":
        promotion["script"]["sha256"] = "0" * 64
    elif change == "cycle":
        promotion["editorial_cycle"] += 1
    elif change == "policy":
        promotion["policy_id"] = "sin-revisiones"
    elif change == "source_hash":
        promotion["diagnosis"]["instruction_sha256"] = "0" * 64
    else:
        promotion["project_id"] = "00000000-0000-0000-0000-000000000000"
    import json

    content = json.dumps(promotion)
    candidate = state.model_copy(deep=True)
    candidate.artifacts[state.active_promotion_id].sha256 = digest(content.encode())
    with pytest.raises(ValueError):
        validate_promotion(candidate, {record.path: content})
    with pytest.raises(ValueError, match="aprobado"):
        engine.store.save(candidate, state.revision, {record.path: content})


def test_missing_promotion_blocks_consumers_and_control(tmp_path):
    engine, root, executor = awaiting_commercial_audit(tmp_path)
    state = engine.run(root, "claim_auditor", None, executor)
    path = root / state.artifacts[state.active_promotion_id].path
    original = path.read_bytes()
    path.unlink()
    with pytest.raises(OSError):
        require_authorized_input(state, state.active_script_id)
    _, report = ControlCoordinator().validate(root)
    assert report.verdict == "BLOCKED"
    path.write_bytes(original)
    assert engine.store.verify(root)[1] == []


def test_new_script_invalidates_promotion_preserves_history(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    approve_brief(engine, root)
    state = engine.advance(root, executor)
    original = {
        key: (root / a.path).read_bytes()
        for key, a in state.artifacts.items()
        if a.status != "pending"
    }
    old_promotion, old_cuts = state.active_promotion_id, state.active_cuts_id
    candidate = state.model_copy(deep=True)
    invalidate_script_derivatives(candidate)
    candidate.stage = S.WRITING
    engine.store.save(candidate, state.revision)
    second = engine.advance(root, executor)
    assert second.active_promotion_id != old_promotion and second.active_cuts_id != old_cuts
    assert second.script_version == 2
    assert all(
        (root / second.artifacts[key].path).read_bytes() == body for key, body in original.items()
    )
    assert [a.checkpoint for a in second.approvals] == ["brief"]


def test_cannot_record_human_script_approval_in_commercial_mode(tmp_path):
    engine, root, executor = awaiting_commercial_audit(tmp_path)
    state = engine.run(root, "claim_auditor", None, executor)
    candidate = state.model_copy(deep=True)
    script = candidate.artifacts[candidate.active_script_id]
    candidate.approvals.append(
        ApprovalRecord(
            checkpoint="guion",
            artifact_id=candidate.active_script_id,
            version=script.version,
            sha256=script.sha256,
            approved_by="robot",
        )
    )
    with pytest.raises(ValueError, match="aprobación humana"):
        engine.store.save(candidate, state.revision)

"""La enmienda conserva su autoría y obliga a una auditoría nueva."""

import pytest
from autonomous_helpers import real_editorial
from commercial_helpers import approve_brief, commercial_flow

from produccion.orchestration.script_amendment import adopt_manual_script
from produccion.storage.promotion_checks import validate_promotion


@pytest.mark.parametrize("real", [False, True])
def test_promoted_text_edit_invalidates_and_reaudits_without_validator(tmp_path, monkeypatch, real):
    if real:
        engine, root, executor = real_editorial(tmp_path, monkeypatch)
    else:
        engine, root, executor = commercial_flow(tmp_path)
        approve_brief(engine, root)
    state = engine.advance(root, executor)
    old_script, old_promotion, old_cuts = (
        state.active_script_id,
        state.active_promotion_id,
        state.active_cuts_id,
    )
    ref = state.artifacts[f"guion_aprobado_v{state.script_version:03d}"]
    path = root / ref.path
    original = path.read_bytes()
    path.write_bytes(original + "Precisión humana sin cifras nuevas.\n".encode())
    assert engine.store.verify(root)[1]
    with pytest.raises(ValueError):
        engine.advance(root, executor)
    amended = adopt_manual_script(root)
    assert amended.stage == "AUDITING_CLAIMS"
    assert amended.validator_round == state.validator_round
    assert amended.active_promotion_id is None and amended.active_cuts_id is None
    assert path.read_bytes() == original
    final = engine.advance(root, executor)
    promotion = validate_promotion(final)
    assert (
        promotion.script.agent_id == "usuario_checkpoint" and promotion.script.executor == "local"
    )
    assert promotion.writer_origin.artifact_id == old_script
    assert promotion.diagnosis.artifact_id == state.active_diagnosis_id
    assert old_promotion in final.artifacts and old_cuts in final.artifacts
    assert final.validator_round == state.validator_round
    assert [a.checkpoint for a in final.approvals] == ["brief"]


def test_amendment_on_third_round_does_not_create_fourth_validation(tmp_path, monkeypatch):
    engine, root, router = real_editorial(
        tmp_path, monkeypatch, verdicts=("REESCRIBIR", "REESCRIBIR", "APROBADO")
    )
    state = engine.advance(root, router)
    path = root / state.artifacts[state.active_script_id + "_lectura"].path
    path.write_text(path.read_text() + "Enmienda humana.\n")
    adopt_manual_script(root)
    state = engine.advance(root, router)
    assert state.validator_round == 3 and state.stage == "PRODUCTION"
    assert len([r for r in router.requests if r.agent_id == "validator"]) == 3

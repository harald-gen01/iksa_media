"""El brief comercial se autoriza por política, sin aprobación humana."""

import pytest
from commercial_helpers import commercial_flow
from consumption_helpers import policy

from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.brief_authorization import authorize_brief
from produccion.orchestration.document_evidence import SourceEvidenceFailure
from produccion.storage.authorization import (
    artifact_document,
    require_authorized_input,
    technical_brief_authorization,
)


def test_authorization_opens_editorial_without_human_record(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    state = authorize_brief(engine.store, engine.store.load(root), "simulada")
    assert state.stage == "WRITING" and state.editorial_cycle == 1
    assert not state.approvals
    document = artifact_document(state, "autorizacion_" + state.active_brief_id)
    brief = state.artifacts[state.active_brief_id]
    assert document["authority"] == "commercial_policy"
    assert (document["brief_version"], document["brief_sha256"]) == (brief.version, brief.sha256)
    assert [action.agent_id for action in engine.next_actions(state)] == ["writer"]
    assert not engine.store.verify(root)[1]


def test_authorization_is_bound_to_mode_stage_and_brief_hash(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    pending = engine.store.load(root)
    supervised = pending.model_copy(update={"workflow_mode": WorkflowMode.SUPERVISED})
    with pytest.raises(ValueError, match="modo comercial"):
        authorize_brief(engine.store, supervised, "simulada")
    state = authorize_brief(engine.store, pending, "simulada")
    with pytest.raises(ValueError, match="pendiente de autorización"):
        authorize_brief(engine.store, state, "simulada")
    assert technical_brief_authorization(state, state.active_brief_id)
    changed = state.model_copy(deep=True)
    changed.artifacts[changed.active_brief_id].sha256 = "0" * 64
    assert not technical_brief_authorization(changed, changed.active_brief_id)
    with pytest.raises(ValueError, match="Falta aprobación humana"):
        require_authorized_input(changed, changed.active_brief_id)


def test_real_authorization_requires_source_preflight(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=3)
    failure = SourceEvidenceFailure(
        [{"source_id": "S1", "url": "https://example.com/a.pdf", "reason": "PDF_PAGE_LIMIT"}]
    )
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.prepare_evidence",
        lambda *args, **kwargs: (_ for _ in ()).throw(failure),
    )
    state = authorize_brief(engine.store, state, "real")
    assert state.stage == "RESEARCH" and state.editorial_cycle == 0
    assert "autorizacion_" + state.active_brief_id not in state.artifacts

"""La segunda tanda de Investigación se abre por política, sin autorización humana."""

import pytest
from commercial_helpers import commercial_flow
from consumption_helpers import policy

from produccion.domain.automation import AutomationFailure
from produccion.orchestration.document_evidence import SourceEvidenceFailure
from produccion.orchestration.research_authorization import (
    policy_batch_if_exhausted,
    preflight_with_policy_batch,
)
from produccion.orchestration.research_preflight import (
    current_batch,
    reject_candidate,
    reports_for_cycle,
)
from produccion.storage.authorization import artifact_document

URL = "https://example.com/report.pdf"


def failure():
    return SourceEvidenceFailure([{"source_id": "S6", "url": URL, "reason": "PDF_PAGE_LIMIT"}])


def failing_preflight(monkeypatch):
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.prepare_evidence",
        lambda *args, **kwargs: (_ for _ in ()).throw(failure()),
    )


def test_exhausted_first_batch_opens_second_without_human(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=2)
    failing_preflight(monkeypatch)
    state = reject_candidate(engine.store, state, failure())
    assert policy_batch_if_exhausted(engine.store, state) is state

    state = preflight_with_policy_batch(engine.store, state)
    assert state.stage == "RESEARCH" and current_batch(state) == 2
    assert reports_for_cycle(state) == [] and not state.approvals
    document = artifact_document(state, state.active_diagnosis_id)
    assert document["authorized_by"] == "commercial_policy"
    assert document["rejected_urls"] == [URL]


def test_second_batch_exhaustion_blocks_instead_of_inventing_sources(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=1)
    failing_preflight(monkeypatch)
    state = preflight_with_policy_batch(engine.store, state)
    assert current_batch(state) == 2
    with pytest.raises(AutomationFailure) as blocked:
        preflight_with_policy_batch(engine.store, state)
    assert blocked.value.block.code == "SOURCE_PREFLIGHT_EXHAUSTED"
    state = engine.store.load(root)
    assert current_batch(state) == 2 and policy_batch_if_exhausted(engine.store, state) is state


def test_resumed_exhausted_project_opens_policy_batch(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=1)
    with pytest.raises(AutomationFailure):
        reject_candidate(engine.store, state, failure())
    state = policy_batch_if_exhausted(engine.store, engine.store.load(root))
    assert current_batch(state) == 2 and state.stage == "RESEARCH"

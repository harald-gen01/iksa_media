"""Preflight de fuentes finito antes de exponer el Research Brief."""

import pytest
from commercial_helpers import commercial_flow
from consumption_helpers import policy

from produccion.domain.automation import AutomationBlock, AutomationFailure, AutomationState
from produccion.orchestration.consumption_budget import revision_limit
from produccion.orchestration.document_evidence import SourceEvidenceFailure
from produccion.orchestration.manual_source_recovery import resume_if_available
from produccion.orchestration.research_authorization import authorize_second_batch
from produccion.orchestration.research_preflight import (
    current_batch,
    ensure_attempt_available,
    preflight_brief,
    reject_candidate,
    reports_for_cycle,
)
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_policy


def failure(url="https://example.com/report.pdf"):
    return SourceEvidenceFailure(
        [
            {
                "source_id": "S6",
                "url": url,
                "reason": "PDF_PAGE_LIMIT",
            }
        ]
    )


def test_preflight_returns_to_research_and_stops_after_policy_limit(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=3)
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.prepare_evidence",
        lambda *args, **kwargs: (_ for _ in ()).throw(failure()),
    )

    state = preflight_brief(engine.store, state)
    assert state.stage == "RESEARCH" and len(reports_for_cycle(state)) == 1
    report = artifact_document(state, state.active_diagnosis_id)
    assert report["attempt"] == 1 and report["failures"][0]["reason"] == "PDF_PAGE_LIMIT"
    assert report["rejected_urls"] == ["https://example.com/report.pdf"]
    assert report["manual_download"] == {
        "directory": "01_investigacion/aportes/",
        "urls": ["https://example.com/report.pdf"],
        "instruction": "Descarga el PDF o HTML original y apórtalo en la carpeta indicada.",
    }

    state = reject_candidate(engine.store, state, failure())
    with pytest.raises(AutomationFailure, match="URLs pendientes para descarga manual"):
        reject_candidate(engine.store, state, failure())
    state = engine.store.load(root)
    assert state.stage == "RESEARCH" and len(reports_for_cycle(state)) == 3
    with pytest.raises(AutomationFailure) as exhausted:
        ensure_attempt_available(state)
    assert exhausted.value.block.code == "SOURCE_PREFLIGHT_EXHAUSTED"


def test_successful_preflight_preserves_checkpoint(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root)
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.prepare_evidence",
        lambda store, current, **kwargs: current,
    )
    result = preflight_brief(engine.store, state)
    assert result.stage == "AWAITING_BRIEF_APPROVAL"
    assert reports_for_cycle(result) == []


def test_repeated_url_is_rejected_without_acquisition(tmp_path, monkeypatch):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=3)
    source_url = "https://example.invalid/demo"
    state = reject_candidate(engine.store, state, failure(source_url))
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.prepare_evidence",
        lambda *args, **kwargs: pytest.fail("No adquirir una URL rechazada"),
    )
    state = preflight_brief(engine.store, state)
    report = artifact_document(state, state.active_diagnosis_id)
    assert report["failures"] == [
        {
            "source_id": "simulada",
            "url": source_url,
            "reason": "SOURCE_URL_PREVIOUSLY_REJECTED",
        }
    ]


def test_human_authorizes_only_one_additional_batch(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=3)
    state = reject_candidate(engine.store, state, failure())
    state = reject_candidate(engine.store, state, failure())
    with pytest.raises(AutomationFailure):
        reject_candidate(engine.store, state, failure())
    state = engine.store.load(root)

    state = authorize_second_batch(
        engine.store, state, authorized_by="usuario", reason="Continuar investigación"
    )
    assert current_batch(state) == 2 and reports_for_cycle(state) == []
    authorization = artifact_document(state, state.active_diagnosis_id)
    assert authorization["rejected_urls"] == ["https://example.com/report.pdf"]
    assert revision_limit(state, load_policy(state), "research_producer") == 5
    assert revision_limit(state, load_policy(state), "writer") == 3
    state.automation = AutomationState(
        status="blocked",
        execution="real",
        block=AutomationBlock(
            code="SOURCE_PREFLIGHT_EXHAUSTED",
            safe_message="Bloqueo histórico",
        ),
    )
    assert resume_if_available(engine.store, state, "real", True) == state
    with pytest.raises(ValueError, match="única tanda adicional"):
        authorize_second_batch(
            engine.store, state, authorized_by="usuario", reason="Tercera tanda"
        )

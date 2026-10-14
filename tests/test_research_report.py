"""Los dos informes de fuentes comparten memoria: ninguno borra lo que dijo el otro."""

import pytest
from commercial_helpers import commercial_flow
from consumption_helpers import policy
from test_research_feedback import GUESSED, REAL, project

from produccion.orchestration.consumption_budget import revision_limit
from produccion.orchestration.document_evidence import SourceEvidenceFailure
from produccion.orchestration.research_feedback import observed_urls
from produccion.orchestration.research_preflight import preflight_brief, reject_candidate
from produccion.orchestration.research_report import download_failures, feedback, known_failures
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_policy

BLOCKED = "https://bloqueado.example.com/informe.pdf"
LONG = "https://largo.example.com/anual.htm"


def failed(*pairs):
    return SourceEvidenceFailure(
        [
            {"source_id": f"S{number}", "url": url, "reason": reason}
            for number, (url, reason) in enumerate(pairs)
        ]
    )


def test_download_failures_keep_the_real_reason_and_skip_what_was_only_not_consulted():
    first = failed((BLOCKED, "SOURCE_HTTP_STATUS_403"), (LONG, "HTML_SIZE_LIMIT"))
    second = failed(
        (BLOCKED, "SOURCE_URL_PREVIOUSLY_REJECTED"), (GUESSED, "SOURCE_URL_NOT_OBSERVED")
    )
    reports = [{"failures": first.failures}, {"failures": second.failures}]
    assert download_failures(reports) == {
        BLOCKED: "SOURCE_HTTP_STATUS_403", LONG: "HTML_SIZE_LIMIT",
    }
    sources = [{"source_id": "A", "url": BLOCKED + "/"}, {"source_id": "B", "url": REAL}]
    brief = {"output": {"fuentes": sources}}
    assert [f["source_id"] for f in known_failures(brief, {BLOCKED})] == ["A"]


def test_feedback_lists_reasons_sites_to_avoid_and_only_usable_urls():
    reasons = {BLOCKED: "SOURCE_HTTP_STATUS_403", LONG: "HTML_SIZE_LIMIT"}
    report = feedback(None, reasons, observed={BLOCKED, REAL})
    assert report["rejected"] == [
        {"url": BLOCKED, "reason": "SOURCE_HTTP_STATUS_403"},
        {"url": LONG, "reason": "HTML_SIZE_LIMIT"},
    ]
    assert report["failed_hosts"] == ["bloqueado.example.com"]
    assert report["usable_urls"] == [REAL] and "usable_urls" in report["required_action"]


def test_the_return_for_an_unconsulted_url_carries_the_preflight_memory(tmp_path, monkeypatch):
    engine, root, router = project(tmp_path)
    earlier = [{"failures": failed((BLOCKED, "SOURCE_HTTP_STATUS_403")).failures}]
    monkeypatch.setattr(
        "produccion.orchestration.research_preflight.all_reports_for_cycle", lambda _: earlier
    )
    state = engine.run(root, "research_producer", None, router)
    report = artifact_document(state, state.active_diagnosis_id)
    assert state.artifacts[state.active_diagnosis_id].kind == "research_source_rejection"
    assert [f["url"] for f in report["failures"]] == [GUESSED]
    assert report["rejected"] == [{"url": BLOCKED, "reason": "SOURCE_HTTP_STATUS_403"}]
    assert report["failed_hosts"] == ["bloqueado.example.com"]
    assert report["candidate"]["fuentes"][0]["url"] == GUESSED
    assert REAL in report["usable_urls"] and BLOCKED not in report["usable_urls"]
    assert REAL in observed_urls(state)
    limits = load_policy(state)
    assert revision_limit(state, limits, "research_producer") == 4
    assert revision_limit(state, limits, "writer") == 3


def test_preflight_report_tells_what_is_usable_and_still_checks_the_other_sources(
    tmp_path, monkeypatch
):
    engine, root, _ = commercial_flow(tmp_path)
    state = policy(root, max_attempts_per_work=3)
    source = "https://example.invalid/demo"
    state = reject_candidate(engine.store, state, failed((BLOCKED, "SOURCE_TIMEOUT")))
    seen = []

    def acquire(store, current, **options):
        seen.append(options["known_failures"])
        raise failed((source, "SOURCE_CONNECTION_FAILED"))

    monkeypatch.setattr("produccion.orchestration.research_preflight.prepare_evidence", acquire)
    state = preflight_brief(engine.store, state)
    report = artifact_document(state, state.active_diagnosis_id)
    assert seen == [[]] and report["attempt"] == 2
    assert {r["url"]: r["reason"] for r in report["rejected"]} == {
        BLOCKED: "SOURCE_TIMEOUT", source: "SOURCE_CONNECTION_FAILED",
    }
    assert report["failed_hosts"] == ["bloqueado.example.com", "example.invalid"]
    assert report["rejected_urls"] == sorted([BLOCKED, source])
    with pytest.raises(Exception, match="agotó 3 intentos"):
        reject_candidate(engine.store, state, failed((LONG, "HTML_SIZE_LIMIT")))

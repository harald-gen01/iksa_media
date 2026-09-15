"""Snapshots ligados a recibo de consumo, tarea editorial y promoción."""

import json

import httpx
import pytest
from autonomous_helpers import real_editorial
from document_helpers import DocumentFetcher, text_pdf
from gemini_helpers import response_body

from produccion.agents.gemini_executor import GeminiExecutor
from produccion.config import Settings
from produccion.domain.automation import AutomationFailure
from produccion.integrations.source_fetch import SourceFetcher
from produccion.orchestration.claims import simulated_audit
from produccion.orchestration.document_evidence import evidence_id
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.promotion_checks import validate_promotion


def test_document_audit_promotes_and_replays_without_consuming_again(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    engine.run(root, "writer", None, router)
    engine.run(root, "validator", None, router)
    fetcher, calls = DocumentFetcher(text_pdf()), []
    monkeypatch.setattr(SourceFetcher, "fetch", lambda self, url, **kw: fetcher.fetch(url, **kw))

    def transport(request):
        calls.append(request)
        state = engine.store.load(root)
        result = simulated_audit(engine.build_payload(state, "claim_auditor"))
        assert not json.loads(request.content).get("tools")
        return httpx.Response(200, json=response_body(result.model_dump(mode="json")))

    settings = Settings(
        gemini_api_key="fake-key",
        role_models={
            "claim_auditor": {"provider": "gemini", "model": "test-review"},
        },
    )
    executor = GeminiExecutor(
        engine.registry,
        settings,
        http_client=httpx.Client(transport=httpx.MockTransport(transport)),
    )
    before = load_ledger(engine.store.load(root))
    state = engine.run(root, "claim_auditor", None, executor)
    validate_promotion(state)
    assert state.stage == "PRODUCTION" and [a.checkpoint for a in state.approvals] == ["brief"]
    doc = artifact_document(state, state.active_claim_audit_id)
    assert evidence_id(state) in state.tasks[doc["request_id"]].input_artifacts
    assert len(load_ledger(state).attempts) == len(before.attempts) + 1
    assert engine.run(root, "claim_auditor", None, executor) == state
    assert fetcher.calls == len(calls) == 1


def test_download_failure_does_not_reserve_model_consumption(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    engine.run(root, "writer", None, router)
    engine.run(root, "validator", None, router)
    monkeypatch.setattr(SourceFetcher, "fetch", lambda *a, **kw: (_ for _ in ()).throw(OSError()))
    settings = Settings(
        gemini_api_key="fake-key",
        role_models={
            "claim_auditor": {"provider": "gemini", "model": "test-review"},
        },
    )
    executor = GeminiExecutor(engine.registry, settings, project_root=root)
    before = load_ledger(engine.store.load(root))
    with pytest.raises(AutomationFailure) as error:
        engine.run(root, "claim_auditor", None, executor)
    assert error.value.block.code == "SOURCE_EVIDENCE_BLOCKED"
    assert "simulada" in error.value.block.safe_message
    assert "https://example.invalid/demo" in error.value.block.safe_message
    assert "SOURCE_PROCESSING_FAILED" in error.value.block.safe_message
    assert load_ledger(engine.store.load(root)) == before

"""Gemini recibe exactamente los derivados locales, sin herramientas de búsqueda."""

import base64
import json

import httpx
import pytest
from commercial_helpers import awaiting_commercial_audit
from document_helpers import DocumentFetcher, text_pdf
from gemini_helpers import request_for, response_body

from produccion.agents.gemini_executor import GeminiExecutor
from produccion.domain.document_evidence import DocumentEvidence
from produccion.orchestration.claims import ClaimAuditCoordinator, simulated_audit
from produccion.orchestration.document_evidence import load_evidence, prepare_evidence


@pytest.mark.parametrize("visual", [False, True])
def test_local_snapshots_are_sent_and_validated_without_url_tools(tmp_path, visual):
    engine, root, _ = awaiting_commercial_audit(tmp_path)
    state = prepare_evidence(
        engine.store, engine.store.load(root), DocumentFetcher(text_pdf(numbers=visual))
    )
    registry, request, settings = request_for("claim_auditor")
    payload = ClaimAuditCoordinator().payload(state)
    request = request.model_copy(update={"input": payload, "project_id": state.project_id})
    output = simulated_audit(payload).model_dump(mode="json")
    manifest = DocumentEvidence.model_validate_json(load_evidence(state).content)
    calls = []

    def transport(http_request):
        calls.append(http_request)
        body = json.loads(http_request.content)
        assert not body.get("tools")
        parts = body["contents"][0]["parts"]
        text = "\n".join(p.get("text", "") for p in parts)
        assert "selectable evidence" in text and "## Página 1" in text
        media = [p["inlineData"] for p in parts if "inlineData" in p]
        assert len(media) == int(visual)
        if visual:
            ref = next(f for f in manifest.sources[0].files if f.kind == "page")
            assert base64.urlsafe_b64decode(media[0]["data"]) == (root / ref.path).read_bytes()
            assert media[0]["mimeType"] == "image/png"
        return httpx.Response(200, json=response_body(output))

    result = GeminiExecutor(
        registry,
        settings,
        project_root=root,
        http_client=httpx.Client(transport=httpx.MockTransport(transport)),
    ).run(request)
    assert len(calls) == 1 and result.web_sources == [manifest.sources[0].url]
    ClaimAuditCoordinator().validate_retrievals(state, result)
    original = next(f for f in manifest.sources[0].files if f.kind == "original")
    (root / original.path).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SOURCE_"):
        ClaimAuditCoordinator().validate_retrievals(state, result)


def test_missing_snapshot_fails_before_any_model_call():
    registry, request, settings = request_for("claim_auditor")
    with pytest.raises(ValueError, match="SOURCE_SNAPSHOT_REQUIRED"):
        GeminiExecutor(registry, settings).run(request)

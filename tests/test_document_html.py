"""HTML estático, tablas, evidencia local y límites sin red."""

import json

import httpx
import pytest
from commercial_helpers import awaiting_commercial_audit
from gemini_helpers import request_for, response_body

from produccion.agents.gemini_executor import GeminiExecutor
from produccion.domain.document_evidence import DocumentEvidence
from produccion.integrations.html_extract import extract_html
from produccion.orchestration.claims import ClaimAuditCoordinator, simulated_audit
from produccion.orchestration.document_evidence import load_evidence, original_for, prepare_evidence

HTML = b"""<!doctype html><html><head><script>SECRET_SCRIPT</script></head><body>
<h1>Annual report</h1><p>This report describes annual sales and their reporting units.</p>
<table><tr><th>Year</th><th>Revenue USD million</th></tr>
<tr><td>2025</td><td>123</td></tr></table>
<div hidden>SECRET_HIDDEN</div><style>SECRET_CSS</style>
<img src="https://localhost/private"><p>Figures refer to the reporting period.</p>
</body></html>"""


class HTMLFetcher:
    def fetch(self, url, *, document_only):
        assert document_only
        return HTML, "text/html"


def test_html_preserves_rows_and_warns_about_unrepresented_images():
    pages, files = extract_html(HTML)
    text = files["contenido.md"].decode()
    assert pages == 0 and "# Annual report" in text
    assert "| Year | Revenue USD million" in text and "| 2025 | 123" in text
    assert "SECRET" not in text and "https://localhost" not in text
    assert "sin representación completa" in text


@pytest.mark.parametrize(
    "data",
    [b"not html", b"<html></html>", b"\xff", b"x" * 2_000_001],
    ids=["type", "empty", "encoding", "size"],
)
def test_html_unusable_content_is_blocked(data):
    with pytest.raises(ValueError, match="HTML_"):
        extract_html(data)


def test_html_access_challenge_is_not_accepted_as_evidence():
    challenge = b"""<html><body><h1>Making sure you're not a bot!</h1>
    <p>Loading. This challenge could not load its JavaScript. Verify you are human.</p>
    </body></html>"""
    with pytest.raises(ValueError, match="HTML_ACCESS_CHALLENGE"):
        extract_html(challenge)


def test_html_snapshot_reaches_gemini_with_hash_and_no_browser(tmp_path):
    engine, root, _ = awaiting_commercial_audit(tmp_path)
    state = prepare_evidence(engine.store, engine.store.load(root), HTMLFetcher())
    manifest = DocumentEvidence.model_validate_json(load_evidence(state).content)
    assert manifest.processor == "documents-v2"
    assert original_for(state, manifest.sources[0].url) == (HTML, "text/html")
    registry, request, settings = request_for("claim_auditor")
    payload = ClaimAuditCoordinator().payload(state)
    request = request.model_copy(update={"input": payload, "project_id": state.project_id})

    def transport(http_request):
        body = json.loads(http_request.content)
        parts = body["contents"][0]["parts"]
        assert not body.get("tools") and all("inlineData" not in part for part in parts)
        text = "\n".join(part.get("text", "") for part in parts)
        assert "Annual report" in text and "SHA-256:" in text
        return httpx.Response(
            200, json=response_body(simulated_audit(payload).model_dump(mode="json"))
        )

    result = GeminiExecutor(
        registry,
        settings,
        project_root=root,
        http_client=httpx.Client(transport=httpx.MockTransport(transport)),
    ).run(request)
    ClaimAuditCoordinator().validate_retrievals(state, result)
    assert engine.store.verify(root)[1] == []
    original = next(f for f in manifest.sources[0].files if f.kind == "original")
    (root / original.path).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SOURCE_"):
        load_evidence(state)

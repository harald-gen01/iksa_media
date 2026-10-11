"""Una fuente adquirida por navegador queda registrada como derivada, no como descarga."""

import pytest
from commercial_helpers import commercial_flow

from produccion.agents.contracts import ResearchSource
from produccion.storage.document_snapshots import snapshot

SHELL = b"<html><body><div id=app></div></body></html>"
TEXT = "La encuesta nacional reporta 43.8 por ciento de ahorro voluntario entre los jovenes."
RENDERED = f"<html><body><h1>Encuesta</h1><p>{TEXT}</p></body></html>".encode()
SOURCE = ResearchSource(
    source_id="S1",
    title="Encuesta",
    url="https://example.com/encuesta",
    primary=True,
    accessed_on="2026-10-09",
    published_on="2026-10-09",
)


class Fetcher:
    def fetch(self, url, *, document_only):
        return SHELL, "text/html"


class Renderer:
    calls = 0

    def render(self, url):
        Renderer.calls += 1
        return RENDERED


def test_dynamic_page_without_browser_still_fails_closed(tmp_path):
    _, root, _ = commercial_flow(tmp_path)
    with pytest.raises(ValueError, match="HTML_CONTENT_UNAVAILABLE"):
        snapshot(root, "a" * 64, SOURCE, Fetcher())


def test_browser_snapshot_keeps_original_and_marks_derived_text(tmp_path):
    _, root, _ = commercial_flow(tmp_path)
    document, _ = snapshot(root, "a" * 64, SOURCE, Fetcher(), renderer=Renderer())
    assert document.acquisition == "browser" and Renderer.calls == 1
    files = {f.kind: (root / f.path).read_bytes() for f in document.files}
    assert files["original"] == SHELL
    content = files["markdown"].decode()
    assert TEXT in content and "No es el archivo original" in content
    again, _ = snapshot(root, "a" * 64, SOURCE, Fetcher(), renderer=Renderer())
    assert again == document and Renderer.calls == 1

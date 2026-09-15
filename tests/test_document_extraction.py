"""Extracción completa, límites y selección conservadora de páginas visuales."""

import pytest
from document_helpers import scanned_pdf, text_pdf

from produccion.integrations.pdf_extract import extract_pdf


@pytest.mark.parametrize("kind", ["text", "vector", "numbers", "scan"])
def test_pdf_pages_are_preserved_and_visual_pages_rendered(tmp_path, kind):
    source = tmp_path / "source.pdf"
    source.write_bytes(
        scanned_pdf()
        if kind == "scan"
        else text_pdf(
            vector=kind == "vector",
            numbers=kind == "numbers",
        )
    )
    pages, files = extract_pdf(source)
    assert pages == 1 and "## Página 1" in files["contenido.md"].decode()
    assert ("pagina_001.png" in files) == (kind != "text")
    if kind != "scan":
        assert b"selectable evidence" in files["contenido.md"]
    if kind != "text":
        assert files["pagina_001.png"].startswith(b"\x89PNG")


@pytest.mark.parametrize(
    "data,error",
    [(b"%PDF-invalid", "PDF_EXTRACTION_FAILED"), (scanned_pdf(101), "PDF_PAGE_LIMIT")],
)
def test_invalid_or_oversized_pdf_fails_closed(tmp_path, data, error):
    source = tmp_path / "source.pdf"
    source.write_bytes(data)
    with pytest.raises(ValueError, match=error):
        extract_pdf(source)


def test_pdf_with_100_pages_is_accepted(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(scanned_pdf(100))
    pages, files = extract_pdf(source)
    assert pages == 100
    assert "## Página 100" in files["contenido.md"].decode()

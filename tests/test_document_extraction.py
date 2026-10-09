"""Extracción completa, límites y selección conservadora de páginas visuales."""

import io

import pytest
from document_helpers import noisy_scanned_pdf, scanned_pdf, text_pdf
from PIL import Image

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
    assert ("pagina_001.png" in files) == (kind in {"numbers", "scan"})
    if kind != "scan":
        assert b"selectable evidence" in files["contenido.md"]
    if kind in {"numbers", "scan"}:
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


def test_media_heavy_pdf_keeps_all_pages_with_bounded_fallback(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(noisy_scanned_pdf())
    pages, files = extract_pdf(source)
    images = [data for name, data in files.items() if name.endswith(".png")]
    assert pages == len(images) == 30
    assert sum(map(len, images)) <= 10_000_000
    with Image.open(io.BytesIO(images[0])) as image:
        assert image.mode == "P"

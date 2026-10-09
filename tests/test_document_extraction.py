"""Extracción completa, límites y selección conservadora de páginas visuales."""

import io

import pytest
from document_helpers import long_text_pdf, noisy_scanned_pdf, scanned_pdf, text_pdf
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


def test_invalid_pdf_fails_closed(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"%PDF-invalid")
    with pytest.raises(ValueError, match="PDF_EXTRACTION_FAILED"):
        extract_pdf(source)


def test_long_pdf_is_truncated_and_declared_instead_of_rejected(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(scanned_pdf(101))
    pages, files = extract_pdf(source)
    content = files["contenido.md"].decode()
    assert pages == 100 and "## Página 101" not in content
    assert "Documento truncado: se extrajeron las páginas 1–100 de 101." in content


def test_long_pdf_keeps_the_pages_that_hold_the_brief_facts(tmp_path):
    fact = "El indicador pasó de 49.7 a 68.2 puntos."
    source = tmp_path / "source.pdf"
    source.write_bytes(long_text_pdf(104, {103: fact}))
    pages, files = extract_pdf(source, [fact])
    content = files["contenido.md"].decode()
    assert pages == 100 and fact in content
    assert "se extrajeron las páginas 1–97, 102–104 de 104." in content
    assert "## Página 98" not in content


def test_media_beyond_budget_keeps_document_and_declares_omitted_images(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(noisy_scanned_pdf(pages=12, side=1600))
    pages, files = extract_pdf(source)
    images = [name for name in files if name.endswith(".png")]
    content = files["contenido.md"].decode()
    assert pages == 12 and 0 < len(images) < 12
    assert content.count("Imagen omitida por límite de medios") == 12 - len(images)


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

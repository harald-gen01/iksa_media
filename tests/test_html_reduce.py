"""Un HTML largo se reduce a lo que el brief necesita en vez de rechazarse."""

import pytest

from produccion.integrations.html_extract import SIZE_LIMIT, extract_html
from produccion.integrations.html_reduce import TEXT_LIMIT, blocks_of, reduce_text


def page(paragraphs):
    body = "".join(f"<p>{text}</p>" for text in paragraphs)
    return f"<html><body>{body}</body></html>".encode()


def filler(count, word="relleno"):
    return [f"Parrafo {number} " + (word + " ") * 180 for number in range(count)]


def test_short_html_is_untouched_and_declares_no_reduction():
    _, files = extract_html(page(["Ingresos de 31.5 millones en el trimestre. " * 4]))
    text = files["contenido.md"].decode()
    assert "31.5 millones" in text and "Documento largo" not in text and "[…]" not in text


def test_long_html_keeps_the_blocks_with_the_facts_and_says_so():
    paragraphs = filler(200) + ["La empresa registró 329.1 millones de gastos."] + filler(200)
    _, files = extract_html(page(paragraphs), facts=["Gastos operativos de 329.1 millones."])
    text = files["contenido.md"].decode()
    assert "329.1 millones de gastos" in text and "Parrafo 0 " in text
    assert "Documento largo: se conservan los bloques" in text and "[…]" in text
    assert len(text) < TEXT_LIMIT + 2_000


def test_without_matching_facts_the_first_blocks_are_kept():
    lines = [f"linea {n} " + "x" * 900 for n in range(400)]
    text, note = reduce_text(lines, ["Dato que no aparece 777.7"])
    assert text.startswith("linea 0 ") and len(text) <= TEXT_LIMIT + len(lines)
    assert "de " + str(len(blocks_of(lines))) in note
    assert all(len(block) <= 4_000 + 1_000 for block in blocks_of(lines))


def test_only_an_enormous_file_or_an_empty_page_is_rejected():
    with pytest.raises(ValueError, match="HTML_SIZE_LIMIT"):
        extract_html(b"<html>" + b"a" * SIZE_LIMIT)
    with pytest.raises(ValueError, match="HTML_CONTENT_UNAVAILABLE"):
        extract_html(b"<html><body><p>corto</p></body></html>")

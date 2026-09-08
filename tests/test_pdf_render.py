from pathlib import Path

import pytest
from PIL import Image

from produccion.pdf_render import render_pdf_page


def test_render_pdf_page_selects_requested_page(tmp_path: Path):
    source, result = tmp_path / "source.pdf", tmp_path / "page.png"
    first = Image.new("RGB", (120, 80), "red")
    second = Image.new("RGB", (120, 80), "blue")
    first.save(source, save_all=True, append_images=[second])

    render_pdf_page(source, 2, result, scale=1)

    with Image.open(result) as rendered:
        red, green, blue = rendered.convert("RGB").getpixel((60, 40))
    assert blue > red and blue > green


def test_render_pdf_page_rejects_out_of_range_page(tmp_path: Path):
    source = tmp_path / "source.pdf"
    Image.new("RGB", (20, 20), "white").save(source)

    with pytest.raises(ValueError, match="solo contiene"):
        render_pdf_page(source, 2, tmp_path / "page.png")

"""El renderer usa datos literales, resolución fija y escrituras no destructivas."""

import io

import pytest
from PIL import Image

from produccion.integrations.production_render import card, thumbnail
from produccion.visual_render import BarComparison, render_bar_comparison


def spec():
    return BarComparison.model_validate(
        {
            "kicker": "PRUEBA",
            "title": "Comparación",
            "bars": [
                {"label": "A", "value": 10, "display": "10"},
                {"label": "B", "value": 20, "display": "20"},
            ],
            "highlight": "+100%",
            "source": "Fuente exacta",
        }
    )


def test_renderer_produces_png_16_9(tmp_path):
    target = render_bar_comparison(spec(), tmp_path / "result.png")
    with Image.open(target) as image:
        assert image.format == "PNG"
        assert image.size == (1920, 1080)


def test_renderer_rejects_overwrite_and_invalid_bar_count(tmp_path):
    target = tmp_path / "existing.png"
    target.write_bytes(b"keep")
    with pytest.raises(ValueError, match="ya existe"):
        render_bar_comparison(spec(), target)
    data = spec().model_dump()
    data["bars"] = data["bars"][:1]
    with pytest.raises(ValueError):
        BarComparison.model_validate(data)


def test_thumbnail_highlight_is_composed_locally():
    raw = thumbnail(card("Fondo"), "¿APOYO O RESCATE?", highlight="RESCATE")
    with Image.open(io.BytesIO(raw)).convert("RGB") as image:
        assert (255, 209, 102) in image.get_flattened_data()

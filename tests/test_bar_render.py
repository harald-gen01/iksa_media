"""La gráfica de barras muestra la unidad y no parte la URL de la fuente."""

from PIL import Image

from produccion.integrations import recipe_render
from produccion.visual_render import Bar, BarComparison, render_bar_comparison

URL = "https://www.sec.gov/Archives/edgar/data/1780312/000119312526342540/asts-ex99_1.htm"
FACT = "AST registró 31.5 millones de dólares de ingresos frente a 329.1 millones de gastos."
BRIEF = {
    "fuentes": [{"source_id": "s1", "url": URL}],
    "datos_brutales": [{"statement": FACT, "source_ids": ["s1"]}],
}


def spec(unit, displays):
    points = [
        {"label": label, "value": value, "display": display, "source_excerpt": FACT}
        for (label, value), display in zip([("Ingresos", 31.5), ("Gastos", 329.1)], displays)
    ]
    recipe = {"kind": "bars", "title": "Brecha", "body": "", "unit": unit, "points": points}
    return {"recipe": recipe, "brief": BRIEF, "source_url": URL, "fact": None}


def test_bars_render_at_full_size_with_and_without_unit(tmp_path):
    bars = [Bar(label="A", value=1, display="1"), Bar(label="B", value=9, display="9")]
    for name, unit in (("con", "millones de dólares"), ("sin", "")):
        path = render_bar_comparison(
            BarComparison(title="Título", bars=bars, unit=unit, source=URL), tmp_path / name
        )
        assert Image.open(path).size == (1920, 1080)
    plain, labelled = ((tmp_path / n).read_bytes() for n in ("sin", "con"))
    assert plain != labelled


def test_the_recipe_passes_the_unit_unless_each_figure_already_shows_it(monkeypatch):
    seen = []

    def capture(comparison, path):
        seen.append((comparison.unit, comparison.source))
        path.write_bytes(b"png")
        return path

    monkeypatch.setattr("produccion.visual_render.render_bar_comparison", capture)
    recipe_render.render_recipe(spec("millones", ["31.5", "329.1"]))
    recipe_render.render_recipe(spec("millones", ["31.5 millones", "329.1 millones"]))
    assert seen == [("millones", URL), ("", URL)]

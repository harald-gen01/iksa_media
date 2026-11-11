"""Las recetas se comprueban antes de aceptar el plan y conservan su jerarquía."""

import io

import pytest
from PIL import Image, ImageChops

from produccion.agents.executor import SimulatedExecutor
from produccion.domain.render_recipe import RenderRecipe
from produccion.integrations.production_render import explanation_card
from produccion.integrations.recipe_render import render_recipe, validate_recipe
from produccion.orchestration.engine import WorkflowEngine


def test_nonliteral_recipe_never_creates_visual_plan(audio_project):
    audio, root, _ = audio_project()
    engine = WorkflowEngine(audio.registry)

    class InvalidRecipe(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            visual = result.output["visuals"][0]
            visual.update(
                exact_fact="Paráfrasis que no aparece en el brief",
                required_source="https://example.invalid/demo",
            )
            return result

    with pytest.raises(ValueError, match="Salida rechazada por contrato"):
        engine.run(root, "visual_producer", None, InvalidRecipe(audio.registry))
    assert not list((root / "05_plan_visual").iterdir())


def test_explanation_card_renders_title_and_body_as_separate_layers():
    raw = explanation_card("Pregunta principal", "Respuesta explicativa")
    with Image.open(io.BytesIO(raw)) as image:
        background = Image.new("RGB", image.size, image.getpixel((0, 0)))
        difference = ImageChops.difference(image, background)
        occupied = difference.getbbox()
        assert 300 <= occupied[1] < occupied[3] <= 780
        assert difference.crop((100, 480, 1500, 590)).getbbox()
        assert difference.crop((100, 600, 1500, 720)).getbbox()


def test_card_uses_exact_fact_for_validation_without_printing_it_twice():
    url = "https://example.com/report"
    fact = "En 2025, 49% vivía con un padre."
    spec = {
        "recipe": {
            "kind": "card",
            "title": "49%",
            "body": "vivía con un padre.",
            "unit": "",
            "points": [],
        },
        "brief": {
            "fuentes": [{"source_id": "s1", "url": url}],
            "datos_brutales": [{"statement": fact, "source_ids": ["s1"]}],
        },
        "source_url": url,
        "fact": fact,
    }
    assert render_recipe(spec) == explanation_card("49%", "vivía con un padre.", source=url)


def test_numeric_card_title_is_visibly_dominant():
    raw = explanation_card("49%", "seis puntos porcentuales más", source="https://example.com")
    with Image.open(io.BytesIO(raw)) as image:
        background = Image.new("RGB", image.size, image.getpixel((0, 0)))
        difference = ImageChops.difference(image, background)
        title = difference.crop((100, 400, 700, 580)).getbbox()
        footer = difference.crop((100, 1000, 900, 1080)).getbbox()
        assert title and title[3] - title[1] >= 70
        assert footer


def test_bar_units_stay_with_values_without_a_loose_badge():
    url = "https://example.com/report"
    fact = "Grupo A: 63%; Grupo B: 73%."
    spec = {
        "recipe": {
            "kind": "bars",
            "title": "Comparación",
            "body": "",
            "unit": "%",
            "points": [
                {"label": "Grupo A", "value": 63, "display": "63%", "source_excerpt": fact},
                {"label": "Grupo B", "value": 73, "display": "73%", "source_excerpt": fact},
            ],
        },
        "brief": {
            "fuentes": [{"source_id": "s1", "url": url}],
            "datos_brutales": [{"statement": fact, "source_ids": ["s1"]}],
        },
        "source_url": url,
        "fact": fact,
    }
    with Image.open(io.BytesIO(render_recipe(spec))) as opened:
        image = opened.convert("RGB")
        background = Image.new("RGB", image.size, image.getpixel((0, 0)))
        difference = ImageChops.difference(image, background)
        assert difference.crop((1650, 900, 1920, 1080)).getbbox() is None


def test_figure_before_final_period_is_read_from_excerpt():
    url = "https://example.com/report"
    fact = "En trabajo para el mercado, ellas dedicaron 42.2 horas y ellos 51.3."
    points = [
        {"label": label, "value": value, "display": str(value), "source_excerpt": fact}
        for label, value in (("Mujeres", 42.2), ("Hombres", 51.3))
    ]
    recipe = RenderRecipe.model_validate(
        {"kind": "bars", "title": "Trabajo", "body": "", "unit": "horas", "points": points}
    )
    brief = {
        "fuentes": [{"source_id": "s1", "url": url}],
        "datos_brutales": [{"statement": fact, "source_ids": ["s1"]}],
    }
    validate_recipe(recipe, brief, url, fact)

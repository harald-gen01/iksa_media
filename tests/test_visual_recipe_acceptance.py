"""Las recetas se comprueban antes de aceptar el plan y conservan su jerarquía."""

import io

import pytest
from PIL import Image, ImageChops

from produccion.agents.executor import SimulatedExecutor
from produccion.integrations.production_render import explanation_card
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

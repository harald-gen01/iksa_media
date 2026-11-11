"""Renderizar únicamente recetas admitidas con cifras literales del brief."""

import re
import tempfile
from decimal import Decimal
from pathlib import Path

from produccion.domain.output_rejection import OutputRejected
from produccion.domain.render_recipe import RenderRecipe
from produccion.integrations.production_render import explanation_card

# Números del extracto; «9,142» se lee como 9142, con la coma de miles del brief.
# El punto final de la oración no anula la cifra: «ellos 51.3.» se lee 51.3.
NUMBER = re.compile(r"(?<![\w.,])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\w|[.,]\d)")
# En el texto de la placa, una cifra de 5 dígitos o más sin coma de miles.
BARE = re.compile(r"(?<![\d,.])\d{5,}(?![\d,])")


def evidence_statements(brief, url):
    sources = {s["source_id"] for s in brief["fuentes"] if s["url"] == url}
    facts = []

    def visit(value):
        if isinstance(value, dict):
            if sources.intersection(value.get("source_ids", [])):
                facts.append(value["statement"])
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(brief)
    return facts


def validate_recipe(recipe, brief, url, exact_fact):
    texts = (recipe.title, recipe.body, *(point.display for point in recipe.points))
    if any(BARE.search(text) for text in texts):
        raise ValueError("Las cifras del texto llevan coma de miles, como en el brief.")
    statements = evidence_statements(brief, url)
    if exact_fact and not any(exact_fact in fact for fact in statements):
        raise ValueError("El dato debe ser un extracto literal de una fuente del brief.")
    for point in recipe.points:
        if not any(point.source_excerpt in fact for fact in statements):
            raise ValueError("La cifra carece de extracto literal de la fuente aprobada.")
        numbers = NUMBER.findall(point.source_excerpt)
        if Decimal(str(point.value)) not in {Decimal(n.replace(",", "")) for n in numbers}:
            raise ValueError("El valor gráfico no coincide con el extracto sin conversiones.")
        if point.display not in point.source_excerpt or recipe.unit not in point.source_excerpt:
            raise ValueError("La etiqueta y unidad deben ser literales y comunes.")


def validate_plan_recipes(plan, brief):
    document = brief.model_dump(mode="json") if hasattr(brief, "model_dump") else brief
    for visual in plan.visuals:
        if visual.render_recipe is None:
            continue
        try:
            validate_recipe(
                visual.render_recipe, document, visual.required_source, visual.exact_fact
            )
        except ValueError as error:
            raise OutputRejected(
                "visual_recipe_invalid", [visual.visual_id], f"{visual.visual_id}: {error}"
            ) from error


def render_recipe(spec):
    recipe = RenderRecipe.model_validate(spec["recipe"])
    validate_recipe(recipe, spec["brief"], spec.get("source_url"), spec.get("fact"))
    if recipe.kind == "card":
        return explanation_card(recipe.title, recipe.body, source=spec.get("source_url"))
    from produccion.visual_render import Bar, BarComparison, render_bar_comparison

    comparison = BarComparison(
        kicker="",
        title=recipe.title,
        bars=[Bar(label=p.label, value=p.value, display=p.display) for p in recipe.points],
        highlight=recipe.body,
        # Si la cifra ya trae su unidad («63%»), no se repite debajo.
        unit="" if all(recipe.unit in p.display for p in recipe.points) else recipe.unit,
        source=spec["source_url"],
    )
    with tempfile.TemporaryDirectory(prefix="produccion-render-") as directory:
        path = render_bar_comparison(comparison, Path(directory) / "comparison.png")
        return path.read_bytes()

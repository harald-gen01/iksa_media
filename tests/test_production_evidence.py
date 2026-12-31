"""Fuentes exactas y recetas: no red privada ni sustitución mediante IA."""

import io
import socket
from types import SimpleNamespace

import pytest
from PIL import Image, ImageChops

from produccion.domain.render_recipe import RenderRecipe
from produccion.integrations.evidence_worker import isolated_evidence_image as evidence_image
from produccion.integrations.production_render import card, source_lines
from produccion.integrations.recipe_render import render_recipe, validate_recipe
from produccion.integrations.source_fetch import SourceFetcher


def test_private_source_fails_before_connecting(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("127.0.0.1", 443))])
    with pytest.raises(ValueError, match="privada"):
        SourceFetcher().fetch("https://example.com/report.png")


def test_source_keeps_query_and_rejects_redirect(monkeypatch):
    import http.client

    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    seen = []
    response = SimpleNamespace(status=302)
    connection = SimpleNamespace(
        request=lambda *a, **kw: seen.append(a), getresponse=lambda: response, close=lambda: None
    )
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda *a, **kw: connection)
    with pytest.raises(ValueError, match="SOURCE_HTTP_STATUS_302"):
        SourceFetcher().fetch("https://example.com/report.png?version=2#page=1")
    assert seen[0][:2] == ("GET", "/report.png?version=2")


def test_documentary_html_is_not_recreated():
    with pytest.raises(ValueError, match="imagen directa o PDF"):
        evidence_image(b"<html>Evidence</html>", "text/html", "https://example.com", None)
    output, locator = evidence_image(
        card("Original"), "image/png", "https://example.com/a.png", None
    )
    assert output and "sin recorte" in locator
    with Image.open(io.BytesIO(output)) as image:
        background = Image.new("RGB", image.size, image.getpixel((0, 0)))
        difference = ImageChops.difference(image, background)
        assert difference.crop((70, 950, 1850, 1030)).getbbox()


def test_recipe_uses_literal_values_and_never_image_generator(tmp_path):
    url = "https://example.com/report"
    brief = dict(
        fuentes=[dict(source_id="s1", url=url)],
        datos_brutales=[dict(statement="A: 10 unidades; B: 20 unidades.", source_ids=["s1"])],
    )
    recipe = RenderRecipe(
        kind="bars",
        title="Comparación",
        body="",
        unit="unidades",
        points=[
            dict(
                label=label,
                value=value,
                display=f"{value} unidades",
                source_excerpt=f"{label}: {value} unidades",
            )
            for label, value in (("A", 10), ("B", 20))
        ],
    )
    spec = dict(recipe=recipe.model_dump(), brief=brief, source_url=url, fact=None)
    path = tmp_path / "bars.png"
    path.write_bytes(render_recipe(spec))
    with Image.open(path) as opened:
        image = opened.convert("RGB")
        assert image.size == (1920, 1080)
        background = Image.new("RGB", image.size, image.getpixel((0, 0)))
        difference = ImageChops.difference(image, background)
        assert difference.crop((100, 70, 500, 175)).getbbox() is None
        assert difference.crop((100, 950, 600, 1050)).getbbox()
    recipe.points[0].value = 100
    with pytest.raises(ValueError, match="no coincide"):
        validate_recipe(recipe, brief, url, None)


def test_recipe_reads_thousands_separator_in_excerpt():
    url = "https://example.com/report"
    statement = "Jóvenes: 9,142 pesos mensuales."
    brief = dict(
        fuentes=[dict(source_id="s1", url=url)],
        datos_brutales=[dict(statement=statement, source_ids=["s1"])],
    )
    point = dict(
        label="Jóvenes", value=9142, display="9,142 pesos mensuales", source_excerpt=statement
    )
    recipe = RenderRecipe(
        kind="bars",
        title="Ingreso",
        body="",
        unit="pesos mensuales",
        points=[point, {**point, "label": "Otros"}],
    )
    validate_recipe(recipe, brief, url, None)


def test_long_source_url_stays_complete_in_two_lines():
    url = "https://example.com/" + "-".join(["vivienda"] * 16) + "?idiom=es-MX"
    lines = source_lines(url)
    assert len(url) > 160 and len(lines) == 2 and "".join(lines) == url


def test_card_text_keeps_thousands_separator():
    url = "https://example.com/report"
    brief = dict(fuentes=[dict(source_id="s1", url=url)], datos_brutales=[])
    card_recipe = RenderRecipe(
        kind="card", title="Rezago", body="8,330,372 viviendas.", unit="", points=[]
    )
    validate_recipe(card_recipe, brief, url, None)
    card_recipe.body = "8330372 viviendas."
    with pytest.raises(ValueError, match="coma de miles"):
        validate_recipe(card_recipe, brief, url, None)


def test_broken_pdf_fails_in_its_own_process(monkeypatch):
    import pypdfium2

    monkeypatch.setattr(pypdfium2, "PdfDocument", lambda *a: pytest.fail("proceso principal"))
    with pytest.raises(ValueError, match="No se pudo procesar"):
        evidence_image(b"%PDF-1.7 roto", "application/pdf", "https://example.com/a.pdf", None)

"""Gráficas y tarjetas dibujadas nativas en vertical desde la receta verificada de YouTube.

Usan solo los textos y cifras literales de `render_recipe`; nada se reescribe. Van
en la zona lisa del fondo (`content_zone_px`), con todo el texto en blanco.
"""

from textwrap import wrap

from PIL import Image, ImageDraw, ImageOps

from produccion.integrations.production_render import font, headline_font
from produccion.ramas.cuadros import SIDE, WHITE
from produccion.ramas.guion import figure_number

BLUE, MUTED = (40, 140, 255), (70, 88, 112)
LEFT, INDENT, BODY_GAP = 110, 40, 30


def centered(draw, x0, x1, y, text, face):
    box = draw.textbbox((0, 0), text, font=face)
    x = x0 + (x1 - x0 - (box[2] - box[0])) / 2 - box[0]
    draw.text((x, y - box[1]), text, font=face, fill=WHITE)
    return y + box[3] - box[1]


def bars(image, recipe, highlight, fmt):
    """Dos barras; la del dato que se dice va en azul. Sin dato en pantalla, ambas azules."""
    top, bottom = fmt.content_zone_px
    draw = ImageDraw.Draw(image)
    y = top
    for line in wrap(recipe["title"], 34):
        y = centered(draw, 0, fmt.width, y, line, font(42)) + 10
    floor = bottom - 98
    tallest = floor - y - 20 - 72
    points = recipe["points"]
    largest = max(point["value"] for point in points)
    if tallest < 120 or largest <= 0:
        raise ValueError(f"La gráfica «{recipe['title']}» no cabe en la zona vertical.")
    width, gap = 170, 170
    left = (fmt.width - len(points) * width - (len(points) - 1) * gap) // 2
    for n, point in enumerate(points):
        x = left + n * (width + gap)
        height = round(tallest * point["value"] / largest)
        lit = highlight is None or figure_number(point["display"]) == highlight
        draw.rounded_rectangle((x, floor - height, x + width, floor), 14, BLUE if lit else MUTED)
        centered(draw, x, x + width, floor - height - 72, point["display"], headline_font(60))
        for k, line in enumerate(wrap(point["label"], 16)[:2]):
            centered(draw, x, x + width, floor + 18 + k * 40, line, font(32))
    return image


def card_lines(recipe, scale):
    title = wrap(recipe["title"], round(24 / scale))
    body = wrap(recipe["body"], round(40 / scale)) if recipe["body"] else []
    return title, body, headline_font(round(68 * scale)), font(round(38 * scale))


def card(image, recipe, fmt):
    """Título grueso y texto con acento azul; reduce la letra antes que cortar o salirse."""
    top, bottom = fmt.content_zone_px
    draw = ImageDraw.Draw(image)
    for scale in (1.0, 0.9, 0.8):
        title, body, title_face, body_face = card_lines(recipe, scale)
        step = round(52 * scale)
        boxes = [draw.textbbox((0, 0), line, font=title_face) for line in title]
        height = sum(b[3] - b[1] + 16 for b in boxes) + (BODY_GAP + step * len(body))
        widest = max(
            [b[2] - b[0] for b in boxes]
            + [draw.textlength(line, font=body_face) + INDENT for line in body]
        )
        if height <= bottom - top and widest <= fmt.width - 2 * LEFT:
            break
    else:
        raise ValueError(f"La tarjeta «{recipe['title']}» no cabe en la zona vertical.")
    y = top
    for line, box in zip(title, boxes, strict=True):
        draw.text((LEFT - box[0], y - box[1]), line, font=title_face, fill=WHITE)
        y += box[3] - box[1] + 16
    start = y = y + BODY_GAP
    for line in body:
        box = draw.textbbox((0, 0), line, font=body_face)
        draw.text((LEFT + INDENT - box[0], y - box[1]), line, font=body_face, fill=WHITE)
        y += step
    if body:
        draw.rounded_rectangle((LEFT, start - 6, LEFT + 12, y - 14), 6, BLUE)
    return image


def evidence(image, document: Image.Image, fmt):
    """Evidencia real: el documento completo, sin redibujar, en la zona lisa."""
    top, bottom = fmt.content_zone_px
    box = (round(fmt.width * (1 - 2 * SIDE)), bottom - top)
    page = ImageOps.contain(document.convert("RGB"), box, Image.Resampling.LANCZOS)
    image.paste(page, ((fmt.width - page.width) // 2, top + (bottom - top - page.height) // 2))
    return image

"""Composición local de placas, miniaturas y evidencia; los datos son literales."""

import io
import re
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont, ImageOps


def font(size):
    for name in ("/System/Library/Fonts/SFNS.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def png(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def landscape(data, *, evidence=False):
    with Image.open(io.BytesIO(data)) as opened:
        if opened.width * opened.height > 40_000_000:
            raise ValueError("La imagen supera el límite de píxeles.")
        image = opened.convert("RGB")
    if evidence:
        return ImageOps.pad(image, (1920, 1080), color="#101820")
    return ImageOps.fit(image, (1920, 1080))


def evidence_frame(data, source):
    """Encaja evidencia sin deformarla y reserva una procedencia siempre legible."""
    with Image.open(io.BytesIO(data)) as opened:
        if opened.width * opened.height > 40_000_000:
            raise ValueError("La imagen supera el límite de píxeles.")
        document = opened.convert("RGB")
    canvas = Image.new("RGB", (1920, 1080), "#101820")
    document.thumbnail((1760, 890), Image.Resampling.LANCZOS)
    x = (1920 - document.width) // 2
    y = 40 + (890 - document.height) // 2
    canvas.paste(document, (x, y))
    draw = ImageDraw.Draw(canvas)
    draw.text((80, 970), "Fuente:", font=font(18), fill="#80baff")
    draw.text((155, 970), source[:170], font=font(18), fill="#aeb8c4")
    return canvas


def card(description, fact=None, source=None, *, simulated=False):
    image = Image.new("RGB", (1920, 1080), "#101820")
    draw = ImageDraw.Draw(image)
    title = "SIMULACIÓN — NO PUBLICAR" if simulated else "EXPLICACIÓN"
    draw.text((110, 90), title, font=font(38), fill="#80baff")
    lines = wrap(description, 48)
    if len(lines) > 8:
        raise ValueError("La placa requiere una descripción más breve.")
    draw.multiline_text((110, 205), "\n".join(lines), font=font(50), fill="white", spacing=18)
    if fact:
        fact_lines = wrap(fact, 66)
        if len(fact_lines) > 4:
            raise ValueError("El dato requiere una placa más breve.")
        draw.multiline_text(
            (110, 760), "\n".join(fact_lines), font=font(32), fill="#ffd166", spacing=7
        )
    if source:
        draw.text((110, 1030), source[:160], font=font(16), fill="#c0cbd5")
    return png(image)


def explanation_card(title, body, fact=None, source=None):
    image = Image.new("RGB", (1920, 1080), "#101820")
    draw = ImageDraw.Draw(image)
    title_lines = wrap(title, 34)
    body_lines = wrap(body, 52) if body else []
    if len(title_lines) > 3 or len(body_lines) > 6:
        raise ValueError("El título o cuerpo excede la composición de la placa.")
    numeric_title = re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*%?\s*", title)
    kicker_font, title_font, body_font = font(38), font(112 if numeric_title else 64), font(42)
    title_text, body_text = "\n".join(title_lines), "\n".join(body_lines)
    title_box = draw.multiline_textbbox((0, 0), title_text, font=title_font, spacing=14)
    body_box = draw.multiline_textbbox((0, 0), body_text, font=body_font, spacing=14)
    title_height = title_box[3] - title_box[1]
    body_height = body_box[3] - body_box[1] if body_lines else 0
    total_height = 46 + 55 + title_height + (55 + body_height if body_lines else 0)
    top = max(90, round((1080 - total_height) / 2) - 10)
    draw.text((138, top), "EXPLICACIÓN", font=kicker_font, fill="#80baff")
    title_y = top + 101
    draw.multiline_text((138, title_y), title_text, font=title_font, fill="white", spacing=14)
    body_y = title_y + title_height + 55
    if body_lines:
        draw.rounded_rectangle((138, body_y - 12, 155, body_y + body_height + 12), 8, "#80baff")
        draw.multiline_text(
            (192, body_y), body_text, font=body_font, fill="#dce8f2", spacing=14
        )
    if fact:
        fact_lines = wrap(fact, 66)
        if len(fact_lines) > 3:
            raise ValueError("El dato requiere una placa más breve.")
        draw.multiline_text(
            (110, 845), "\n".join(fact_lines), font=font(30), fill="#ffd166", spacing=7
        )
    if source:
        footer = "\n".join(source_lines(source))
        draw.multiline_text((110, 995), footer, font=font(22), fill="#c0cbd5", spacing=6)
    return png(image)


def source_lines(source):
    """La URL completa, en dos renglones como máximo y cortada en sus guiones."""
    lines = wrap(source, 110, break_on_hyphens=True)
    if len(lines) > 2:
        raise ValueError("La URL de la fuente no cabe en el pie de la placa.")
    return lines


def headline_font(size):
    """Tipografía condensada y gruesa para leerse en un teléfono."""
    for name in (
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
        "DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return font(size)


def thumbnail(background, copy, *, flat_institution=False, highlight=None):
    """Copy enorme a la izquierda, blanco y amarillo con borde negro, sobre un velo oscuro."""
    image = landscape(background)
    # Velo opaco a la izquierda que se desvanece hacia el sujeto, sin borde visible.
    veil = Image.linear_gradient("L").transpose(Image.Transpose.ROTATE_270).resize((1300, 1080))
    veil = veil.point(lambda value: min(235, int(value * 1.4)))
    image.paste(Image.new("RGB", (1300, 1080), "#05070a"), (0, 0), veil)
    draw = ImageDraw.Draw(image)
    if flat_institution:
        draw.rectangle((1280, 245, 1920, 650), fill="#303944")
        draw.polygon(((1450, 410), (1600, 290), (1750, 410)), fill="#111820")
        draw.rectangle((1450, 410, 1750, 590), fill="#111820")
        draw.rectangle((1400, 590, 1800, 635), fill="#111820")
    # Elegir el corte de líneas que permite la letra más grande dentro del tercio izquierdo.
    size, lines = 0, []
    for width in (6, 8, 11, 14, 18):
        candidate = wrap(copy.upper(), width, break_long_words=False)
        fit = 300
        while fit > 90 and (
            any(draw.textlength(line, font=headline_font(fit)) > 900 for line in candidate)
            or fit * 1.05 * len(candidate) > 940
        ):
            fit -= 6
        orphan = len(candidate) > 1 and any(len(line.strip("¿?¡!")) < 3 for line in candidate)
        if fit > size and len(candidate) <= 4 and not orphan:
            size, lines = fit, candidate
    if not lines or any(draw.textlength(line, font=headline_font(size)) > 900 for line in lines):
        raise ValueError("El copy no cabe de forma legible en la miniatura.")
    step, face = size * 1.05, headline_font(size)
    top = (1080 - step * len(lines)) / 2
    for index, line in enumerate(lines):
        accent = (
            highlight.casefold() in line.casefold()
            if highlight
            else index == len(lines) - 1
        )
        draw.text(
            (70, top + index * step),
            line,
            font=face,
            fill="#ffd166" if accent else "white",
            stroke_width=max(6, size // 16),
            stroke_fill="black",
        )
    return png(image)

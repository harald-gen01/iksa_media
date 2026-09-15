"""Composición local de placas, miniaturas y evidencia; los datos son literales."""

import io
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
    draw.text((110, 90), "EXPLICACIÓN", font=font(38), fill="#80baff")
    title_lines = wrap(title, 34)
    body_lines = wrap(body, 52) if body else []
    if len(title_lines) > 3 or len(body_lines) > 6:
        raise ValueError("El título o cuerpo excede la composición de la placa.")
    draw.multiline_text((110, 205), "\n".join(title_lines), font=font(64), fill="white", spacing=14)
    body_y = 205 + len(title_lines) * 78 + 55
    if body_lines:
        draw.rounded_rectangle((110, body_y - 22, 125, body_y + 52 * len(body_lines)), 7, "#80baff")
        draw.multiline_text(
            (155, body_y), "\n".join(body_lines), font=font(42), fill="#dce8f2", spacing=14
        )
    if fact:
        fact_lines = wrap(fact, 66)
        if len(fact_lines) > 3:
            raise ValueError("El dato requiere una placa más breve.")
        draw.multiline_text(
            (110, 845), "\n".join(fact_lines), font=font(30), fill="#ffd166", spacing=7
        )
    if source:
        draw.text((110, 1030), source[:160], font=font(16), fill="#c0cbd5")
    return png(image)


def thumbnail(background, copy, *, flat_institution=False):
    image = landscape(background)
    draw = ImageDraw.Draw(image)
    if flat_institution:
        draw.rectangle((1280, 245, 1920, 650), fill="#303944")
        draw.polygon(((1450, 410), (1600, 290), (1750, 410)), fill="#111820")
        draw.rectangle((1450, 410, 1750, 590), fill="#111820")
        draw.rectangle((1400, 590, 1800, 635), fill="#111820")
    lines = wrap(copy, 16)
    size = 112
    while size > 42 and (
        any(draw.textlength(line, font=font(size)) > 1650 for line in lines)
        or (size + 16) * len(lines) > 180
    ):
        size -= 4
    if (size + 16) * len(lines) > 180:
        raise ValueError("El copy no cabe de forma legible en la miniatura.")
    draw.rounded_rectangle((80, 35, 1840, 245), radius=24, fill="#101820")
    bounds = draw.multiline_textbbox((0, 0), "\n".join(lines), font=font(size), spacing=8)
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    draw.multiline_text(
        ((1920 - width) / 2, 140 - height / 2),
        "\n".join(lines),
        font=font(size),
        fill="white",
        spacing=8,
    )
    return png(image)

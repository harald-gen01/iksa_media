"""Composición local de la portada: fondo generado y frase en Impact, sin texto de la IA.

La frase va en mayúsculas, blanca con contorno negro, y la última línea en el color
de resalte. Se centra en la zona de texto, dentro del cuadrado central que Meta
conserva al recortar la portada para el feed.
"""

import io

from PIL import Image, ImageDraw, ImageFilter

from produccion.integrations.production_render import headline_font
from produccion.ramas.cuadros import SIDE, fill_frame

BIGGEST, SMALLEST, LINE_GAP, STROKE = 230, 90, 0.08, 0.07
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def text_size(lines, fmt):
    """Tamaño más grande con el que la frase cabe; None si ni el mínimo cabe."""
    top, bottom = fmt.cover.text_zone_px
    width = fmt.width * (1 - 2 * SIDE)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for size in range(BIGGEST, SMALLEST - 1, -10):
        face, stroke = headline_font(size), round(size * STROKE)
        boxes = [
            probe.textbbox((0, 0), line.upper(), font=face, stroke_width=stroke) for line in lines
        ]
        height = sum(b[3] - b[1] for b in boxes) + round(size * LINE_GAP) * (len(lines) - 1)
        if height <= bottom - top and max(b[2] - b[0] for b in boxes) <= width:
            return size
    return None


def compose(background: bytes, lines, fmt) -> Image.Image:
    size = text_size(lines, fmt)
    if size is None:
        raise ValueError("La frase de la portada no cabe en su zona.")
    face, stroke, gap = headline_font(size), round(size * STROKE), round(size * LINE_GAP)
    base = fill_frame(Image.open(io.BytesIO(background)), fmt).convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw, shade = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
    boxes = [draw.textbbox((0, 0), line.upper(), font=face, stroke_width=stroke) for line in lines]
    top, bottom = fmt.cover.text_zone_px
    height = sum(b[3] - b[1] for b in boxes) + gap * (len(lines) - 1)
    y = top + (bottom - top - height) / 2
    for n, (line, box) in enumerate(zip(lines, boxes, strict=True), 1):
        x = (fmt.width - (box[2] - box[0])) / 2 - box[0]
        fill = tuple(fmt.cover.highlight_rgb) if n == len(lines) else WHITE
        text = dict(font=face, stroke_width=stroke)
        shade.text((x + 6, y - box[1] + 10), line.upper(), fill=(0, 0, 0, 200), **text)
        draw.text((x, y - box[1]), line.upper(), fill=fill, stroke_fill=BLACK, **text)
        y += box[3] - box[1] + gap
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    return Image.alpha_composite(Image.alpha_composite(base, shadow), layer).convert("RGB")


def jpeg(image: Image.Image) -> bytes:
    """JPEG sRGB, el formato que Meta pide para la portada de un Reel."""
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()

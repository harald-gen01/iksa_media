"""Capas de los cuadros verticales con Pillow: fondo de marca, velo y cifra en pantalla.

Todo es estático y nativo en vertical: el fondo de marca llena el cuadro y la cifra
va en la franja libre de arriba, grande, con el contexto chico y la fuente debajo.
"""

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from produccion.integrations.production_render import font, headline_font

# Márgenes laterales libres (6 %) y tamaños de la cifra; el contexto es más chico.
SIDE = 0.06
BIG, SMALLEST, CONTEXT, LINE_GAP = 230, 70, 0.34, 18
SHADOW = (0, 0, 0, 190)
WHITE = (255, 255, 255)
VEIL = (2, 8, 24)


def size(fmt):
    return fmt.width, fmt.height


def fill_frame(image: Image.Image, fmt) -> Image.Image:
    """Fondo o escena vertical a la medida exacta, sin deformar."""
    return ImageOps.fit(image.convert("RGB"), size(fmt), Image.Resampling.LANCZOS)


def veiled(image: Image.Image, fmt) -> Image.Image:
    """Oscurece con suavidad la franja de la cifra para que se lea sobre cualquier fondo."""
    top, bottom = fmt.figure_band_px
    mask = Image.new("L", size(fmt), 0)
    ImageDraw.Draw(mask).ellipse((60, top - 10, fmt.width - 60, bottom + 10), fill=235)
    mask = mask.filter(ImageFilter.GaussianBlur(55))
    return Image.composite(Image.new("RGB", size(fmt), VEIL), image, mask)


def lines_for(display, source, fmt, big):
    figure, _, context = (part.strip() for part in display.partition("|"))
    lines = [(figure, headline_font(big), LINE_GAP)]
    if context:
        lines.append((context, headline_font(round(big * CONTEXT)), 0))
    lines[-1] = (*lines[-1][:2], fmt.source_label.gap_px)
    return [*lines, (source, font(fmt.source_label.height_px), 0)]


def measure(lines):
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    boxes = [probe.textbbox((0, 0), text, font=face) for text, face, _ in lines]
    height = sum(b[3] - b[1] + gap for b, (_, _, gap) in zip(boxes, lines, strict=True))
    return boxes, height, max(b[2] - b[0] for b in boxes)


def figure_layer(display, source, fmt) -> Image.Image:
    """Capa transparente con la cifra centrada en su franja; nunca se sale de ella."""
    top, bottom = fmt.figure_band_px
    width = fmt.width * (1 - 2 * SIDE)
    big = BIG
    while True:
        lines = lines_for(display, source, fmt, big)
        boxes, height, widest = measure(lines)
        if height <= bottom - top and widest <= width:
            break
        if big <= SMALLEST:
            raise ValueError(f"La cifra «{display}» no cabe en su franja.")
        big -= 10
    alpha = round(255 * fmt.source_label.opacity)
    fills = [(*WHITE, 255)] * (len(lines) - 1) + [(*WHITE, alpha)]
    layer = Image.new("RGBA", size(fmt), (0, 0, 0, 0))
    shadow = Image.new("RGBA", size(fmt), (0, 0, 0, 0))
    y = top + (bottom - top - height) / 2
    for box, (text, face, gap), fill in zip(boxes, lines, fills, strict=True):
        x = (fmt.width - (box[2] - box[0])) / 2 - box[0]
        ImageDraw.Draw(shadow).text((x + 4, y - box[1] + 6), text, font=face, fill=SHADOW)
        ImageDraw.Draw(layer).text((x, y - box[1]), text, font=face, fill=fill)
        y += box[3] - box[1] + gap
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    return Image.alpha_composite(shadow, layer)


def with_figure(base: Image.Image, figure, fmt) -> Image.Image:
    """`figure`: (display, fuente corta) o None; con cifra, la franja lleva velo."""
    if figure is None:
        return base
    layer = figure_layer(*figure, fmt)
    return Image.alpha_composite(veiled(base, fmt).convert("RGBA"), layer).convert("RGB")

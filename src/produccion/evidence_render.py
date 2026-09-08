"""Composición determinística de capturas obtenidas de una fuente real."""

from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from pydantic import Field, HttpUrl

from produccion.domain.models import Record, Text

FONT = "/System/Library/Fonts/SFNS.ttf"


class EvidenceComposition(Record):
    heading: Text
    caption: Text
    source_url: HttpUrl
    crop_box: tuple[int, int, int, int] | None = None
    crop_boxes: list[tuple[int, int, int, int]] = Field(default_factory=list, max_length=3)
    highlight_box: tuple[int, int, int, int] | None = None

    @property
    def validated_crops(self):
        crops = self.crop_boxes or ([self.crop_box] if self.crop_box else [])
        if not crops:
            raise ValueError("La evidencia requiere al menos un recorte.")
        for left, top, right, bottom in crops:
            if left < 0 or top < 0 or right <= left or bottom <= top:
                raise ValueError("El recorte de evidencia es inválido.")
        return crops


def compose_evidence(source: Path, spec: EvidenceComposition, destination: Path) -> Path:
    """Presenta una captura real sin alterar su contenido interno."""
    source, destination = source.resolve(), destination.resolve()
    if not source.is_file():
        raise ValueError("La captura de fuente no existe.")
    if destination.exists():
        raise ValueError(f"El destino ya existe: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp")
    if temporary.exists():
        raise ValueError(f"Existe una composición temporal pendiente: {temporary}")

    with Image.open(source) as opened:
        page = opened.convert("RGB")
    canvas = Image.new("RGB", (1920, 1080), "#0b0f14")
    full = _fit(page, (610, 880))
    canvas.paste(full, (80 + (610 - full.width) // 2, 125))
    draw = ImageDraw.Draw(canvas)
    crops = spec.validated_crops
    detail_height = 405 if len(crops) == 1 else 190
    start_y = 200 if len(crops) == 1 else 145
    for index, crop_box in enumerate(crops):
        detail = _fit(page.crop(crop_box), (1060, detail_height))
        detail_position = (770, start_y + index * 220)
        canvas.paste(detail, detail_position)
        draw.rectangle(
            (
                detail_position[0] - 5,
                detail_position[1] - 5,
                detail_position[0] + detail.width + 5,
                detail_position[1] + detail.height + 5,
            ),
            outline="#f2c94c",
            width=5,
        )
    if spec.highlight_box:
        left, top, right, bottom = spec.highlight_box
        draw.rectangle((left, top, right, bottom), outline="#f2c94c", width=5)
    draw.text((770, 110), spec.heading, fill="#6da6ff", font=_font(28))
    caption_y = 660 if len(crops) == 1 else 820
    _multiline(draw, spec.caption, (770, caption_y), 42, 43, "#f2f0ea")
    draw.text((80, 1030), f"Fuente: {spec.source_url}", fill="#84909e", font=_font(19))
    try:
        canvas.save(temporary, format="PNG", optimize=True)
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return destination


def _fit(image: Image.Image, bounds: tuple[int, int]) -> Image.Image:
    copy = image.copy()
    copy.thumbnail(bounds, Image.Resampling.LANCZOS)
    return copy


def _font(size: int):
    return ImageFont.truetype(FONT, size=size)


def _multiline(draw, text: str, position, size: int, width: int, color: str):
    lines = []
    for paragraph in text.splitlines():
        lines.extend(wrap(paragraph, width=width) or [""])
    draw.multiline_text(position, "\n".join(lines), fill=color, font=_font(size), spacing=14)

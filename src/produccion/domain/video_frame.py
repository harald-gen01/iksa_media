"""Línea de tiempo pura de la apertura y el cierre que envuelven el contenido."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Digest, Record, Text
from produccion.domain.video_assembly import FPS, Motion

FRAMER = "video-completo-v1"
FADE = 0.5  # Todos los difuminados.
BLACK, BANNER, COVER = 0.7, 1.0, 2.0
# Aire de la imagen del conductor antes y después de su voz.
HOST_LEAD, HOST_TAIL = 0.5, 0.3
# La música de marca suena a esta distancia de la voz; bajo la voz, como la de Lyria.
BRAND_BELOW_VOICE = 6.0
BRAND_DUCK_SECONDS = 0.3
OPENING_MUSIC_FADE_OUT = BLACK + FADE
CLOSING_MUSIC_FADE_IN, CLOSING_MUSIC_FADE_OUT = 1.0, 2.0


class Clip(Record):
    """Una pieza de la línea de tiempo; `fade_in` es el difuminado desde la anterior."""

    name: Text
    image: Text | None  # None: el contenido.
    motion: Motion
    seconds: float = Field(gt=0)  # Duración nominal, la mitad de cada difuminado incluida.
    fade_in: float = Field(ge=0)
    frames: int = Field(default=0, ge=0)  # Cuadros a renderizar.
    start_frame: int = Field(default=0, ge=0)  # Dónde empieza en el video completo.


def pieces(brand, cover, intro, outro):
    """Orden y tiempos nominales; `intro` y `outro` son (imagen, segundos de voz)."""
    (intro_image, intro_voice), (outro_image, outro_voice) = intro, outro
    host = HOST_LEAD + HOST_TAIL
    return [
        Clip(name="banner", image=brand.banner, motion="zoom_in", seconds=BANNER, fade_in=0),
        Clip(
            name="negro",
            image=brand.opening_background,
            motion="static",
            seconds=BLACK,
            fade_in=FADE,
        ),
        Clip(name="portada", image=cover, motion="zoom_out", seconds=COVER, fade_in=FADE),
        Clip(
            name="negro",
            image=brand.opening_background,
            motion="static",
            seconds=BLACK,
            fade_in=FADE,
        ),
        Clip(
            name="intro",
            image=intro_image,
            motion="zoom_in",
            seconds=host + intro_voice,
            fade_in=FADE,
        ),
        # Del intro al negro el corte es directo.
        Clip(
            name="negro", image=brand.opening_background, motion="static", seconds=BLACK, fade_in=0
        ),
        # El contenido usa sus cuadros reales; `seconds` no se usa.
        Clip(name="contenido", image=None, motion="static", seconds=1, fade_in=FADE),
        Clip(
            name="negro",
            image=brand.closing_background,
            motion="static",
            seconds=BLACK,
            fade_in=FADE,
        ),
        Clip(
            name="outro",
            image=outro_image,
            motion="zoom_out",
            seconds=host + outro_voice,
            fade_in=FADE,
        ),
        Clip(
            name="negro",
            image=brand.closing_background,
            motion="static",
            seconds=BLACK,
            fade_in=FADE,
        ),
        # El banner del cierre termina con un fundido a negro de FADE.
        Clip(name="banner", image=brand.banner, motion="zoom_in", seconds=BANNER, fade_in=FADE),
    ]


def layout(clips, content_frames):
    """Cuadros y arranque de cada pieza; cada difuminado reparte su mitad a cada lado.

    El contenido conserva sus cuadros exactos. Devuelve (piezas, cuadros totales).
    """
    placed, start = [], 0
    for index, clip in enumerate(clips):
        fade_out = clips[index + 1].fade_in if index + 1 < len(clips) else FADE
        frames = (
            content_frames
            if clip.image is None
            else round((clip.seconds + clip.fade_in / 2 + fade_out / 2) * FPS)
        )
        # El difuminado de entrada se monta sobre el final de la pieza anterior.
        start -= round(clip.fade_in * FPS)
        placed.append(clip.model_copy(update={"frames": frames, "start_frame": start}))
        start += frames
    return placed, start


def nominal_start(clip):
    """Segundo en que la pieza ya se ve completa, pasada la mitad de su difuminado."""
    return (clip.start_frame + round(clip.fade_in * FPS) / 2) / FPS


def shifted_scenes(scenes, offset, total):
    """Capítulos del contenido recorridos; el primero empieza en 0:00, como pide YouTube."""
    moved = []
    for index, scene in enumerate(scenes):
        start = 0.0 if index == 0 else scene.start_seconds + offset
        end = scenes[index + 1].start_seconds + offset if index + 1 < len(scenes) else total
        moved.append(scene.model_copy(update={"start_seconds": start, "end_seconds": end}))
    return moved


class FramedVideo(Record):
    contract_version: Literal[1] = 1
    framer: Text = FRAMER
    input_sha256: Digest
    content_path: Text
    content_sha256: Digest
    with_music: bool
    clips: list[Clip]
    inputs: dict[str, Digest]  # Marca, miniatura y piezas del conductor, con su hash.
    host_voice_tempo: float
    output_path: Text
    output_sha256: Digest
    duration_seconds: float = Field(gt=0)

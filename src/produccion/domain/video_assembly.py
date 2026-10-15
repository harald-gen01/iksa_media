"""Línea de tiempo determinista del video base: un visual y un movimiento por corte."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Digest, Record, Text

FPS = 30
RENDERER = "video-base-v2"
# Aire para transiciones en la edición: imagen sin voz antes del primer corte y
# después del último.
LEAD_IN_SECONDS = 1.0
TAIL_SECONDS = 1.0
LEAD_IN_FRAMES = round(LEAD_IN_SECONDS * FPS)
TAIL_FRAMES = round(TAIL_SECONDS * FPS)
ZOOM = 0.12
# La música queda a esta distancia de sonoridad (LU) por debajo de la voz.
MUSIC_BELOW_VOICE = 17.0
# La pista siguiente entra durante MUSIC_FADE_IN mientras la anterior termina de salir.
MUSIC_FADE_IN, MUSIC_FADE_OUT = 2.0, 5.0
Motion = Literal["static", "zoom_in", "zoom_out"]


class Segment(Record):
    cut_id: Text
    audio_path: Text
    visual_id: Text
    image_path: Text
    image_sha256: Digest
    audio_sha256: Digest
    motion: Motion
    start_seconds: float = Field(ge=0)
    frames: int = Field(gt=0)


class Scene(Record):
    number: int = Field(ge=1)
    scene_id: Text
    cut_ids: list[Text] = Field(min_length=1)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    atmosphere: str = ""
    energy: str = ""


class AssemblyManifest(Record):
    contract_version: Literal[1] = 1
    renderer: Text = RENDERER
    fps: int = FPS
    input_sha256: Digest
    segments: list[Segment] = Field(min_length=1)
    scenes: list[Scene]
    output_path: Text
    output_sha256: Digest
    duration_seconds: float = Field(gt=0)
    ffmpeg_version: Text


def timeline(cut_ids, durations, visuals):
    """Asigna a cada corte su visual, movimiento y cuadros exactos, sin deriva acumulada.

    Los datos van fijos. Una escena de varios cortes empieza con acercamiento y alterna;
    una escena de un solo corte toma el movimiento contrario al de la escena anterior.
    """
    by_cut, last = {}, "zoom_out"
    order = {cut_id: index for index, cut_id in enumerate(cut_ids)}
    for visual in sorted(visuals, key=lambda v: order.get(v["cut_ids"][0], len(order))):
        scenic = visual["type"] == "Escena realista"
        for index, cut_id in enumerate(visual["cut_ids"]):
            if cut_id in by_cut:
                raise ValueError(f"El corte {cut_id} tiene más de un visual.")
            motion = "static"
            if scenic:
                opposite = "zoom_out" if last == "zoom_in" else "zoom_in"
                motion = last = (
                    "zoom_in" if index == 0 and len(visual["cut_ids"]) > 1 else opposite
                )
            by_cut[cut_id] = (visual["visual_id"], motion)
    if set(by_cut) != set(cut_ids):
        raise ValueError("El plan visual no cubre exactamente los cortes del guion.")
    rows, elapsed = [], 0.0
    for cut_id in cut_ids:
        start, elapsed = elapsed, elapsed + durations[cut_id]
        frames = round(elapsed * FPS) - round(start * FPS)
        if frames < 1:
            raise ValueError(f"El corte {cut_id} es demasiado breve para el video.")
        visual_id, motion = by_cut[cut_id]
        rows.append(
            dict(cut_id=cut_id, visual_id=visual_id, motion=motion,
                 start_seconds=LEAD_IN_SECONDS + start, frames=frames)
        )
    return rows


def scene_marks(cut_ids, durations, scenes):
    """Tiempos de inicio y fin de cada escena musical sobre la narración ya desplazada."""
    starts, elapsed = {}, LEAD_IN_SECONDS
    for cut_id in cut_ids:
        starts[cut_id] = elapsed
        elapsed += durations[cut_id]
    marks = []
    for number, scene in enumerate(scenes, 1):
        first, last = scene["cut_ids"][0], scene["cut_ids"][-1]
        marks.append(
            Scene(
                number=number,
                scene_id=scene.get("scene_id") or f"escena_{number:03d}",
                cut_ids=scene["cut_ids"],
                start_seconds=starts[first],
                end_seconds=starts[last] + durations[last],
                atmosphere=scene.get("atmosphere", ""),
                energy=scene.get("energy", ""),
            )
        )
    return marks


def timecode(seconds):
    minutes, rest = divmod(round(seconds * 1000), 60_000)
    return f"{minutes:02d}:{rest // 1000:02d}.{rest % 1000:03d}"


class MusicTrack(Record):
    scene_id: Text
    path: Text
    sha256: Digest
    loudness_lufs: float
    gain_db: float
    # «aportada»: la colocó el usuario y responde por sus derechos; «generada»: tiene recibo.
    origin: Literal["aportada", "generada"] = "aportada"


class MusicMixManifest(Record):
    contract_version: Literal[1] = 1
    renderer: Text = RENDERER
    input_sha256: Digest
    base_path: Text
    base_sha256: Digest
    tracks: list[MusicTrack] = Field(min_length=1)
    silent_scenes: list[Text]
    voice_lufs: float
    below_voice_lu: float = MUSIC_BELOW_VOICE
    fade_out_seconds: float = MUSIC_FADE_OUT
    output_path: Text
    output_sha256: Digest

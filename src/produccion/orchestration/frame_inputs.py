"""Entradas del video completo: línea de tiempo, capítulos y capas de audio."""

from pathlib import Path

from produccion.domain.layout import contained_path
from produccion.domain.video_assembly import FPS, MUSIC_BELOW_VOICE
from produccion.domain.video_frame import (
    BRAND_BELOW_VOICE,
    CLOSING_MUSIC_FADE_IN,
    CLOSING_MUSIC_FADE_OUT,
    HOST_LEAD,
    OPENING_MUSIC_FADE_OUT,
    layout,
    nominal_start,
    pieces,
    shifted_scenes,
)
from produccion.integrations.audio_layers import Layer
from produccion.integrations.video_render import chapter_metadata


def _cover(state):
    keys = [
        k
        for k, ref in state.artifacts.items()
        if ref.kind == "youtube_thumbnail" and ref.status in ("produced", "approved")
    ]
    if not keys:
        raise ValueError("El video completo requiere la miniatura producida.")
    return state.artifacts[keys[-1]]


def plan(renderer, state, content, brand, brand_hashes, pieces_by_id):
    """(piezas colocadas, duración total, hashes de entrada, capítulos recorridos)."""
    cover = _cover(state)
    host = {}
    for segment, (sound, picture) in pieces_by_id.items():
        seconds = renderer.media.duration(contained_path(state.root, sound.path))
        host[segment] = (
            str(contained_path(state.root, picture.path)),
            seconds / brand.host_voice_tempo,
        )
    plain = contained_path(state.root, content.output_path)
    clips, frames = layout(
        pieces(
            brand, str(contained_path(state.root, cover.path)), host["intro_001"], host["outro_001"]
        ),
        round(renderer.media.duration(plain) * FPS),
    )
    total = frames / FPS
    inputs = {**brand_hashes, "portada": cover.sha256}
    for segment, (sound, picture) in pieces_by_id.items():
        inputs |= {f"{segment}_voz": sound.sha256, f"{segment}_imagen": picture.sha256}
    offset = next(c for c in clips if c.name == "contenido").start_frame / FPS
    return clips, total, inputs, chapter_metadata(shifted_scenes(content.scenes, offset, total))


def _voices(renderer, state, clips, brand, pieces_by_id, content_audio, reference):
    """Capas de la voz del contenido y del conductor, niveladas a la voz del contenido."""
    voice = renderer.loudness(reference)
    by_name = {c.name: c for c in clips if c.name in ("intro", "outro", "contenido")}
    spans = {}
    layers = [Layer(Path(content_audio), by_name["contenido"].start_frame / FPS)]
    for name, segment in (("intro", "intro_001"), ("outro", "outro_001")):
        sound = pieces_by_id[segment][0]
        path = contained_path(state.root, sound.path)
        start = nominal_start(by_name[name]) + HOST_LEAD
        seconds = renderer.media.duration(path) / brand.host_voice_tempo
        gain = max(-12.0, min(12.0, voice - renderer.loudness(path)))
        layers.append(Layer(path, start, gain, brand.host_voice_tempo))
        spans[name] = (start, start + seconds)
    return voice, layers, spans


def _brand_music(renderer, brand, clips, voice, spans, total):
    """INTRO.mp3 hasta que entra el contenido; la del cierre desde su primer negro."""
    index = next(n for n, c in enumerate(clips) if c.name == "contenido")
    content = clips[index]
    opening_end = (content.start_frame + round(content.fade_in * FPS)) / FPS
    closing_start = clips[index + 1].start_frame / FPS
    layers = []
    for path, start, end, fades, span in (
        (brand.intro_music, 0.0, opening_end, (0.0, OPENING_MUSIC_FADE_OUT), spans["intro"]),
        (
            brand.outro_music,
            closing_start,
            total,
            (CLOSING_MUSIC_FADE_IN, CLOSING_MUSIC_FADE_OUT),
            spans["outro"],
        ),
    ):
        level = renderer.loudness(path)
        full = min(0.0, voice - BRAND_BELOW_VOICE - level)
        low = min(0.0, voice - MUSIC_BELOW_VOICE - level)
        duck = (span[0] - start, span[1] - start, low)
        layers.append(
            Layer(
                Path(path),
                start,
                full,
                length=end - start,
                fade_in=fades[0],
                fade_out=fades[1],
                duck=duck,
            )
        )
    return layers


def audio_layers(renderer, state, clips, brand, pieces_by_id, content_audio, reference, music):
    """El video sin música lleva solo voces; el de música suma la de marca en sus tramos.

    `reference` es el contenido sin música: su voz fija la sonoridad de todo lo demás.
    """
    voice, layers, spans = _voices(
        renderer, state, clips, brand, pieces_by_id, content_audio, reference
    )
    if music:
        total = (clips[-1].start_frame + clips[-1].frames) / FPS
        layers += _brand_music(renderer, brand, clips, voice, spans, total)
    return layers

"""Tomas de un short y su línea de tiempo: qué cuadro va en cada bloque y cuánto dura.

Todo es estático. El hook usa la imagen principal; los demás bloques, sus visuales.
Una toma es la pareja imagen + cifra: si cambia cualquiera, cambia la imagen y entre
dos tomas siempre hay difuminado.
"""

from dataclasses import dataclass

from produccion.domain.video_assembly import FPS, LEAD_IN_SECONDS, TAIL_SECONDS


@dataclass(frozen=True)
class Take:
    block: str
    visual_id: str
    # Cifra en pantalla del bloque (display, fuente corta) o None.
    figure: tuple[str, str] | None


def takes(short, fmt):
    figures = {f.block: (f.display, f.short_source) for f in short.figures}
    result = []
    for n, block in enumerate(short.blocks):
        figure = figures.get(block.block) if block.block in fmt.figure_blocks else None
        visuals = [short.hook_visual_id] if n == 0 else block.visual_ids
        result += [Take(block.block, visual, figure) for visual in visuals]
    return result


@dataclass(frozen=True)
class Shot:
    path: str
    start_frame: int
    frames: int


def timeline(entries, durations, fmt):
    """Cuadros con su duración y el segundo en que entra la voz de cada bloque.

    `entries`: cuadros del short en orden (`block`, `path`); `durations`: segundos de
    voz por bloque. El hook cubre el aire inicial y su pausa; el último bloque, el
    aire final. Las fronteras van en cuadros enteros para no desfasar imagen y voz.
    """
    blocks = list(dict.fromkeys(entry["block"] for entry in entries))
    voice, at = {}, LEAD_IN_SECONDS
    for n, block in enumerate(blocks):
        voice[block] = at
        at += durations[block] + (fmt.hook_pause_seconds if n == 0 else 0)
    total = at + TAIL_SECONDS
    shots = []
    for n, block in enumerate(blocks):
        start = 0.0 if n == 0 else voice[block]
        end = voice[blocks[n + 1]] if n + 1 < len(blocks) else total
        frames = [entry for entry in entries if entry["block"] == block]
        share = (end - start) / len(frames)
        for k, entry in enumerate(frames):
            first = round((start + k * share) * FPS)
            shots.append(Shot(entry["path"], first, round((start + (k + 1) * share) * FPS) - first))
    return shots, voice, round(total * FPS)

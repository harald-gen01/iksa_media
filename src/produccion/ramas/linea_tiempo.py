"""Tomas de un short y su línea de tiempo: qué cuadro va en cada bloque y cuánto dura.

Todo es estático. Abre la portada de marca; el hook usa la imagen principal y los
demás bloques, sus visuales.
Una toma es la pareja imagen + cifra: si cambia cualquiera, cambia la imagen y entre
dos tomas siempre hay difuminado.
"""

from dataclasses import dataclass

from produccion.domain.video_assembly import FPS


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


def timeline(entries, durations, fmt, intro=None):
    """Cuadros con su duración y el segundo en que entra la voz de cada bloque.

    `entries`: cuadros del short en orden (`block`, `path`); `durations`: segundos de
    voz por bloque; `intro`: cuadro de la portada. La portada abre el aire inicial y el
    hook cubre el resto y su pausa; el último bloque, el aire final. Las fronteras van
    en cuadros enteros para no desfasar imagen y voz.
    """
    blocks = list(dict.fromkeys(entry["block"] for entry in entries))
    voice, at = {}, fmt.lead_in_seconds
    for n, block in enumerate(blocks):
        voice[block] = at
        at += durations[block] + (fmt.hook_pause_seconds if n == 0 else 0)
    total = at + fmt.tail_seconds
    opening = fmt.intro_seconds if intro else 0.0
    shots = [Shot(intro, 0, round(opening * FPS))] if intro else []
    for n, block in enumerate(blocks):
        start = opening if n == 0 else voice[block]
        end = voice[blocks[n + 1]] if n + 1 < len(blocks) else total
        frames = [entry for entry in entries if entry["block"] == block]
        share = (end - start) / len(frames)
        for k, entry in enumerate(frames):
            first = round((start + k * share) * FPS)
            shots.append(Shot(entry["path"], first, round((start + (k + 1) * share) * FPS) - first))
    return shots, voice, round(total * FPS)

"""Tomas de un short: qué imagen y qué cifra lleva cada bloque, en orden.

Todo es estático. El hook usa la imagen principal; los demás bloques, sus visuales.
Una toma es la pareja imagen + cifra: si cambia cualquiera, cambia la imagen y entre
dos tomas siempre hay difuminado.
"""

from dataclasses import dataclass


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

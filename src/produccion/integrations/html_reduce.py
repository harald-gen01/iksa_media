"""Reducir el texto de un HTML largo a lo que el brief necesita, sin modelos."""

from produccion.integrations.pdf_pages import page_ranges, select_pages

TEXT_LIMIT, BLOCK = 200_000, 4_000


def blocks_of(lines):
    """Agrupa líneas consecutivas en bloques de tamaño parecido, sin partir ninguna."""
    blocks, current, size = [], [], 0
    for line in lines:
        if current and size + len(line) > BLOCK:
            blocks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += len(line) + 1
    if current:
        blocks.append("\n".join(current))
    return blocks


def reduce_text(lines, facts):
    """Texto dentro del límite: los bloques con los hechos del brief, vecinos e iniciales.

    Devuelve (texto, nota). Un documento largo se reduce de forma declarada; no se rechaza.
    """
    blocks = blocks_of(lines)
    kept = select_pages(blocks, facts, page_limit=len(blocks), text_limit=TEXT_LIMIT)
    pieces, previous = [], None
    for index in kept:
        if previous is not None and index != previous + 1:
            pieces.append("[…]")
        pieces.append(blocks[index])
        previous = index
    note = (
        f" Documento largo: se conservan los bloques {page_ranges([i + 1 for i in kept])} de "
        f"{len(blocks)}; son los que contienen los hechos del brief, sus vecinos y los "
        "iniciales. «[…]» marca texto omitido."
    )
    return "\n".join(pieces), note

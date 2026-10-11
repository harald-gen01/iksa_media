"""Cobertura del guion por extractos literales: cada número y cada oración."""

import re

NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)")
# Cierre de oración seguido de espacio, o separación de párrafos. Decimales intactos.
BREAK = re.compile(r"(?<=[.!?…])\s+|\n\s*\n")


def excerpt_spans(script, excerpt):
    words = excerpt.split()
    if not words:
        return []
    pattern = r"\s+".join(re.escape(word) for word in words)
    return [match.span() for match in re.finditer(pattern, script)]


def has_literal_excerpt(script, excerpt):
    return bool(excerpt_spans(script, excerpt))


def uncovered_numbers(script, excerpts):
    covered = set()
    for excerpt in excerpts:
        for start, end in excerpt_spans(script, excerpt):
            for number in NUMBER.finditer(script):
                if start <= number.start() and number.end() <= end:
                    covered.add(number.span())
    return [number.group() for number in NUMBER.finditer(script) if number.span() not in covered]


def sentences(script):
    """Oraciones del guion como (identificador, inicio, fin, texto), en orden."""
    result, start = [], 0
    for end, following in [*((m.start(), m.end()) for m in BREAK.finditer(script)), (None, None)]:
        chunk = script[start:end]
        text = chunk.strip()
        if any(character.isalnum() for character in text):
            begin = start + len(chunk) - len(chunk.lstrip())
            result.append((f"o{len(result) + 1:03d}", begin, begin + len(text), text))
        if end is None:
            break
        start = following
    return result


def uncovered_sentences(script, excerpts, narrative_ids):
    """Oraciones que ni un extracto cubre completas ni el auditor declaró narrativas.

    Una oración queda cubierta solo si todas sus letras y cifras caen dentro de algún
    extracto: citar una parte no basta.
    """
    covered = bytearray(len(script))
    for excerpt in excerpts:
        for start, end in excerpt_spans(script, excerpt):
            covered[start:end] = b"\x01" * (end - start)
    narrative = set(narrative_ids)
    return [
        sentence_id
        for sentence_id, start, end, _ in sentences(script)
        if sentence_id not in narrative
        and not all(covered[i] for i in range(start, end) if script[i].isalnum())
    ]

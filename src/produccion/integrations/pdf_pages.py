"""Elegir qué páginas de un PDF largo se conservan, sin modelos ni reinterpretación."""

import re

NUMBER = r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])"


def select_pages(texts, facts, *, page_limit, text_limit):
    """Índices ordenados: páginas que contienen los hechos, sus vecinas y luego las iniciales."""
    if len(texts) <= page_limit and sum(map(len, texts)) <= text_limit:
        return list(range(len(texts)))
    flat = [" ".join(text.split()) for text in texts]
    numbers = [set(re.findall(NUMBER, text)) for text in flat]
    scores = {}
    for fact in facts:
        literal = " ".join(fact.split())
        wanted = set(re.findall(NUMBER, literal))
        for index, text in enumerate(flat):
            if literal and literal in text:
                scores[index] = scores.get(index, 0) + 2
            elif wanted and wanted <= numbers[index]:
                scores[index] = scores.get(index, 0) + 1
    order = []
    for index in sorted(scores, key=lambda i: (-scores[i], i)):
        order.extend((index, index - 1, index + 1))
    order.extend(range(len(texts)))
    chosen, used = set(), 0
    for index in order:
        if not 0 <= index < len(texts) or index in chosen or len(chosen) >= page_limit:
            continue
        if used + len(texts[index]) > text_limit:
            continue
        chosen.add(index)
        used += len(texts[index])
    return sorted(chosen)


def page_ranges(pages):
    """Describe páginas 1-based como «1–8, 212–215»."""
    ranges, start, previous = [], None, None
    for page in pages:
        if start is None:
            start = page
        elif page != previous + 1:
            ranges.append((start, previous))
            start = page
        previous = page
    if start is not None:
        ranges.append((start, previous))
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in ranges)

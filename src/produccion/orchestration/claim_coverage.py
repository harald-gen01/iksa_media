"""Cobertura de cada aparición numérica por extractos literales completos."""

import re

NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)")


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

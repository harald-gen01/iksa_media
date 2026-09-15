"""Cobertura de cada aparición numérica por extractos literales completos."""

import re

NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)")


def uncovered_numbers(script, excerpts):
    covered = set()
    for excerpt in excerpts:
        start = script.find(excerpt)
        while start != -1:
            end = start + len(excerpt)
            for number in NUMBER.finditer(script):
                if start <= number.start() and number.end() <= end:
                    covered.add(number.span())
            start = script.find(excerpt, start + 1)
    return [number.group() for number in NUMBER.finditer(script) if number.span() not in covered]

"""Localizar una banda numérica dentro de una página PDF sin OCR."""

import re

NUMBER = r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])"


def numeric_band(textpage, fact, *, prefer_lower=False):
    numbers = set(re.findall(NUMBER, fact))
    if not numbers:
        return None
    matches = {}
    for number in numbers:
        searcher = textpage.search(number, match_whole_word=True)
        boxes = []
        try:
            while match := searcher.get_next():
                start, count = match
                chars = [
                    textpage.get_charbox(index, loose=True) for index in range(start, start + count)
                ]
                boxes.append(
                    (
                        min(box[0] for box in chars),
                        min(box[1] for box in chars),
                        max(box[2] for box in chars),
                        max(box[3] for box in chars),
                    )
                )
        finally:
            searcher.close()
        if not boxes:
            return None
        matches[number] = boxes
    return tight_numeric_band(matches, prefer_lower=prefer_lower)


def tight_numeric_band(matches, *, prefer_lower=False):
    if prefer_lower and len(matches) == 1:
        box = min(next(iter(matches.values())), key=lambda item: item[1])
        return box[1], box[3]
    events = sorted(
        ((box[1] + box[3]) / 2, number, box) for number, boxes in matches.items() for box in boxes
    )
    counts, left, best, bands = {}, 0, None, []
    for right, (position, number, _) in enumerate(events):
        counts[number] = counts.get(number, 0) + 1
        while len(counts) == len(matches):
            window = events[left : right + 1]
            span = position - events[left][0]
            band = (min(item[2][1] for item in window), max(item[2][3] for item in window))
            if best is None or span < best - 0.01:
                best, bands = span, [band]
            elif abs(span - best) <= 0.01:
                bands.append(band)
            first = events[left][1]
            counts[first] -= 1
            if not counts[first]:
                del counts[first]
            left += 1
    unique = {(round(bottom, 2), round(top, 2)) for bottom, top in bands}
    return bands[0] if len(unique) == 1 else None

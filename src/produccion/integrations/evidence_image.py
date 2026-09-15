"""Convertir una fuente exacta a imagen conservando documento y ubicación."""

import io
import re
from urllib.parse import parse_qs, urlsplit

import pypdfium2 as pdfium
from PIL import Image

from produccion.integrations.pdf_evidence_crop import numeric_band
from produccion.integrations.production_render import landscape, png


def locate_page(texts, fact):
    normalized = " ".join(fact.split())
    literal = [index for index, text in enumerate(texts) if normalized in text]
    if len(literal) == 1:
        return literal[0]
    numbers = set(re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])", normalized))
    if not numbers:
        return None
    numeric = [
        index
        for index, text in enumerate(texts)
        if numbers <= set(re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])", text))
    ]
    if len(numeric) == 1:
        return numeric[0]
    words = {word.casefold() for word in re.findall(r"[^\W\d_]+", normalized) if len(word) >= 4}
    scores = {
        index: len(words & {word.casefold() for word in re.findall(r"[^\W\d_]+", texts[index])})
        for index in numeric
    }
    best = max(scores.values(), default=0)
    winners = [index for index, score in scores.items() if score == best]
    if best and len(winners) == 1:
        return winners[0]
    spans = {index: _number_span(texts[index], numbers) for index in winners}
    shortest = min(spans.values(), default=None)
    compact = [index for index, span in spans.items() if span == shortest]
    return compact[0] if best and len(compact) == 1 else None


def _number_span(text, numbers):
    pattern = r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])"
    found = []
    for position, token in enumerate(text.split()):
        found.extend(
            (position, number) for number in re.findall(pattern, token) if number in numbers
        )
    counts, left, best = {}, 0, len(text.split()) + 1
    for right, (position, number) in enumerate(found):
        counts[number] = counts.get(number, 0) + 1
        while len(counts) == len(numbers):
            best = min(best, position - found[left][0])
            first = found[left][1]
            counts[first] -= 1
            if not counts[first]:
                del counts[first]
            left += 1
    return best


def _crop_page(image, page_height, scale, band, revision):
    def crop(top, bottom):
        upper = max(0, round((page_height - min(page_height, top)) * scale))
        lower = min(image.height, round((page_height - max(0, bottom)) * scale))
        return image.crop((0, upper, image.width, lower))

    if revision >= 2 and band[1] + 150 < page_height:
        context = crop(band[1] + 180, band[1] + 150)
        detail = crop(band[1] + 25, band[0])
        separator = round(7 * scale)
        result = Image.new(
            "RGB", (image.width, context.height + separator + detail.height), "#101820"
        )
        result.paste(context, (0, 0))
        result.paste(detail, (0, context.height + separator))
        return result
    top_margin = 80 + min(revision, 1) * 100
    return crop(band[1] + top_margin, band[0])


def evidence_image(data, mime_type, url, fact, revision=0):
    if mime_type.startswith("image/"):
        return png(landscape(data, evidence=True)), "Imagen completa, sin recorte"
    if mime_type != "application/pdf":
        raise ValueError("La evidencia automática requiere imagen directa o PDF.")
    document = pdfium.PdfDocument(data)
    try:
        selected = parse_qs(urlsplit(url).fragment).get("page", [])
        page = int(selected[0]) - 1 if selected else None
        if page is None and fact:
            texts = []
            for index in range(min(len(document), 100)):
                textpage = document[index].get_textpage()
                try:
                    texts.append(" ".join(textpage.get_text_range().split()))
                finally:
                    textpage.close()
            page = locate_page(texts, fact)
        if page is None:
            if fact:
                raise ValueError("No se encontró una ubicación inequívoca del dato en el PDF.")
            page = 0
        if not 0 <= page < len(document):
            raise ValueError("La página solicitada no existe.")
        selected_page = document[page]
        width, height = selected_page.get_size()
        band = None
        if fact:
            textpage = selected_page.get_textpage()
            try:
                band = numeric_band(textpage, fact)
            finally:
                textpage.close()
        scale = 2.5 if band else 1.8
        if width * height * scale**2 > 40_000_000:
            raise ValueError("La página supera el límite de píxeles.")
        bitmap = selected_page.render(scale=scale)
        source = io.BytesIO()
        try:
            image = bitmap.to_pil()
            if band:
                image = _crop_page(image, height, scale, band, revision)
            image.save(source, format="PNG")
        finally:
            bitmap.close()
            selected_page.close()
        locator = f"Página {page + 1}, completa"
        if band:
            context = (
                ", contexto y detalle"
                if revision >= 2
                else ", contexto ampliado"
                if revision
                else ""
            )
            locator = f"Página {page + 1}, recorte vertical por cifras{context}"
        return png(landscape(source.getvalue(), evidence=True)), locator
    finally:
        document.close()

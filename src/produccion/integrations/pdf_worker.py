"""Proceso de extracción acotado; no ejecuta JavaScript ni sigue enlaces PDF."""

import json
import math
import re
import resource
import sys
from contextlib import closing
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw
from PIL import Image

from produccion.integrations.pdf_pages import select_pages


def visual_reasons(text, object_types):
    reasons = []
    if len(text.strip()) < 160 or "\ufffd" in text:
        reasons.append("texto_insuficiente")
    if raw.FPDF_PAGEOBJ_IMAGE in object_types:
        reasons.append("imagen")
    if len(re.findall(r"\d+(?:[.,]\d+)*", text)) >= 6:
        reasons.append("posible_tabla")
    return reasons


PRIORITY = ("texto_insuficiente", "imagen", "posible_tabla")
PAGE_LIMIT, TEXT_LIMIT, MEDIA_LIMIT, SCAN_LIMIT = 100, 200_000, 10_000_000, 1000


def render_pages(document, result, directory, scale, *, partial=False):
    """Renderiza las páginas visuales; en modo parcial omite las que no caben."""
    byte_total = 0
    rendered = []
    needed = [entry for entry in result if entry["reasons"]]
    if partial:
        needed.sort(key=lambda e: min(PRIORITY.index(r) for r in e["reasons"]))
    for entry in needed:
        with closing(document[entry["page"] - 1]) as page:
            width, height = page.get_size()
            if (
                not all(math.isfinite(n) and 0 < n <= 2000 for n in (width, height))
                or width * height * scale**2 > 8_000_000
            ):
                # Una página demasiado grande baja de escala o se omite; no anula el documento.
                if partial:
                    entry["image_omitted"] = True
                    continue
                for path in rendered:
                    path.unlink(missing_ok=True)
                return False
            image_name = f"pagina_{entry['page']:03d}.png"
            image_path = directory / image_name
            with closing(page.render(scale=scale, may_draw_forms=False)) as bitmap:
                with bitmap.to_pil() as image:
                    image.save(image_path, format="PNG")
                    raw_size = image_path.stat().st_size
                    with image.convert(
                        "P", palette=Image.Palette.ADAPTIVE, colors=128
                    ) as compact:
                        compact.save(image_path, format="PNG", optimize=True)
            if partial and byte_total + raw_size > MEDIA_LIMIT:
                image_path.unlink(missing_ok=True)
                entry["image_omitted"] = True
                continue
            rendered.append(image_path)
            byte_total += raw_size
            if byte_total > MEDIA_LIMIT:
                for path in rendered:
                    path.unlink(missing_ok=True)
                return False
            entry["image"] = image_name
    return True


def extract(source, directory, facts=()):
    result = []
    with closing(pdfium.PdfDocument(source)) as document:
        total_pages = len(document)
        if total_pages < 1:
            raise ValueError("PDF_PAGE_LIMIT")
        texts = []
        for index in range(min(total_pages, SCAN_LIMIT)):
            with closing(document[index]) as page, closing(page.get_textpage()) as textpage:
                oversized = textpage.count_chars() > 100_000
                text = "" if oversized else textpage.get_text_range(errors="replace")
                texts.append(text.replace("\r\n", "\n"))
        # Un documento largo conserva las páginas de sus hechos; nunca se descarta entero.
        selected = select_pages(texts, facts, page_limit=PAGE_LIMIT, text_limit=TEXT_LIMIT)
        for index in selected:
            with closing(document[index]) as page:
                types = {obj.type for obj in page.get_objects(max_depth=8)}
            reasons = visual_reasons(texts[index], types)
            result.append(dict(page=index + 1, text=texts[index], reasons=reasons, image=None))
        rendered = False
        for scale in (2, 1, 0.75):
            for entry in result:
                entry["image"] = None
            if render_pages(document, result, directory, scale):
                rendered = True
                break
        if not result:
            raise ValueError("PDF_TEXT_LIMIT")
        if not rendered:
            for entry in result:
                entry["image"] = None
            render_pages(document, result, directory, 0.75, partial=True)
            usable = any(e["image"] or "texto_insuficiente" not in e["reasons"] for e in result)
            if not usable:
                raise ValueError("PDF_MEDIA_LIMIT")
    (directory / "pages.json").write_text(json.dumps(result, ensure_ascii=False))
    (directory / "meta.json").write_text(json.dumps({"total_pages": total_pages}))


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    if sys.platform != "darwin":
        resource.setrlimit(resource.RLIMIT_AS, (2_000_000_000, 2_000_000_000))
    resource.setrlimit(resource.RLIMIT_FSIZE, (20_000_000, 20_000_000))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        facts = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else []
        extract(Path(sys.argv[1]), Path(sys.argv[2]), facts)
    except ValueError as error:
        allowed = {
            "PDF_PAGE_LIMIT",
            "PDF_TEXT_LIMIT",
            "PDF_PIXEL_LIMIT",
            "PDF_MEDIA_LIMIT",
        }
        if str(error) in allowed:
            (Path(sys.argv[2]) / "error.json").write_text(json.dumps({"code": str(error)}))
        sys.exit(2)
    except Exception:
        sys.exit(2)


if __name__ == "__main__":
    main()

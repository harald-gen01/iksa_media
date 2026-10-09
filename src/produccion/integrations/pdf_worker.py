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


def visual_reasons(text, object_types):
    reasons = []
    if len(text.strip()) < 160 or "\ufffd" in text:
        reasons.append("texto_insuficiente")
    if raw.FPDF_PAGEOBJ_IMAGE in object_types:
        reasons.append("imagen")
    if len(re.findall(r"\d+(?:[.,]\d+)*", text)) >= 6:
        reasons.append("posible_tabla")
    return reasons


def render_pages(document, result, directory, scale):
    byte_total = 0
    rendered = []
    for entry in result:
        if not entry["reasons"]:
            continue
        with closing(document[entry["page"] - 1]) as page:
            width, height = page.get_size()
            if not all(math.isfinite(n) and 0 < n <= 2000 for n in (width, height)):
                raise ValueError("PDF_PIXEL_LIMIT")
            if width * height * scale**2 > 8_000_000:
                raise ValueError("PDF_PIXEL_LIMIT")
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
            rendered.append(image_path)
            byte_total += raw_size
            if byte_total > 10_000_000:
                for path in rendered:
                    path.unlink(missing_ok=True)
                return False
            entry["image"] = image_name
    return True


def extract(source, directory):
    result, text_total = [], 0
    with closing(pdfium.PdfDocument(source)) as document:
        if not 1 <= len(document) <= 100:
            raise ValueError("PDF_PAGE_LIMIT")
        for index in range(len(document)):
            with closing(document[index]) as page:
                with closing(page.get_textpage()) as textpage:
                    if textpage.count_chars() > 100_000:
                        raise ValueError("PDF_TEXT_LIMIT")
                    text = textpage.get_text_range(errors="replace").replace("\r\n", "\n")
                text_total += len(text)
                if text_total > 200_000:
                    raise ValueError("PDF_TEXT_LIMIT")
                types = {obj.type for obj in page.get_objects(max_depth=8)}
                reasons = visual_reasons(text, types)
                result.append(dict(page=index + 1, text=text, reasons=reasons, image=None))
        rendered = False
        for scale in (2, 1, 0.75):
            for entry in result:
                entry["image"] = None
            if render_pages(document, result, directory, scale):
                rendered = True
                break
        if not rendered:
            raise ValueError("PDF_MEDIA_LIMIT")
    (directory / "pages.json").write_text(json.dumps(result, ensure_ascii=False))


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    if sys.platform != "darwin":
        resource.setrlimit(resource.RLIMIT_AS, (2_000_000_000, 2_000_000_000))
    resource.setrlimit(resource.RLIMIT_FSIZE, (20_000_000, 20_000_000))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        extract(Path(sys.argv[1]), Path(sys.argv[2]))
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

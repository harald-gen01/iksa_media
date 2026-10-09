"""Derivación reproducible de Markdown y páginas sin llamadas a modelos."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from produccion.integrations.pdf_pages import page_ranges


def extract_pdf(source, facts=()):
    with TemporaryDirectory(prefix="produccion-pdf-") as temporary:
        directory = Path(temporary)
        (directory / "facts.json").write_text(json.dumps(list(facts), ensure_ascii=False))
        environment = {
            key: os.environ[key] for key in ("PATH", "LANG", "TMPDIR") if key in os.environ
        }
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "produccion.integrations.pdf_worker",
                    str(source),
                    temporary,
                    str(directory / "facts.json"),
                ],
                cwd=temporary,
                env=environment,
                timeout=45,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise ValueError("PDF_EXTRACTION_TIMEOUT") from None
        if result.returncode:
            error_file = directory / "error.json"
            if error_file.exists():
                error = json.loads(error_file.read_text()).get("code")
                if error in {
                    "PDF_PAGE_LIMIT",
                    "PDF_TEXT_LIMIT",
                    "PDF_PIXEL_LIMIT",
                    "PDF_MEDIA_LIMIT",
                }:
                    raise ValueError(error)
            raise ValueError("PDF_EXTRACTION_FAILED")
        pages = json.loads((directory / "pages.json").read_text())
        total = json.loads((directory / "meta.json").read_text())["total_pages"]
        files, markdown = {}, []
        if len(pages) < total:
            markdown.append(
                "Documento truncado: se extrajeron las páginas "
                f"{page_ranges([p['page'] for p in pages])} de {total}. "
                "El resto no forma parte de esta evidencia y no puede sustentar afirmaciones.\n"
            )
        for page in pages:
            markdown.extend([f"## Página {page['page']}", "", page["text"], ""])
            if page["image"]:
                files[page["image"]] = (directory / page["image"]).read_bytes()
                markdown.append("Revisión visual necesaria: " + ", ".join(page["reasons"]) + "\n")
            elif page.get("image_omitted"):
                markdown.append(
                    "Imagen omitida por límite de medios; solo se dispone del texto extraído.\n"
                )
        files["contenido.md"] = ("\n".join(markdown) + "\n").encode()
        return len(pages), files

"""Derivación reproducible de Markdown y páginas sin llamadas a modelos."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def extract_pdf(source):
    with TemporaryDirectory(prefix="produccion-pdf-") as temporary:
        directory = Path(temporary)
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
        files, markdown = {}, []
        for page in pages:
            markdown.extend([f"## Página {page['page']}", "", page["text"], ""])
            if page["image"]:
                files[page["image"]] = (directory / page["image"]).read_bytes()
                markdown.append("Revisión visual necesaria: " + ", ".join(page["reasons"]) + "\n")
        files["contenido.md"] = ("\n".join(markdown) + "\n").encode()
        return len(pages), files

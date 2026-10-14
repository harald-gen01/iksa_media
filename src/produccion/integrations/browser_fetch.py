"""Segundo intento de adquisición: contenido público que solo existe tras ejecutar JavaScript."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from produccion.integrations.html_extract import extract_html

WORKER = "produccion.integrations.browser_worker"
CODES = {
    "SOURCE_ACCESS_CONTROL",
    "SOURCE_BROWSER_TIMEOUT",
    "SOURCE_BROWSER_UNAVAILABLE",
    "SOURCE_BROWSER_FAILED",
}


class BrowserRenderer:
    """Ejecuta el navegador en un subproceso sin credenciales ni perfil del usuario."""

    def render(self, url):
        with TemporaryDirectory(prefix="produccion-navegador-") as temporary:
            directory = Path(temporary)
            environment = {key: os.environ[key] for key in ("PATH", "LANG") if key in os.environ}
            # Navegador instalado dentro del ambiente virtual; perfil y temporales desechables.
            environment.update(PLAYWRIGHT_BROWSERS_PATH="0", HOME=temporary, TMPDIR=temporary)
            try:
                result = subprocess.run(
                    [sys.executable, "-m", WORKER, url, temporary],
                    cwd=temporary,
                    env=environment,
                    timeout=75,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                raise ValueError("SOURCE_BROWSER_TIMEOUT") from None
            if result.returncode:
                error_file = directory / "error.json"
                code = json.loads(error_file.read_text())["code"] if error_file.exists() else ""
                known = code in CODES or code.startswith("SOURCE_HTTP_STATUS_")
                raise ValueError(code if known else "SOURCE_BROWSER_FAILED")
            return (directory / "rendered.html").read_bytes()


def extract_html_source(data, url, renderer=None, facts=()):
    """Extrae el HTML recibido; si su texto depende de JavaScript, usa el DOM renderizado."""
    try:
        pages, files = extract_html(data, facts=facts)
        return pages, files, False
    except ValueError as error:
        if str(error) != "HTML_CONTENT_UNAVAILABLE" or renderer is None:
            raise
    rendered = renderer.render(url)
    pages, files = extract_html(
        rendered, rendered_sha256=hashlib.sha256(rendered).hexdigest(), facts=facts
    )
    return pages, files, True

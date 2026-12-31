"""Render reproducible de una página PDF para conservar evidencia documental."""

import io
from contextlib import closing
from pathlib import Path

import pypdfium2 as pdfium

from produccion.integrations.isolated_process import call_isolated, serve
from produccion.storage.files import atomic_write


def render_pdf_page(source: Path, page_number: int, destination: Path, scale: float = 2.5) -> Path:
    """Renderiza una página numerada desde uno, sin modificar el documento."""
    source, destination = source.resolve(), destination.resolve()
    if not source.is_file():
        raise ValueError("El PDF de origen no existe.")
    if page_number < 1:
        raise ValueError("La página PDF debe numerarse desde uno.")
    if destination.exists():
        raise ValueError(f"El destino ya existe: {destination}")
    request = {"page_number": page_number, "scale": scale}
    _, image = call_isolated("produccion.pdf_render", source.read_bytes(), request)
    destination.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(destination, image)
    return destination


def _render(data, request):
    with closing(pdfium.PdfDocument(data)) as document:
        if request["page_number"] > len(document):
            raise ValueError(f"El PDF solo contiene {len(document)} páginas.")
        with closing(document[request["page_number"] - 1]) as page:
            width, height = page.get_size()
            if width * height * request["scale"] ** 2 > 40_000_000:
                raise ValueError("La página supera el límite de píxeles.")
            with closing(page.render(scale=request["scale"])) as bitmap:
                output = io.BytesIO()
                bitmap.to_pil().save(output, format="PNG", optimize=True)
    return {}, output.getvalue()


if __name__ == "__main__":
    serve(_render)

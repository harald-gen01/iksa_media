"""Render reproducible de una página PDF para conservar evidencia documental."""

from pathlib import Path

import pypdfium2 as pdfium


def render_pdf_page(source: Path, page_number: int, destination: Path, scale: float = 2.5) -> Path:
    """Renderiza una página numerada desde uno, sin modificar el documento."""
    source, destination = source.resolve(), destination.resolve()
    if not source.is_file():
        raise ValueError("El PDF de origen no existe.")
    if page_number < 1:
        raise ValueError("La página PDF debe numerarse desde uno.")
    if destination.exists():
        raise ValueError(f"El destino ya existe: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp")
    if temporary.exists():
        raise ValueError(f"Existe un render temporal pendiente: {temporary}")

    document = pdfium.PdfDocument(source)
    try:
        if page_number > len(document):
            raise ValueError(f"El PDF solo contiene {len(document)} páginas.")
        image = document[page_number - 1].render(scale=scale).to_pil()
        try:
            image.save(temporary, format="PNG", optimize=True)
            temporary.replace(destination)
        finally:
            image.close()
    finally:
        document.close()
        if temporary.exists():
            temporary.unlink()
    return destination

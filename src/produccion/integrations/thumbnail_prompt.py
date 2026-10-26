"""Construir fondo y estilo local sin filtrar órdenes tipográficas al modelo."""

import re


def thumbnail_background_prompt(option, channel_rules=()):
    elements = "; ".join(
        item for item in option["thumbnail_elements"] if not item.casefold().startswith("texto:")
    )
    style = " ".join(
        rule.split(":", 1)[1].strip()
        for rule in channel_rules
        if rule.casefold().startswith("miniaturas:")
    )
    style_line = f"Estilo del canal: {style} " if style else ""
    return (
        "Fondo horizontal 16:9 de miniatura de YouTube, fotográfico, dramático y de alto "
        "contraste, con fondo oscuro y un color de acento saturado. "
        f"Representar exactamente estos elementos: {elements}. "
        f"{style_line}"
        "Colocar al sujeto principal grande en la mitad derecha. Sin personas, rostros, "
        "manos, siluetas ni figuras humanas, aunque la descripción las mencione. Dejar el tercio "
        "izquierdo oscuro y vacío para añadir el copy localmente. "
        "Mantener relaciones, edades y objetos descritos; no sustituir objetos ni inventar "
        "menores, billetes, documentos o grafías. "
        "Sin texto, letras, cifras, logotipos ni marcas. El copy se añade localmente."
    )


def thumbnail_highlight(option):
    match = re.search(r'[“"]([^”"]+)[”"]\s+en amarillo', option["thumbnail_spec"], re.I)
    return match.group(1) if match else None

"""Construir fondo y estilo local sin filtrar órdenes tipográficas al modelo."""

import re

NO_PEOPLE = re.compile(r"\b(sin|ni|prohibir|no\s+\w+)\s+(personas|rostros|figuras\s+humanas)", re.I)


def forbids_people(option):
    """El empaque decide si hay personas; el generador debe recibir esa decisión explícita."""
    return bool(NO_PEOPLE.search(option.get("thumbnail_spec", "")))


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
    subject = (
        ". Sin personas, rostros, manos, siluetas ni figuras humanas."
        if forbids_people(option)
        else "; si es una persona, mostrar su rostro de frente con una emoción clara y natural."
    )
    return (
        "Fondo horizontal 16:9 de miniatura de YouTube, fotográfico, dramático y de alto "
        "contraste, con fondo oscuro y un color de acento saturado. "
        f"Representar exactamente estos elementos: {elements}. "
        f"{style_line}"
        f"Colocar al sujeto principal grande en la mitad derecha{subject} Dejar el tercio "
        "izquierdo oscuro y vacío para añadir el copy localmente. "
        "Mantener relaciones, edades y objetos descritos; no sustituir objetos ni inventar "
        "menores, billetes, documentos o grafías. "
        "Sin texto, letras, cifras, logotipos ni marcas. El copy se añade localmente."
    )


def thumbnail_highlight(option):
    match = re.search(r'[“"]([^”"]+)[”"]\s+en amarillo', option["thumbnail_spec"], re.I)
    return match.group(1) if match else None

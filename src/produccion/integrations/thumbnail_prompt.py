"""Construir un fondo de miniatura sin filtrar órdenes tipográficas al modelo."""


def thumbnail_background_prompt(option):
    elements = "; ".join(option["thumbnail_elements"])
    return (
        "Fondo horizontal 16:9 de miniatura documental, sobrio y de alto contraste. "
        f"Representar exactamente estos elementos: {elements}. "
        "Reservar una franja superior limpia y oscura para añadir el copy localmente. "
        "Mantener relaciones, edades y objetos descritos; no inventar menores. "
        "La cartera puede estar cerrada o vacía: sin billetes, documentos ni grafías. "
        "Sin texto, letras, cifras, logotipos ni marcas. El copy se añade localmente."
    )

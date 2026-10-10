"""Fallas del proveedor con resultado conocido: se cobran y admiten otro intento."""

# El proveedor respondió y no hay salida aplicable; no queda nada incierto que reconciliar.
KNOWN_FAILED = frozenset(
    {
        "ModelBehaviorError",
        "gemini_invalid_result",
        "gemini_http_500",
        "gemini_http_502",
        "gemini_http_503",
        "gemini_http_504",
    }
)


def diagnostic_of(error):
    return getattr(error, "diagnostic", None) or type(error).__name__


def known_failure(error):
    """Motivo de resolución automática, o None si el resultado es realmente incierto."""
    diagnostic = diagnostic_of(error)
    if diagnostic not in KNOWN_FAILED:
        return None
    return f"El proveedor respondió sin salida aplicable: {diagnostic}."

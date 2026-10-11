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
    # Lyria respondió sin una pista utilizable; su código ya dice el motivo.
    if diagnostic not in KNOWN_FAILED and not diagnostic.startswith("lyria_"):
        return None
    return f"El proveedor respondió sin salida aplicable: {diagnostic}."


# Salidas recibidas que incumplen la cobertura exigida: la omisión es del especialista.
INCOMPLETE_OUTPUT = frozenset(
    {
        "sentence_not_classified",
        "narrative_sentence_unknown",
        "numeric_claim_not_mapped",
        "claim_excerpt_not_literal",
    }
)


def retryable_output(error):
    """Motivo para cobrar y repetir una salida incompleta, o None si no aplica."""
    code = getattr(error, "diagnostic_code", None)
    return f"La salida no cubre lo exigido: {code}." if code in INCOMPLETE_OUTPUT else None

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


# HTTP 429: límite de uso o saldo agotado. La guía de errores de Gemini
# (ai.google.dev/gemini-api/docs/troubleshooting) no dice si se cobra; se cuenta
# contra la política para protegerla y no se reintenta solo, porque con saldo
# agotado la misma guía pide no reintentar.
LIMIT = "El proveedor rechazó por límite de uso o saldo"


def provider_limit(error):
    """Motivo si el proveedor respondió 429, o None."""
    diagnostic = diagnostic_of(error)
    if diagnostic == "gemini_http_429" or "http=429" in diagnostic.split(";"):
        return f"{LIMIT}: {diagnostic}."
    return None


def limited(attempt):
    """El intento se cerró por un 429: reanudar puede pedirlo otra vez."""
    return (attempt.resolution_reason or "").startswith(LIMIT)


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


# Rechazos que el propio especialista puede corregir si sabe qué partes fallaron.
CORRECTABLE_OUTPUT = frozenset(
    {
        "claim_ids_not_consecutive",
        "claim_source_not_in_brief",
        "claim_url_mismatch",
        "claim_source_not_retrieved",
        "claim_inaccessible_without_retrieval_failure",
        "music_cuts_not_covered",
        "visual_too_many_cuts",
        "visual_cut_unknown",
        "visual_cuts_not_consecutive",
        "visual_coverage_incomplete",
        "visual_cuts_overlap",
        "visual_source_not_in_brief",
        "visual_recipe_invalid",
        "host_cuts_repeated",
        "host_cuts_unknown",
        "host_too_many_words",
        "host_closing_missing",
        "metadata_chapters_without_times",
        "validator_verdict_not_allowed",
    }
)


def output_note(error):
    """Código y partes de una salida rechazada que admite otro intento, o None."""
    code = getattr(error, "diagnostic_code", None)
    if code not in INCOMPLETE_OUTPUT | CORRECTABLE_OUTPUT:
        return None
    return getattr(error, "note", None) or code


def retryable_output(error):
    """Motivo para cobrar y repetir una salida rechazada, o None si no aplica."""
    note = output_note(error)
    if note is None:
        return None
    if error.diagnostic_code in INCOMPLETE_OUTPUT:
        return f"La salida no cubre lo exigido: {note}."
    return f"La salida incumple su contrato: {note}."


# Fallas que rechazan la salida misma; una caída del servidor no le dice nada al modelo.
SCHEMA_FAILURES = frozenset({"ModelBehaviorError", "gemini_invalid_result"})


def rejection_note(error):
    """Código y partes que explican al siguiente intento por qué se rechazó, o None."""
    note = output_note(error)
    if note is not None:
        return note
    return "output_schema_invalid" if diagnostic_of(error) in SCHEMA_FAILURES else None

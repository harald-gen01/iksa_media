"""Aviso al especialista de que su salida anterior del mismo trabajo fue rechazada."""

import json

ACTION = (
    "Tu salida anterior para esta misma solicitud fue rechazada por el motor con este "
    "código. Corrige solo eso y conserva lo demás."
)


def with_rejection(contents, request):
    """Añade previous_rejection al mensaje solo cuando la solicitud trae nota."""
    if request.retry_note is None:
        return contents
    note = {"previous_rejection": {"code": request.retry_note, "action": ACTION}}
    if isinstance(contents, str):
        return json.dumps({**json.loads(contents), **note}, ensure_ascii=False)
    # Mensajes con partes (fuentes o imágenes adjuntas): la nota va como una parte más.
    from google.genai import types

    return [*contents, types.Part.from_text(text=json.dumps(note, ensure_ascii=False))]

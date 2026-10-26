"""Caché explícita de OpenAI: solo se guardan las instrucciones del agente.

Con la caché implícita, OpenAI guardaba cada llamada completa con recargo, pero los datos
del video nunca se repiten y nada se reusaba. Las instrucciones sí se repiten entre
llamadas del mismo agente; en el campo `instructions` no admiten punto de guardado, así
que viajan como primer mensaje del desarrollador.
"""

CACHE_OPTIONS = {"mode": "explicit", "ttl": "30m"}


def cached_input(instructions: str, data: str) -> list[dict]:
    """Instrucciones con su punto de guardado y, después, los datos de esta llamada."""
    return [
        {
            "role": "developer",
            "content": [
                {
                    "type": "input_text",
                    "text": instructions,
                    "prompt_cache_breakpoint": {"mode": "explicit"},
                }
            ],
        },
        {"role": "user", "content": data},
    ]

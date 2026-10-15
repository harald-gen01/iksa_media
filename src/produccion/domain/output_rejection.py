"""Rechazo de una salida que el propio especialista puede corregir en otro intento."""

import re

# Solo identificadores cortos: nunca frases ni texto libre de la respuesta del modelo.
SAFE_ID = re.compile(r"[\w.,%$-]{1,40}")
MAX_DETAILS = 12


def safe_ids(values):
    unique = dict.fromkeys(str(value) for value in values)
    return [value for value in unique if SAFE_ID.fullmatch(value)][:MAX_DETAILS]


class OutputRejected(ValueError):
    """Código del motor más los identificadores de la salida que lo provocaron."""

    def __init__(self, code, details=(), message=None):
        self.diagnostic_code = code
        self.details = safe_ids(details)
        super().__init__(message or code)

    @property
    def note(self):
        return f"{self.diagnostic_code}: {', '.join(self.details)}" if self.details else (
            self.diagnostic_code
        )


def raise_first(checks, error=OutputRejected):
    """Lanza el primer código con partes fallidas, en el orden de gravedad de `checks`."""
    for code, details in checks:
        if details:
            raise error(code, details)

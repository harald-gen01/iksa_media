"""Identidad declarada en las descargas de fuentes públicas."""

import json

from produccion.config import system_root

AGENT = "ProductionEvidence/1.0"


def user_agent(path=None):
    """Añade el correo de contacto configurado; sitios como SEC EDGAR lo exigen."""
    try:
        contact = json.loads((path or system_root() / ".produccion.json").read_bytes()).get(
            "contact_email"
        )
    except (OSError, ValueError, AttributeError):
        contact = None
    return f"{AGENT} {contact}" if contact else AGENT

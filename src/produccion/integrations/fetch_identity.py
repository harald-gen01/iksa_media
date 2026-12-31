"""Identidad declarada en las descargas de fuentes públicas."""

import json

from produccion.config import system_root

AGENT = "ProductionEvidence/1.0"
CONTACT_DOMAIN = "sec.gov"


def user_agent(host, path=None):
    """Añade el correo de contacto solo para la SEC, que lo exige; nadie más lo recibe."""
    host = host.lower().rstrip(".")
    if host != CONTACT_DOMAIN and not host.endswith("." + CONTACT_DOMAIN):
        return AGENT
    try:
        contact = json.loads((path or system_root() / ".produccion.json").read_bytes()).get(
            "contact_email"
        )
    except (OSError, ValueError, AttributeError):
        contact = None
    return f"{AGENT} {contact}" if contact else AGENT

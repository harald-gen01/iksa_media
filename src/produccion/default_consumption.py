"""Política comercial canónica leída desde la documentación operativa."""

import json
from pathlib import Path

from produccion.config import system_root
from produccion.domain.consumption import ConsumptionLimits
from produccion.orchestration.consumption_policy import register_policy

START = "<!-- CONSUMPTION_POLICY_CANONICAL_START -->"
END = "<!-- CONSUMPTION_POLICY_CANONICAL_END -->"
FENCE = "```json\n"


def canonical_limits(root: Path | None = None) -> ConsumptionLimits:
    path = (root or system_root()) / "arquitectura/consumo_automatico.md"
    text = path.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("La política canónica requiere marcadores únicos.")
    block = text.split(START, 1)[1].split(END, 1)[0].strip()
    if not block.startswith(FENCE) or not block.endswith("```"):
        raise ValueError("La política canónica requiere un único bloque JSON.")
    raw = block[len(FENCE) : -3].strip()
    try:
        return ConsumptionLimits.model_validate(json.loads(raw))
    except (json.JSONDecodeError, TypeError):
        raise ValueError("La política comercial canónica no contiene JSON válido.") from None


def ensure_canonical_policy(project_root, *, store=None):
    limits = canonical_limits().model_dump(mode="json")
    return register_policy(
        project_root,
        limits,
        "configuracion_automatica",
        "Política comercial canónica del sistema",
        store=store,
    )

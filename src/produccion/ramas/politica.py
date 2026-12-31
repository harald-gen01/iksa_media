"""Política de consumo de una rama, tomada de los límites de su plataforma."""

from produccion.domain.consumption import ConsumptionPolicy
from produccion.domain.fingerprints import fingerprint
from produccion.ramas.plataforma import Platform


def platform_policy(project_id, platform: Platform, previous=None) -> ConsumptionPolicy:
    # Igual que YouTube registra la política canónica al crear el video.
    return ConsumptionPolicy(
        project_id=project_id,
        version=previous.version + 1 if previous else 1,
        previous_id=f"politica_v{previous.version:03d}" if previous else None,
        previous_sha256=fingerprint(previous) if previous else None,
        limits=platform.limits,
        registered_by="configuracion_automatica",
        reason=f"Límites de ramas/{platform.platform_id}/limites.json "
        f"({platform.sha256['limites.json'][:12]})",
    )

"""Plan ficticio local para probar agrupación, cobertura y persistencia."""

import json

from produccion.domain.cuts import CutManifest
from produccion.domain.visual import VisualInput, VisualPlan


def simulated_plan(payload):
    data = VisualInput.model_validate(payload)
    cuts = CutManifest.model_validate(json.loads(data.cuts.content)).cuts
    visuals = []
    for index in range(0, len(cuts), 2):
        group = cuts[index : index + 2]
        key = f"visual_{len(visuals) + 1:03d}"
        visuals.append(
            dict(
                visual_id=key,
                cut_ids=[cut.cut_id for cut in group],
                act=group[0].act or "Sin acto identificado (SIMULACIÓN)",
                filename=f"{key}_explicacion_prueba.png",
                function="Explicar",
                description="SIMULACIÓN: comparación conceptual ficticia; no usar para publicar.",
                type="Visual explicativo",
                movement="Estático",
                exact_fact=None,
                required_source=None,
                status="Pendiente",
            )
        )
    return VisualPlan(visuals=visuals)

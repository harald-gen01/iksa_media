"""Una corrección dirigida a un recurso no puede alterar el resto del plan visual."""

import json
import re


def scoped_plan(request, output):
    """Conserva el plan vigente y toma del autor solo el recurso que el revisor rechazó."""
    review, previous = request.input.get("production_review"), request.input.get("previous_plan")
    if request.agent_id != "visual_producer" or not review or not previous:
        return output
    cause = json.loads(review["content"])["input"]["resource_key"]
    visual_id = cause.rsplit(":", 1)[-1]
    if not re.fullmatch(r"visual_\d{3}", visual_id):
        return output  # Rechazo del plan completo: el autor responde por todo el plan.
    fixed = next((v for v in output.get("visuals", []) if v.get("visual_id") == visual_id), None)
    if fixed is None:
        return output
    current = json.loads(previous["content"])["output"]["visuals"]
    return {
        **output,
        "visuals": [
            {**fixed, "cut_ids": visual["cut_ids"]} if visual["visual_id"] == visual_id else visual
            for visual in current
        ],
    }

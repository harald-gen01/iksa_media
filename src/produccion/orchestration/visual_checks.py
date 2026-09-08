"""Cruces deterministas entre plan, recursos y artefactos visuales."""


def validate_visual_assets(state, plan, assets):
    if assets.plan_id != state.active_visual_plan_id or {
        resource.visual_id for resource in assets.resources
    } != {visual.visual_id for visual in plan.visuals}:
        raise ValueError("los recursos visuales no corresponden al plan")
    resources = {resource.visual_id: resource for resource in assets.resources}
    for visual in plan.visuals:
        resource = resources[visual.visual_id]
        expected = {
            "Evidencia real": "source_only",
            "Escena realista": "narrative_generation",
            "Visual explicativo": "deterministic_render",
        }[visual.type]
        artifact = state.artifacts.get(visual.visual_id)
        enabled = artifact is not None and artifact.status == "produced"
        if (
            resource.acquisition != expected
            or resource.required_source != visual.required_source
            or enabled != (resource.status == "verified")
        ):
            raise ValueError(f"procedencia o verificación incompatible: {visual.visual_id}")

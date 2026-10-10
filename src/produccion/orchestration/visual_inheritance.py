"""Un recurso que no cambió entre versiones del plan conserva archivo, prompt y revisiones."""

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.visual_assets import VisualAssets
from produccion.storage.authorization import artifact_document
from produccion.storage.project_store import ProjectStore


def legacy_prompt_key(plan_id, visual_id):
    return f"prompt_{plan_id}_{visual_id}"


def prompt_value(resource):
    return {
        "prompt": resource["prompt"],
        "render_spec": resource["render_spec"],
        "source_url": resource["required_source"],
        "route": resource["acquisition"],
    }


def prompt_key(state, plan_id, resource):
    """Clave por contenido: el mismo prompt conserva su artefacto y su revisión."""
    legacy = legacy_prompt_key(plan_id, resource["visual_id"])
    if legacy in state.artifacts:
        return legacy
    return f"prompt_{resource['visual_id']}_{fingerprint(prompt_value(resource))[:16]}"


def plan_visuals(state, plan_id):
    visuals = artifact_document(state, plan_id)["output"]["visuals"]
    return {visual["visual_id"]: visual for visual in visuals}


def review_plan(state, assets, plan, visual_id):
    """El revisor de una imagen recibe solo su recurso; así su revisión sobrevive al plan."""
    first = legacy_prompt_key(assets["plan_id"], assets["resources"][0]["visual_id"])
    if first in state.artifacts:
        return plan  # Plan producido antes de la herencia: conserva sus revisiones completas.
    return {"visuals": [v for v in plan["visuals"] if v["visual_id"] == visual_id]}


def _not_rejected(state, visual_id):
    """Sin revisión todavía, o aprobado para el guion vigente; un rechazo nunca se hereda."""
    review_id = state.production_reviews.get(visual_id)
    if review_id is None:
        return True
    review = artifact_document(state, review_id)
    return (review["script_id"], review["output"]["verdict"]) == (
        state.active_script_id,
        "APROBADO",
    )


def inherit(state, manifest):
    """Copia recibo y verificación de los recursos idénticos del manifiesto anterior."""
    previous_id = max(
        (key for key, ref in state.artifacts.items() if ref.kind == "visual_assets"), default=None
    )
    if previous_id is None:
        return manifest
    previous = VisualAssets.model_validate(artifact_document(state, previous_id))
    if (previous.instruction_sha256, previous.simulated) != (
        manifest.instruction_sha256,
        manifest.simulated,
    ):
        return manifest
    before, after = plan_visuals(state, previous.plan_id), plan_visuals(state, manifest.plan_id)
    produced = {r.visual_id: r for r in previous.resources if r.receipt and r.status != "rejected"}
    result = manifest.model_copy(deep=True)
    for resource in result.resources:
        old = produced.get(resource.visual_id)
        if old is None or before.get(resource.visual_id) != after[resource.visual_id]:
            continue
        blank = dict(status="pending", receipt=None, verification=None, blocker=resource.blocker)
        path = contained_path(state.root, old.target_path)
        if (
            old.model_copy(update=blank) != resource
            or not path.is_file()
            or ProjectStore.file_digest(path) != old.receipt.sha256
            or not _not_rejected(state, old.visual_id)
        ):
            continue
        resource.status, resource.receipt = old.status, old.receipt
        resource.verification, resource.blocker = old.verification, None
    return VisualAssets.model_validate(result.model_dump())

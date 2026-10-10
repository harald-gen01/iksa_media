"""Recursos activos completos con originales y procedencia documental comprobable."""

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.visual_assets import VisualAssets
from produccion.orchestration.production_targets import prompt_review_required, review_targets
from produccion.orchestration.visual_inheritance import prompt_key
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.execution_profiles import load_profile
from produccion.storage.project_store import ProjectStore


def check_commercial_assets(state):
    assets = VisualAssets.model_validate(artifact_document(state, state.active_visual_assets_id))
    targets, checked = review_targets(state), []
    plan = artifact_document(state, state.active_visual_plan_id)["output"]
    if assets.plan_sha256 != state.artifacts[state.active_visual_plan_id].sha256:
        raise ValueError("Los recursos pertenecen a otro hash del plan.")
    for resource in assets.resources:
        key = resource.visual_id
        prompt = prompt_key(state, assets.plan_id, resource.model_dump())
        prompt_missing = prompt not in state.artifacts or (
            prompt_review_required(resource.model_dump()) and prompt not in targets
        )
        if resource.status != "verified" or not resource.receipt or prompt_missing:
            raise ValueError(f"Recurso o prompt incompleto: {key}.")
        if (
            not resource.verification
            or resource.verification.reviewed_by != state.production_reviews.get(key)
        ):
            raise ValueError("La verificación visual no corresponde a Gemini vigente.")
        visual = next(v for v in plan["visuals"] if v["visual_id"] == key)
        origin = resource.receipt.origin
        document = artifact_document(state, origin)
        if (
            document["specification"]["route"] != resource.acquisition
            or document["details"]["route"] != resource.acquisition
        ):
            raise ValueError("La procedencia binaria no coincide con la ruta del recurso.")
        spec = document["specification"]
        # Un recurso heredado conserva el recibo del plan en que se produjo, con su mismo visual.
        same_visual = spec.get("visual_sha256") == fingerprint(visual)
        if (
            document["output_sha256"] != resource.receipt.sha256
            or not (same_visual or spec.get("plan_sha256") == assets.plan_sha256)
            or spec["target_id"] != key
        ):
            raise ValueError("El recibo visual pertenece a otro recurso o plan.")
        check_binary_origin(state, origin, document)
        checked.append(origin)
        if resource.acquisition == "source_only":
            if (
                str(resource.receipt.source_url) != visual["required_source"]
                or document["specification"]["source_url"] != visual["required_source"]
            ):
                raise ValueError("La evidencia no corresponde a la fuente exacta aprobada.")
            if (
                not resource.receipt.simulated
                and document["details"].get("source_url") != visual["required_source"]
            ):
                raise ValueError("El original no procede de la fuente registrada.")
            checked.append(origin.removesuffix("_recibo") + "_origen")
    version = state.artifacts[state.active_packaging_id].version
    thumbnail = f"miniatura_youtube_v{version:03d}"
    if thumbnail not in targets or state.artifacts[thumbnail].status != "produced":
        raise ValueError("Falta miniatura física revisada.")
    for key, ref in state.artifacts.items():
        if ref.kind != "asset_response":
            continue
        doc = artifact_document(state, key)
        spec = doc["specification"]
        if (
            spec.get("target_id") == thumbnail
            and doc["output_sha256"] == targets[thumbnail].target_sha256
        ):
            if spec.get("packaging_sha256") != state.artifacts[state.active_packaging_id].sha256:
                continue
            check_binary_origin(state, key, doc)
            return [*checked, key]
    raise ValueError("Falta procedencia de la miniatura vigente.")


def check_binary_origin(state, key, doc):
    simulated = (
        artifact_document(state, state.active_promotion_id).get("execution", "simulated")
        == "simulated"
    )
    if doc["details"]["simulated"] != simulated:
        raise ValueError("El recurso mezcla ejecución real y simulada.")
    if not simulated and doc["specification"]["route"] in ("narrative_generation", "thumbnail"):
        profile = load_profile(state)
        if doc["details"]["model"] != profile.image_model or not any(
            a.status == "received"
            and a.work_key == fingerprint(doc["specification"])
            and a.receipt_id == key
            and a.provider == "openai"
            and a.resource == "images"
            for a in load_ledger(state).attempts
        ):
            raise ValueError("La imagen carece de modelo o consumo autorizado vigente.")
    if doc["specification"]["route"] == "thumbnail_recomposition":
        parent_key = doc["details"].get("source_receipt")
        parent = artifact_document(state, parent_key)
        # El fondo procede de la misma miniatura o de la versión que el usuario corrigió.
        origin = state.artifacts.get(parent["specification"].get("target_id"))
        if (
            parent_key == key
            or parent["source_sha256"] != doc["source_sha256"]
            or origin is None
            or origin.kind != "youtube_thumbnail"
        ):
            raise ValueError("La recomposición no enlaza el original de la miniatura.")
        check_binary_origin(state, parent_key, parent)
    for suffix, field in (("imagen", "output_sha256"), ("origen", "source_sha256")):
        ref = state.artifacts[key.removesuffix("_recibo") + "_" + suffix]
        if (
            ref.status != "approved"
            or ref.sha256 != doc[field]
            or ProjectStore.file_digest(contained_path(state.root, ref.path)) != doc[field]
        ):
            raise ValueError("El original binario no coincide con el recibo.")

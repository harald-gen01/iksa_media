"""Vistas de revisión sin identidad del autor, ligadas a los artefactos activos."""

import json

from produccion.domain.production_review import ProductionReviewInput, ReviewMedia
from produccion.orchestration.narration import narration
from produccion.orchestration.production_evidence import source_media
from produccion.orchestration.visual_inheritance import prompt_key, review_plan
from produccion.storage.authorization import artifact_document

TEXT_FIELDS = {
    "visual_producer": "active_visual_plan_id",
    "host_segments_writer": "active_host_segments_id",
    "music_producer": "active_music_id",
    "packaging_producer": "active_packaging_id",
    "metadata_producer": "active_metadata_id",
}


def prompt_review_required(resource):
    return resource["acquisition"] in ("generation", "narrative_generation")


def visual_author_revision(target):
    if target.kind != "image" or not target.target_id.startswith("visual_"):
        return False
    resource = json.loads(target.material)["resource"]
    return resource["acquisition"] in ("deterministic_render", "narrative_generation")


def text_review_resource_key(state, role, artifact_id):
    document = artifact_document(state, artifact_id)
    feedback_id = document.get("production_feedback_id")
    if role != "visual_producer" or not feedback_id:
        return role
    cause = artifact_document(state, feedback_id)["input"]["resource_key"]
    return role if cause == role else f"{role}:{cause}"


def thumbnail_id(state):
    if not state.active_packaging_id:
        return None
    version = state.artifacts[state.active_packaging_id].version
    return f"miniatura_youtube_v{version:03d}"


def thumbnail_resource_key(state, key):
    review_id = state.production_reviews.get(key)
    if review_id:
        return artifact_document(state, review_id)["input"]["resource_key"]
    return "thumbnail:" + key


def review_targets(state):
    if not state.active_script_id or not state.active_brief_id:
        return {}
    context = {
        "brief": artifact_document(state, state.active_brief_id)["output"],
        "script": artifact_document(state, state.active_script_id)["output"],
    }
    targets = {}
    for role, field in TEXT_FIELDS.items():
        key = getattr(state, field)
        if key:
            ref = state.artifacts[key]
            targets[key] = ProductionReviewInput(
                target_id=key,
                target_sha256=ref.sha256,
                resource_key=text_review_resource_key(state, role, key),
                kind="text",
                material=json.dumps(artifact_document(state, key)["output"], ensure_ascii=False),
                context={**context, "cuts": narration(state)}
                if role == "visual_producer"
                else context,
                media=[],
            )
    if state.active_visual_assets_id:
        assets = artifact_document(state, state.active_visual_assets_id)
        plan = artifact_document(state, state.active_visual_plan_id)["output"]
        for resource in assets["resources"]:
            key = prompt_key(state, assets["plan_id"], resource)
            if key in state.artifacts and prompt_review_required(resource):
                targets[key] = ProductionReviewInput(
                    target_id=key,
                    target_sha256=state.artifacts[key].sha256,
                    resource_key="prompt:" + resource["visual_id"],
                    kind="text",
                    material=json.dumps(artifact_document(state, key), ensure_ascii=False),
                    context=context,
                    media=[],
                )
            if resource["receipt"]:
                key = resource["visual_id"]
                ref = state.artifacts[key]
                originals, evidence = source_media(state, resource)
                own = next(v["cut_ids"] for v in plan["visuals"] if v["visual_id"] == key)
                public_resource = {
                    k: v
                    for k, v in resource.items()
                    if k not in ("status", "verification", "blocker")
                }
                public_resource["receipt"] = {
                    k: v
                    for k, v in resource["receipt"].items()
                    if k not in ("model", "registered_by")
                }
                targets[key] = ProductionReviewInput(
                    target_id=key,
                    target_sha256=resource["receipt"]["sha256"],
                    resource_key="image:" + key,
                    kind="image",
                    material=json.dumps(
                        {
                            "plan": review_plan(state, assets, plan, key),
                            "resource": public_resource,
                        },
                        ensure_ascii=False,
                    ),
                    context={**context, **evidence, "cuts": narration(state, own)},
                    media=[
                        ReviewMedia(
                            path=ref.path,
                            sha256=resource["receipt"]["sha256"],
                            mime_type="image/png",
                        ),
                        *originals,
                    ],
                )
    if state.active_packaging_id:
        key = thumbnail_id(state)
        ref = state.artifacts.get(key)
        if ref and ref.status != "pending":
            targets[key] = ProductionReviewInput(
                target_id=key,
                target_sha256=ref.sha256,
                resource_key=thumbnail_resource_key(state, key),
                kind="image",
                material=json.dumps(
                    artifact_document(state, state.active_packaging_id)["output"],
                    ensure_ascii=False,
                ),
                context=context,
                media=[ReviewMedia(path=ref.path, sha256=ref.sha256, mime_type="image/png")],
            )
    return targets

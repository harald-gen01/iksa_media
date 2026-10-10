"""Invalidación selectiva al revisar explícitamente la configuración fijada."""

from produccion.domain.states import WorkflowState as S
from produccion.orchestration.invalidation import DERIVED_FIELDS

ROLE_FIELDS = {
    "idea_producer": "active_idea_id",
    "research_producer": "active_brief_id",
    "writer": "active_script_id",
    "validator": "active_diagnosis_id",
    "claim_auditor": "active_claim_audit_id",
    "script_cutter": "active_cuts_id",
    "audio_producer": "active_audio_id",
    "visual_producer": "active_visual_plan_id",
    "visual_asset_producer": "active_visual_assets_id",
    "host_segments_writer": "active_host_segments_id",
    "music_producer": "active_music_id",
    "packaging_producer": "active_packaging_id",
    "metadata_producer": "active_metadata_id",
    "production_validator": "active_validation_id",
    "production_packager": "active_delivery_id",
}
EDGES = {
    "idea_producer": {"research_producer"},
    "research_producer": {"writer"},
    "writer": {"validator", "script_cutter"},
    "validator": {"claim_auditor"},
    "claim_auditor": {"script_cutter"},
    "script_cutter": {
        "audio_producer",
        "visual_producer",
        "host_segments_writer",
        "music_producer",
        "packaging_producer",
        "metadata_producer",
    },
    "visual_producer": {"visual_asset_producer", "packaging_producer"},
    "visual_asset_producer": {"packaging_producer"},
    "packaging_producer": {"metadata_producer"},
}


def affected_roles(previous, profile):
    affected = {
        role
        for role in previous.roles.keys() | profile.roles.keys()
        if previous.roles.get(role) != profile.roles.get(role)
    }
    if previous.image_model != profile.image_model:
        affected.update({"visual_asset_producer", "packaging_producer"})
    while True:
        extended = affected | {child for role in affected for child in EDGES.get(role, ())}
        if extended == affected:
            return affected
        affected = extended


def _physical_outputs_exist(state, role):
    if role != "visual_asset_producer":
        return True
    return any(
        artifact.kind == "visual_asset" and artifact.status != "pending"
        for artifact in state.artifacts.values()
    )


def invalidate_profile(old, candidate, previous, profile):
    affected = affected_roles(previous, profile)
    active = {role for role in affected if role in ROLE_FIELDS and getattr(old, ROLE_FIELDS[role])}
    reviewer_active = "production_reviewer" in affected and bool(old.production_reviews)
    if (active or reviewer_active) and old.stage in (
        S.EDITING_BY_USER,
        S.READY_TO_PUBLISH,
        S.PUBLISHED_BY_USER,
    ):
        raise ValueError("El proyecto ya está en entrega humana; crea una nueva producción.")
    if "production_reviewer" in affected and old.production_reviews:
        candidate.production_reviews = {}
        candidate.active_validation_id = candidate.active_delivery_id = None
        if old.stage == S.READY_FOR_EDIT:
            candidate.stage = S.PRODUCTION
    if not active:
        return
    changed = {role for role in previous.roles if previous.roles[role] != profile.roles.get(role)}
    if previous.image_model != profile.image_model:
        changed.add("visual_asset_producer")
    physical_change = any(
        role in active and role in changed and _physical_outputs_exist(old, role)
        for role in {"script_cutter", "audio_producer", "visual_asset_producer"}
    )
    if physical_change:
        # Los archivos físicos usan nombres ligados al guion. Una nueva versión del
        # guion es necesaria para regenerarlos sin sobrescribir material producido.
        from produccion.orchestration.invalidation import invalidate_script_derivatives

        invalidate_script_derivatives(candidate)
        candidate.stage = S.RESEARCH
        return
    for role in affected:
        if role in ROLE_FIELDS:
            setattr(candidate, ROLE_FIELDS[role], None)
    candidate.active_validation_id = candidate.active_delivery_id = None
    if "script_cutter" in affected:
        for field in DERIVED_FIELDS:
            setattr(candidate, field, None)
        candidate.cut_ids, candidate.visual_coverage, candidate.pending = [], {}, []
    elif "visual_producer" in affected:
        candidate.visual_coverage = {}
    if active & {"idea_producer", "research_producer", "writer", "validator", "claim_auditor"}:
        if candidate.active_promotion_id:
            candidate.active_promotion_id = None
        if "idea_producer" in active:
            candidate.stage = S.IDEA
        elif "research_producer" in active:
            candidate.stage = S.RESEARCH
        elif "writer" in active:
            candidate.stage = S.WRITING if old.validator_round < 3 else S.RESEARCH
        elif "validator" in active:
            candidate.stage = S.VALIDATING if old.validator_round < 3 else S.RESEARCH
        else:
            candidate.stage = S.AUDITING_CLAIMS
        if old.workflow_mode == "comercial_automatico" and old.active_promotion_id:
            # La promoción y el TXT están ligados a la versión de guion; reabrir la historia
            # permite obtener una versión nueva sin alterar una autorización histórica.
            candidate.stage = S.RESEARCH
    elif old.stage == S.READY_FOR_EDIT:
        candidate.stage = S.PRODUCTION

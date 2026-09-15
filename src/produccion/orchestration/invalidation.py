"""Invalidar punteros derivados sin borrar su historial inmutable."""


DERIVED_FIELDS = (
    "active_cuts_id",
    "active_audio_id",
    "active_visual_plan_id",
    "active_visual_assets_id",
    "active_host_segments_id",
    "active_music_id",
    "active_packaging_id",
    "active_metadata_id",
    "active_validation_id",
    "active_delivery_id",
)


def invalidate_script_derivatives(state) -> None:
    if state.active_promotion_id:
        state.active_promotion_id = None
    for field in DERIVED_FIELDS:
        setattr(state, field, None)
    state.cut_ids = []
    state.visual_coverage = {}
    state.pending = []
    if state.production_e_started:
        state.active_audio_quality_id = None
        state.production_reviews = {}

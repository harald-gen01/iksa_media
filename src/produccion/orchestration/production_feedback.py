"""Entregar diagnósticos al autor conservando las entradas de cada versión."""

from produccion.orchestration.departments import read_input
from produccion.orchestration.production_targets import (
    TEXT_FIELDS,
    review_targets,
    thumbnail_id,
    visual_author_revision,
)
from produccion.storage.authorization import artifact_document
from produccion.storage.production_reviews import (
    current_review,
    reframing_id,
    rejection_count,
    require_review_budget,
)


def rejected_target(state, role):
    targets = review_targets(state)
    if role == "packaging_producer":
        target = targets.get(thumbnail_id(state))
        review = current_review(state, target) if target else None
        if (
            review
            and review.verdict == "CORREGIR"
            and rejection_count(state, target.resource_key) >= 3
        ):
            return target
    key = getattr(state, TEXT_FIELDS[role])
    candidates = [targets[key]] if key in targets else []
    if role == "visual_producer":
        candidates += [
            target
            for target in targets.values()
            if target.resource_key.startswith("prompt:") or visual_author_revision(target)
        ]
    for target in candidates:
        review = current_review(state, target)
        if review and review.verdict == "CORREGIR":
            require_review_budget(state, target.resource_key)
            return target
    return None


def feedback(state, role):
    if not state.production_e_started or role not in TEXT_FIELDS:
        return {}
    key = getattr(state, TEXT_FIELDS[role])
    if not key:
        return {}
    target = rejected_target(state, role)
    if target:
        marker = reframing_id(state, target.resource_key)
        if marker and rejection_count(state, target.resource_key) == 0:
            # Primera corrección tras el replanteamiento: el autor recibe el diagnóstico acumulado.
            return {"production_review": read_input(state, marker)}
        return {"production_review": read_input(state, state.production_reviews[target.target_id])}
    inherited = artifact_document(state, key).get("production_feedback_id")
    return {"production_review": read_input(state, inherited)} if inherited else {}


def visual_feedback(state):
    """Corregir exige el plan vigente: el autor cambia lo señalado y devuelve el plan entero."""
    review = feedback(state, "visual_producer")
    if not review:
        return review
    inherited = artifact_document(state, state.active_visual_plan_id).get("previous_plan_id")
    previous = (
        state.active_visual_plan_id if rejected_target(state, "visual_producer") else inherited
    )
    return {**review, "previous_plan": read_input(state, previous)} if previous else review


def correction_required(state, role):
    return bool(state.production_e_started and rejected_target(state, role))

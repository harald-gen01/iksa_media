"""Validación de revisiones y conteo de rechazos por recurso y guion."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.production_review import ProductionReview
from produccion.storage.authorization import artifact_document
from produccion.storage.execution_profiles import load_profile


def current_review(state, target):
    key = state.production_reviews.get(target.target_id)
    if not key:
        return None
    doc = artifact_document(state, key)
    if doc["input"] != target.model_dump(mode="json"):
        return None
    if doc["script_id"] != state.active_script_id:
        return None
    if doc["executor"] != "simulated":
        profile = load_profile(state)
        expected = profile.roles.get("production_reviewer") if profile else None
        if not expected or (expected.provider, expected.model, expected.instruction_sha256) != (
            "gemini",
            doc["model"],
            doc["instruction_sha256"],
        ):
            return None
    return ProductionReview.model_validate(doc["output"])


def rejection_count(state, resource_key):
    count = 0
    profile = load_profile(state)
    for key, ref in state.artifacts.items():
        if ref.kind != "production_review":
            continue
        doc = artifact_document(state, key)
        same_resource = doc["input"]["resource_key"] == resource_key
        author_role = resource_key.split(":", 1)[0]
        author = profile.roles.get(author_role) if profile else None
        target_doc = (
            artifact_document(state, doc["input"]["target_id"])
            if same_resource and author and doc["input"]["target_id"] in state.artifacts
            else {}
        )
        if (
            doc["script_id"] == state.active_script_id
            and same_resource
            and doc["output"]["verdict"] == "CORREGIR"
            and (not author or target_doc.get("instruction_sha256") == author.instruction_sha256)
        ):
            count += 1
    return count


def require_review_budget(state, resource_key):
    if rejection_count(state, resource_key) >= 3:
        raise AutomationFailure(
            "REVIEW_LIMIT",
            "El recurso acumuló tres rechazos; requiere replanteamiento.",
            agent_id="production_reviewer",
            work_key=resource_key,
        )

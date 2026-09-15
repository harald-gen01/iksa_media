"""Conservar promoción histórica solo si ningún perfil descendiente cambia Editorial."""

from produccion.storage.execution_profiles import load_profile

EDITORIAL = ("idea_producer", "research_producer", "writer", "validator", "claim_auditor")


def promotion_profile_metadata(state, promotion, metadata, files=None):
    origin = promotion.execution_profile_id
    if not origin or metadata.get("execution_profile_id") == origin:
        return metadata
    original = load_profile(state.model_copy(update={"execution_profile_id": origin}), files)
    key, seen = state.execution_profile_id, set()
    while key != origin:
        if not key or key in seen:
            raise ValueError("El perfil de promoción no es ancestro del perfil vigente.")
        seen.add(key)
        current = load_profile(state.model_copy(update={"execution_profile_id": key}), files)
        if (
            current.execution != original.execution
            or current.transport_policy != original.transport_policy
        ):
            raise ValueError("El transporte de promoción cambió.")
        if any(current.roles.get(role) != original.roles.get(role) for role in EDITORIAL):
            raise ValueError("Un perfil descendiente cambió la autorización editorial.")
        key = current.previous_id
    return {
        **metadata,
        "execution_profile_id": origin,
        "execution_profile_sha256": state.artifacts[origin].sha256,
    }

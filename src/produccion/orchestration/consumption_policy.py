"""Registrar o ampliar explícitamente una política sin reiniciar consumo."""

from produccion.domain.consumption import ConsumptionLimits, ConsumptionPolicy
from produccion.domain.layout import contained_path
from produccion.storage.consumption_documents import load_policy, stage_document
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore


def register_policy(root, limits, actor, reason, store=None):
    store = store or ProjectStore()
    state = store.load(root)
    with file_lock(contained_path(state.root, ".execution.lock")):
        state, issues = store.verify(root)
        if issues:
            raise ValueError("Verifica la integridad antes de registrar consumo.")
        if state.workflow_mode != "comercial_automatico":
            raise ValueError("Esta política corresponde al modo comercial.")
        limits = ConsumptionLimits.model_validate(limits)
        previous = load_policy(state)
        if previous and previous.limits == limits:
            return state
        policy = ConsumptionPolicy(
            project_id=state.project_id,
            version=previous.version + 1 if previous else 1,
            previous_id=state.consumption_policy_id,
            previous_sha256=state.artifacts[state.consumption_policy_id].sha256
            if previous
            else None,
            limits=limits,
            registered_by=actor,
            reason=reason,
        )
        candidate, files = state.model_copy(deep=True), {}
        key = f"politica_consumo_v{policy.version:03d}"
        stage_document(candidate, key, policy, "consumption_policy", files)
        candidate.consumption_policy_id = key
        return store.save(candidate, state.revision, generated_files=files)

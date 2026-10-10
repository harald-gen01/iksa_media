"""Autorizar el brief por política comercial, sin checkpoint humano."""

from produccion.domain.models import ArtifactRecord
from produccion.domain.promotion import BriefAuthorization
from produccion.domain.states import WorkflowState
from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.departments import read_input
from produccion.orchestration.invalidation import invalidate_script_derivatives
from produccion.storage.authorization import BRIEF_AUTHORIZATION_KIND, brief_authorization_id
from produccion.storage.project_store import digest


def authorize_brief(store, state, execution):
    """Abre el ciclo editorial cuando el brief vigente superó sus controles automáticos."""
    if state.workflow_mode != WorkflowMode.COMMERCIAL:
        raise ValueError("La autorización técnica del brief requiere modo comercial.")
    if state.stage != WorkflowState.AWAITING_BRIEF_APPROVAL:
        raise ValueError("El proyecto no tiene un brief pendiente de autorización.")
    key = state.active_brief_id
    brief = read_input(state, key)
    controls = ["contrato_research_output", "integridad_sha256"]
    if execution == "real":
        from produccion.orchestration.document_evidence import load_evidence
        from produccion.orchestration.research_authorization import preflight_with_policy_batch

        if not load_evidence(state, approved=False):
            state = preflight_with_policy_batch(store, state)
            if state.stage != WorkflowState.AWAITING_BRIEF_APPROVAL:
                return state
        controls.append("preflight_fuentes")
    authorization_id = brief_authorization_id(key)
    authorization = BriefAuthorization(
        authorization_id=authorization_id,
        project_id=state.project_id,
        execution=execution,
        brief_id=key,
        brief_version=brief.version,
        brief_sha256=brief.sha256,
        controls=controls,
        execution_profile_id=state.execution_profile_id,
    )
    content = authorization.model_dump_json(indent=2) + "\n"
    path = f"10_manifiestos/{authorization_id}.json"
    candidate = state.model_copy(deep=True)
    candidate.artifacts[authorization_id] = ArtifactRecord(
        path=path,
        kind=BRIEF_AUTHORIZATION_KIND,
        version=brief.version,
        status="approved",
        sha256=digest(content.encode()),
        producer="orchestrator_general",
    )
    candidate.artifacts[key].status = "approved"
    candidate.artifacts[key + "_lectura"].status = "approved"
    invalidate_script_derivatives(candidate)
    candidate.editorial_cycle += 1
    candidate.validator_round = 0
    candidate.active_script_id = None
    candidate.active_diagnosis_id = None
    candidate.last_verdict = None
    candidate.stage = WorkflowState.WRITING
    return store.save(candidate, state.revision, generated_files={path: content})

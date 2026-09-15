"""Barreras de persistencia del modo comercial y sus autorizaciones."""

from produccion.domain.states import WorkflowState as S
from produccion.domain.workflow_mode import WorkflowMode
from produccion.storage.promotion_checks import validate_promotion

PRODUCTION_STAGES = {
    S.PRODUCTION,
    S.READY_FOR_EDIT,
    S.EDITING_BY_USER,
    S.READY_TO_PUBLISH,
    S.PUBLISHED_BY_USER,
}


def validate_workflow_change(old, candidate, files):
    if candidate.workflow_mode != old.workflow_mode:
        raise ValueError("No se puede cambiar el modo de un proyecto existente.")
    if candidate.workflow_mode == WorkflowMode.SUPERVISED:
        if candidate.active_promotion_id:
            raise ValueError("El modo supervisado no admite promoción automática.")
        return
    if any(a.checkpoint == "guion" for a in candidate.approvals):
        raise ValueError("El modo comercial no registra aprobación humana del guion.")
    if candidate.stage == S.AWAITING_SCRIPT_APPROVAL:
        raise ValueError("El modo comercial usa promoción automática del guion.")
    if candidate.stage in PRODUCTION_STAGES:
        if old.stage not in PRODUCTION_STAGES and old.stage != S.AUDITING_CLAIMS:
            raise ValueError("La promoción requiere finalizar la auditoría factual.")
        validate_promotion(candidate, files)
    elif candidate.active_promotion_id:
        raise ValueError("Fuera de producción debe invalidarse la promoción activa.")

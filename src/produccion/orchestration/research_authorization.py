"""Abrir la única segunda tanda de Investigación tras agotar el preflight de fuentes."""

import json

from produccion.domain.automation import AutomationFailure
from produccion.domain.models import ArtifactRecord, utc_now
from produccion.domain.states import WorkflowState
from produccion.orchestration.research_preflight import (
    all_reports_for_cycle,
    attempt_limit,
    current_batch,
    preflight_brief,
    rejected_urls,
    reports_for_cycle,
)
from produccion.storage.project_store import digest


def authorize_second_batch(store, state, *, authorized_by, reason):
    if state.stage != WorkflowState.RESEARCH:
        raise ValueError("La autorización requiere un bloqueo en Investigación.")
    if current_batch(state) != 1:
        raise ValueError("El proyecto ya utilizó su única tanda adicional de Investigación.")
    if len(reports_for_cycle(state)) < attempt_limit(state):
        raise ValueError("La primera tanda de Investigación aún no está agotada.")
    if not authorized_by.strip() or not reason.strip():
        raise ValueError("La autorización requiere responsable y motivo.")
    failures = [
        failure
        for report in all_reports_for_cycle(state)
        for failure in report["failures"]
    ]
    document = {
        "project_id": str(state.project_id),
        "editorial_cycle": state.editorial_cycle,
        "batch": 2,
        "authorized_by": authorized_by,
        "reason": reason,
        "authorized_at": utc_now().isoformat(),
        "failures": failures,
        "rejected_urls": sorted(rejected_urls(state)),
        "required_action": (
            "Crear un candidato nuevo sin reutilizar ninguna URL rechazada. "
            "No ampliar límites ni solicitar una tercera tanda."
        ),
    }
    content = (
        json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    )
    key = f"autorizacion_preflight_c{state.editorial_cycle:03d}_b002"
    path = f"10_manifiestos/{key}.json"
    candidate = state.model_copy(deep=True)
    candidate.artifacts[key] = ArtifactRecord(
        path=path,
        kind="source_preflight_authorization",
        version=2,
        status="approved",
        sha256=digest(content.encode()),
        producer="orchestrator_general",
    )
    candidate.active_diagnosis_id = key
    return store.save(candidate, state.revision, generated_files={path: content})


POLICY_AUTHORITY = "commercial_policy"


def policy_batch_if_exhausted(store, state):
    """Sustituye fuentes por política: abre la segunda tanda sin intervención humana."""
    if (
        state.stage != WorkflowState.RESEARCH
        or current_batch(state) != 1
        or len(reports_for_cycle(state)) < attempt_limit(state)
    ):
        return state
    return authorize_second_batch(
        store,
        state,
        authorized_by=POLICY_AUTHORITY,
        reason="Primera tanda agotada; sustituir por fuentes públicas consultadas y verificables.",
    )


def preflight_with_policy_batch(store, state):
    try:
        return preflight_brief(store, state)
    except AutomationFailure as error:
        current = store.load(state.root)
        opened = policy_batch_if_exhausted(store, current)
        if error.block.code != "SOURCE_PREFLIGHT_EXHAUSTED" or opened is current:
            raise
        return opened

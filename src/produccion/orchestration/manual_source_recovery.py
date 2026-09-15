"""Reanudar un candidato de Investigación resuelto mediante aportes manuales."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.document_evidence import DocumentSource
from produccion.domain.layout import contained_path
from produccion.domain.states import WorkflowState
from produccion.orchestration.document_evidence import prepare_evidence
from produccion.orchestration.document_import import contributable_sources
from produccion.storage.document_snapshots import read_verified
from produccion.storage.project_store import digest


def missing_manual_sources(state):
    diagnosis = state.artifacts.get(state.active_diagnosis_id)
    if (
        state.stage != WorkflowState.RESEARCH
        or not diagnosis
        or diagnosis.kind != "source_preflight"
    ):
        return None
    brief, sources, failed_ids = contributable_sources(state)
    missing = []
    for source in sources:
        key = digest((brief.sha256 + "\n" + source.source_id + "\n" + source.url).encode())
        metadata = contained_path(state.root, f"01_investigacion/fuentes/{key}/snapshot.json")
        if not metadata.exists():
            missing.append(str(source.url))
            continue
        document = DocumentSource.model_validate_json(metadata.read_bytes())
        if (document.source_id, document.url) != (source.source_id, source.url):
            raise ValueError("SOURCE_IDENTITY_CHANGED")
        if source.source_id in failed_ids and document.acquisition != "manual":
            missing.append(str(source.url))
            continue
        for item in document.files:
            read_verified(state.root, item)
    return missing


def resume_manual_preflight(store, state):
    missing = missing_manual_sources(state)
    if missing is None:
        raise ValueError("SOURCE_PREFLIGHT_NOT_BLOCKED")
    if missing:
        links = ", ".join(sorted(missing))
        raise AutomationFailure(
            "SOURCE_MANUAL_INPUT_REQUIRED",
            f"Descarga estas fuentes: {links}. Guarda los PDFs originales en "
            "01_investigacion/aportes/ y regístralos con fuentes aportar.",
            agent_id="research_producer",
        )
    prepared = prepare_evidence(store, state, approved=False)
    candidate = prepared.model_copy(deep=True)
    candidate.stage = WorkflowState.AWAITING_BRIEF_APPROVAL
    candidate.active_diagnosis_id = None
    return store.save(candidate, prepared.revision)


def resume_if_available(store, state, execution, retry):
    if execution != "real" or state.stage != WorkflowState.RESEARCH:
        return state
    missing = missing_manual_sources(state)
    if missing == []:
        return resume_manual_preflight(store, state)
    blocked = state.automation.block.code if state.automation and state.automation.block else None
    if missing is not None and retry and blocked in (
        "SOURCE_PREFLIGHT_EXHAUSTED",
        "SOURCE_MANUAL_INPUT_REQUIRED",
    ):
        return resume_manual_preflight(store, state)
    return state

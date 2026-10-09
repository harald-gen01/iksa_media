"""Validar fuentes candidatas antes del único checkpoint humano del brief."""

import json

from produccion.domain.automation import AutomationFailure
from produccion.domain.models import ArtifactRecord
from produccion.domain.states import WorkflowState
from produccion.orchestration.departments import read_input
from produccion.orchestration.document_evidence import (
    SourceEvidenceFailure,
    prepare_evidence,
)
from produccion.storage.consumption_documents import load_policy
from produccion.storage.project_store import digest


def all_reports_for_cycle(state):
    reports = []
    for key, artifact in state.artifacts.items():
        if artifact.kind != "source_preflight":
            continue
        document = json.loads(read_input(state, key).content)
        if document["editorial_cycle"] == state.editorial_cycle:
            reports.append(document)
    return reports


def current_batch(state):
    batches = [1]
    for key, artifact in state.artifacts.items():
        if artifact.kind != "source_preflight_authorization":
            continue
        document = json.loads(read_input(state, key).content)
        if document["editorial_cycle"] == state.editorial_cycle:
            batches.append(document["batch"])
    return max(batches)


def reports_for_cycle(state):
    batch = current_batch(state)
    return [
        report
        for report in all_reports_for_cycle(state)
        if report.get("batch", 1) == batch
    ]


def rejected_urls(state):
    return {
        failure["url"]
        for report in all_reports_for_cycle(state)
        for failure in report["failures"]
    }


def attempt_limit(state):
    policy = load_policy(state)
    if policy is None:
        raise AutomationFailure("POLICY_REQUIRED", "Falta la política de consumo comercial.")
    return policy.limits.max_attempts_per_work


def ensure_attempt_available(state):
    used, limit = len(reports_for_cycle(state)), attempt_limit(state)
    if used >= limit:
        raise AutomationFailure(
            "SOURCE_PREFLIGHT_EXHAUSTED",
            f"Investigación agotó {limit} intentos de fuentes en este ciclo.",
            agent_id="research_producer",
        )


def reject_candidate(store, state, failure):
    attempt = len(reports_for_cycle(state)) + 1
    limit = attempt_limit(state)
    brief = state.artifacts[state.active_brief_id]
    rejected = rejected_urls(state) | {item["url"] for item in failure.failures}
    failed_urls = sorted({item["url"] for item in failure.failures})
    document = {
        "project_id": str(state.project_id),
        "editorial_cycle": state.editorial_cycle,
        "batch": current_batch(state),
        "attempt": attempt,
        "limit": limit,
        "brief_id": state.active_brief_id,
        "brief_sha256": brief.sha256,
        "failures": failure.failures,
        "rejected_urls": sorted(rejected),
        "manual_download": {
            "directory": "01_investigacion/aportes/",
            "urls": failed_urls,
            "instruction": "Descarga el PDF o HTML original y apórtalo en la carpeta indicada.",
        },
        "required_action": (
            "Sustituir o eliminar cada fuente rechazada. No ampliar límites ni insistir con "
            "la misma URL cuando la causa sea determinista."
        ),
    }
    content = (
        json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    )
    key = (
        f"preflight_fuentes_c{state.editorial_cycle:03d}_"
        f"b{current_batch(state):03d}_a{attempt:03d}"
    )
    path = f"01_investigacion/{key}.json"
    candidate = state.model_copy(deep=True)
    candidate.artifacts[key] = ArtifactRecord(
        path=path,
        kind="source_preflight",
        version=attempt,
        status="produced",
        sha256=digest(content.encode()),
        producer="coordinador_investigacion",
    )
    candidate.active_diagnosis_id = key
    candidate.stage = WorkflowState.RESEARCH
    saved = store.save(candidate, state.revision, generated_files={path: content})
    if attempt >= limit:
        links = ", ".join(failed_urls)
        raise AutomationFailure(
            "SOURCE_PREFLIGHT_EXHAUSTED",
            f"Investigación agotó {limit} intentos; revisa {path}. "
            f"URLs pendientes para descarga manual: {links}. "
            "Guarda los PDF o HTML originales en 01_investigacion/aportes/.",
            agent_id="research_producer",
        )
    return saved


def preflight_brief(store, state):
    ensure_attempt_available(state)
    rejected = rejected_urls(state)
    brief = json.loads(read_input(state, state.active_brief_id).content)["output"]
    repeated = [
        {
            "source_id": source["source_id"],
            "url": source["url"],
            "reason": "SOURCE_URL_PREVIOUSLY_REJECTED",
        }
        for source in brief["fuentes"]
        if source["url"] in rejected
    ]
    if repeated:
        return reject_candidate(store, state, SourceEvidenceFailure(repeated))
    try:
        return prepare_evidence(store, state, approved=False)
    except SourceEvidenceFailure as error:
        return reject_candidate(store, state, error)

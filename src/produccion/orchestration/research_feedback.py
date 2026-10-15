"""Devolver a Research Producer un brief con fuentes ajenas a su búsqueda registrada."""

import json
from urllib.parse import unquote

from produccion.agents.contracts import ResearchOutput
from produccion.domain.models import ArtifactRecord
from produccion.storage.project_store import digest

KIND = "research_source_rejection"
CODE = "research_source_not_observed"


def canonical(url):
    """Misma dirección aunque cambie la codificación porcentual o la barra final."""
    return unquote(str(url)).rstrip("/")


def _document(request, name):
    try:
        return json.loads(request.input[name]["content"])
    except (KeyError, TypeError, ValueError):
        return None


def observed_urls(project):
    """Todo lo que la búsqueda devolvió en intentos anteriores de este proyecto.

    Una URL consultada antes sigue siendo una consulta real: el motor no la olvida entre
    intentos, venga de un brief registrado o de un candidato que fue devuelto.
    """
    from produccion.storage.authorization import artifact_document

    urls = set()
    for key, record in project.artifacts.items():
        if record.kind == "brief":
            urls |= {canonical(u) for u in artifact_document(project, key).get("web_sources") or []}
        elif record.kind == KIND:
            urls |= {canonical(u) for u in artifact_document(project, key)["observed_urls"]}
    return urls


def allowed_source_urls(project, request, result):
    """URLs reales admitidas: consultadas ahora, heredadas del brief previo o ya observadas."""
    allowed = {canonical(url) for url in result.web_sources} | observed_urls(project)
    previous = _document(request, "previous_brief")
    if previous:
        old = ResearchOutput.model_validate(previous["output"])
        allowed |= {canonical(source.url) for source in old.fuentes}
    reference = request.input.get("diagnosis")
    record = project.artifacts.get(reference["artifact_id"]) if reference else None
    if record is not None and record.kind == KIND:
        allowed |= {canonical(url) for url in _document(request, "diagnosis")["observed_urls"]}
    return allowed


def return_unobserved(store, state, request, result, error):
    """Registra el rechazo como diagnóstico y deja el proyecto en Investigación; no bloquea."""
    if request.agent_id != "research_producer" or getattr(error, "diagnostic_code", "") != CODE:
        return None
    from produccion.orchestration.research_preflight import all_reports_for_cycle
    from produccion.orchestration.research_report import REPEATED, download_failures, feedback

    allowed = allowed_source_urls(state, request, result)
    # Liga con el preflight: lo que ya no se pudo adquirir en el ciclo viaja en este informe.
    reasons = download_failures(all_reports_for_cycle(state))
    blocked = {canonical(url) for url in reasons}
    failures = [
        {"source_id": s.source_id, "url": str(s.url), "reason": "SOURCE_URL_NOT_OBSERVED"}
        for s in ResearchOutput.model_validate(result.output).fuentes
        if canonical(s.url) not in allowed
    ] + [
        {"source_id": s.source_id, "url": str(s.url), "reason": REPEATED}
        for s in ResearchOutput.model_validate(result.output).fuentes
        if canonical(s.url) in blocked
    ]
    number = 1 + sum(1 for artifact in state.artifacts.values() if artifact.kind == KIND)
    key = f"rechazo_fuentes_c{state.editorial_cycle:03d}_{number:03d}"
    document = {
        "project_id": str(state.project_id),
        "editorial_cycle": state.editorial_cycle,
        "attempt": number,
        "failures": failures,
        "observed_urls": sorted(allowed),
        # El candidato devuelto: el siguiente intento lo corrige en vez de empezar de nuevo.
        "candidate": result.output,
        **feedback(state, reasons, allowed, result.output),
    }
    content = (
        json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    )
    path = f"01_investigacion/{key}.json"
    candidate = state.model_copy(deep=True)
    candidate.artifacts[key] = ArtifactRecord(
        path=path,
        kind=KIND,
        version=number,
        status="produced",
        sha256=digest(content.encode()),
        producer="coordinador_investigacion",
    )
    candidate.active_diagnosis_id = key
    return store.save(candidate, state.revision, generated_files={path: content})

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


def allowed_source_urls(project, request, result):
    """URLs reales admitidas: consultadas ahora, heredadas del brief previo o ya observadas."""
    allowed = {canonical(url) for url in result.web_sources}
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
    allowed = allowed_source_urls(state, request, result)
    failures = [
        {"source_id": s.source_id, "url": str(s.url), "reason": "SOURCE_URL_NOT_OBSERVED"}
        for s in ResearchOutput.model_validate(result.output).fuentes
        if canonical(s.url) not in allowed
    ]
    number = 1 + sum(1 for artifact in state.artifacts.values() if artifact.kind == KIND)
    key = f"rechazo_fuentes_c{state.editorial_cycle:03d}_{number:03d}"
    document = {
        "project_id": str(state.project_id),
        "editorial_cycle": state.editorial_cycle,
        "attempt": number,
        "failures": failures,
        "observed_urls": sorted(allowed),
        "required_action": (
            "Cada URL de Fuentes debe ser exactamente una de observed_urls o una URL que "
            "consultes en esta ejecución. No reconstruyas direcciones de memoria: sustituye "
            "cada fuente rechazada por la URL consultada del mismo documento o elimina la "
            "afirmación que dependía de ella."
        ),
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

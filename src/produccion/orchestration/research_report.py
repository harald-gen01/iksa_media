"""Diagnóstico acumulado de fuentes: en cada intento el investigador recibe todo junto."""

from urllib.parse import urlsplit

from produccion.agents.contracts import ResearchOutput
from produccion.orchestration.research_feedback import canonical, observed_urls
from produccion.storage.authorization import artifact_document

NOT_OBSERVED, REPEATED = "SOURCE_URL_NOT_OBSERVED", "SOURCE_URL_PREVIOUSLY_REJECTED"
# Motivos que hablan del sitio y no del documento: conviene cambiar de sitio.
SITE = frozenset(
    {
        "SOURCE_HTTP_STATUS_401",
        "SOURCE_HTTP_STATUS_403",
        "SOURCE_HTTP_STATUS_429",
        "SOURCE_TIMEOUT",
        "SOURCE_CONNECTION_FAILED",
        "SOURCE_ACCESS_CONTROL",
        "SOURCE_BROWSER_TIMEOUT",
        "HTML_ACCESS_CHALLENGE",
    }
)
ACTION = (
    "Corrige el candidato más reciente —`candidate` si este informe lo trae; si no, el "
    "brief vigente— y conserva las fuentes que no fallaron. Sustituye o elimina "
    "cada fuente de failures. SOURCE_URL_NOT_OBSERVED: citaste una URL que tu búsqueda no "
    "devolvió; usa una de usable_urls o una que consultes ahora, nunca una reconstruida. "
    "Las URLs de rejected no se pueden adquirir: no las repitas. Evita por completo los "
    "sitios de failed_hosts y busca el mismo documento en el regulador o en otro sitio "
    "oficial. No amplíes límites ni insistas con la misma URL. Cada hecho de "
    "facts_at_risk perdió todas sus fuentes: búscale otra fuente accesible e independiente "
    "o declara como límite sin_evidencia qué parte de la pregunta quedó sin sostén."
)


def download_failures(reports):
    """{url: motivo} de lo que no se pudo adquirir; excluye lo que solo no fue consultado."""
    reasons = {}
    for report in reports:
        for failure in report["failures"]:
            if failure["reason"] not in (NOT_OBSERVED, REPEATED):
                reasons[failure["url"]] = failure["reason"]
    return reasons


def known_failures(document, rejected):
    """Fuentes del brief que repiten una URL ya rechazada; fallan sin descargar nada."""
    blocked = {canonical(url) for url in rejected}
    return [
        {"source_id": source["source_id"], "url": source["url"], "reason": REPEATED}
        for source in document["output"]["fuentes"]
        if canonical(source["url"]) in blocked
    ]


def facts_at_risk(brief, reasons):
    """Hechos del brief cuyas fuentes fallaron todas; con alguna fuente viva no corren riesgo."""
    blocked = {canonical(url) for url in reasons}
    output = ResearchOutput.model_validate(brief)
    failed = {s.source_id for s in output.fuentes if canonical(str(s.url)) in blocked}
    return [
        {"statement": fact.statement, "source_ids": list(fact.source_ids)}
        for fact in output.sourced_facts()
        if set(fact.source_ids) <= failed
    ]


def feedback(state, reasons, observed=None, brief=None):
    """Qué no se pudo adquirir, qué sitios evitar, qué URLs consultadas sí puede usar y qué
    hechos se quedaron sin fuente. `brief` es el candidato; por omisión, el brief vigente."""
    observed = observed_urls(state) if observed is None else observed
    if brief is None and getattr(state, "active_brief_id", None):
        brief = artifact_document(state, state.active_brief_id)["output"]
    blocked = {canonical(url) for url in reasons}
    hosts = {urlsplit(url).hostname for url, reason in reasons.items() if reason in SITE}
    return {
        "rejected": [{"url": url, "reason": reason} for url, reason in sorted(reasons.items())],
        "failed_hosts": sorted(host for host in hosts if host),
        "usable_urls": sorted(observed - blocked),
        "facts_at_risk": facts_at_risk(brief, reasons) if brief else [],
        "required_action": ACTION,
    }

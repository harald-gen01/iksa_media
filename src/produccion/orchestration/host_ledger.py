"""Reservas, recibos y tomas de las piezas del conductor en el libro del proyecto."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.orchestration.consumption_budget import settle, stop_on_limit
from produccion.orchestration.known_failures import diagnostic_of, known_failure
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.production_files import add_text


def take_keys(state, agent, segment_id, host_id, content):
    """Cada toma de una pieza es un trabajo distinto del mismo recurso."""
    resource = fingerprint({"agent": agent, "segment": segment_id, "host_segments": host_id})
    takes = sum(
        a.resource_key == resource and a.status in ("received", "consumed")
        for a in load_ledger(state).attempts
    )
    return fingerprint({**content, "agent": agent, "take": takes}), resource


def latest(projects, state, kind, contract, **match):
    """El último recibo de `kind` con esos campos cuyo archivo sigue intacto, o None."""
    for key in reversed([k for k, ref in state.artifacts.items() if ref.kind == kind]):
        document = artifact_document(state, key)
        if any(document.get(field) != value for field, value in match.items()):
            continue
        path = contained_path(state.root, document["path"])
        if path.is_file() and projects.file_digest(path) == document["sha256"]:
            return contract.model_validate(document)
    return None


def record(projects, state, attempt, key, kind, agent, document):
    """Registra el recibo y cierra la reserva como recibida, en una sola transacción."""
    candidate, files = state.model_copy(deep=True), {}
    add_text(candidate, files, key, f"10_manifiestos/{key}.json", kind, agent, document + "\n")
    return settle(projects, candidate, attempt.attempt_id, "received", receipt_id=key, files=files)


def charge(projects, state, attempt, agent, reason):
    """El proveedor respondió y no sirve: se cobra y la siguiente toma cabe en el límite."""
    return settle(projects, state, attempt.attempt_id, "consumed", actor=agent, reason=reason)


def failed(projects, state, attempt, error):
    """Cobra una falla conocida y devuelve el estado; sin resultado cierto, detiene."""
    stop_on_limit(projects, state, attempt, error)
    reason = known_failure(error)
    if reason:
        return charge(projects, state, attempt, attempt.agent_id, reason)
    settle(projects, state, attempt.attempt_id, "uncertain")
    raise AutomationFailure(
        "UNKNOWN_EXTERNAL_RESULT",
        "La llamada terminó sin resultado cierto; revisa la reserva.",
        agent_id=attempt.agent_id,
        work_key=attempt.work_key,
        attempt_id=str(attempt.attempt_id),
        diagnostic=diagnostic_of(error),
    ) from None

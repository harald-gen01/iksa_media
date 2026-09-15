"""Resolver un resultado incierto con autor y evidencia, sin aprobar contenido."""

from produccion.domain.layout import contained_path
from produccion.orchestration.consumption_budget import settle
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore


def resolve_consumption(root, attempt_id, outcome, actor, reason, store=None):
    if outcome not in ("not_sent", "consumed") or not actor.strip() or not reason.strip():
        raise ValueError("Indica resultado, autor y evidencia de la resolución.")
    store = store or ProjectStore()
    state = store.load(root)
    with file_lock(contained_path(state.root, ".execution.lock")):
        state, issues = store.verify(root)
        if issues:
            raise ValueError("Verifica los archivos antes de resolver el consumo.")
        ledger = load_ledger(state)
        attempt = next((a for a in ledger.attempts if str(a.attempt_id) == str(attempt_id)), None)
        if not attempt or attempt.status not in ("reserved", "uncertain"):
            raise ValueError("Solo se resuelven reservas con resultado incierto.")
        return settle(store, state, attempt.attempt_id, outcome, actor=actor, reason=reason)

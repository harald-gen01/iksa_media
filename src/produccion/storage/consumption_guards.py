"""Evitar borrar reservas, rebobinar presupuestos o sustituir recibos."""

from produccion.storage.consumption_documents import load_ledger, load_policy


def validate_consumption_change(old, candidate, files):
    policy, previous = load_policy(candidate, files), load_policy(old)
    if previous and not policy:
        raise ValueError("No se puede eliminar la política de consumo.")
    if old.consumption_policy_id != candidate.consumption_policy_id:
        if not policy or policy.version != (previous.version + 1 if previous else 1):
            raise ValueError("Versión de política incompatible.")
        expected_hash = old.artifacts[old.consumption_policy_id].sha256 if previous else None
        if (policy.previous_id, policy.previous_sha256) != (
            old.consumption_policy_id,
            expected_hash,
        ):
            raise ValueError("La política debe conservar su historial.")
    ledger, prior = load_ledger(candidate, files), load_ledger(old)
    if old.consumption_ledger_id == candidate.consumption_ledger_id:
        return
    if ledger.version != prior.version + 1 or ledger.previous_id != old.consumption_ledger_id:
        raise ValueError("No se puede rebobinar el consumo.")
    if len(ledger.attempts) not in (len(prior.attempts), len(prior.attempts) + 1):
        raise ValueError("Las reservas se registran una a una y no se eliminan.")
    mutable = {"status", "receipt_id", "resolved_by", "resolution_reason"}
    transitions = {
        "reserved": {"received", "uncertain", "not_sent", "consumed"},
        "uncertain": {"received", "not_sent", "consumed"},
    }
    for before, after in zip(prior.attempts, ledger.attempts):
        if before == after:
            continue
        if before.model_dump(exclude=mutable) != after.model_dump(exclude=mutable):
            raise ValueError("No se puede cambiar la identidad o cantidad de una reserva.")
        if after.status not in transitions.get(before.status, set()):
            raise ValueError("Transición de reserva no permitida.")
        if after.status in ("not_sent", "consumed") and not (
            after.resolved_by and after.resolution_reason
        ):
            raise ValueError("Resolver consumo requiere autor y evidencia.")
    for attempt in ledger.attempts:
        ref = candidate.artifacts.get(attempt.policy_id)
        if not ref or ref.sha256 != attempt.policy_sha256:
            raise ValueError("Reserva sin política correspondiente.")
        if attempt.receipt_id and attempt.receipt_id not in candidate.artifacts:
            raise ValueError("Reserva sin recibo registrado.")

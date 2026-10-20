"""Reserva antes de cada llamada externa de la rama y recibo después; nunca cobra doble.

A diferencia de la rama YouTube no hay estado incierto: una llamada fallida se cuenta
como consumida y el siguiente intento cabe dentro del límite por trabajo.
"""

import json

from produccion.domain.consumption import ConsumptionAttempt
from produccion.domain.fingerprints import content_hash, fingerprint
from produccion.domain.output_rejection import OutputRejected


class BranchBlocked(ValueError):
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


def work_key(agent_id, model, instructions, payload):
    return fingerprint(
        {
            "agent_id": agent_id,
            "model": model,
            "instructions_sha256": content_hash(instructions),
            "input": payload,
        }
    )


def replay(store, state, work):
    for attempt in state.ledger.attempts:
        if attempt.work_key == work and attempt.status == "received":
            return json.loads(store.read(state, attempt.receipt_id))["result"]
    return None


def reserve(store, state, *, agent_id, provider, resource, amount, work):
    policy = state.policies[-1]
    limits = policy.limits
    if provider not in limits.providers:
        raise BranchBlocked("PROVIDER_NOT_ALLOWED", f"{provider} no está en los límites.")
    if sum(a.work_key == work for a in state.ledger.attempts) >= limits.max_attempts_per_work:
        raise BranchBlocked("ATTEMPT_LIMIT", f"{agent_id} agotó sus intentos.")
    if state.ledger.spent(resource) + amount > getattr(limits, resource):
        raise BranchBlocked("BUDGET_EXHAUSTED", f"No alcanza el límite de {resource}.")
    attempt = ConsumptionAttempt(
        work_key=work,
        resource_key=fingerprint({"resource": resource, "work": work}),
        agent_id=agent_id,
        provider=provider,
        resource=resource,
        reserved=amount,
        policy_id=f"politica_v{policy.version:03d}",
        policy_sha256=fingerprint(policy),
    )
    state.ledger.attempts.append(attempt)
    return attempt, store.save(state)


def metered(store, state, *, agent_id, provider, resource, amount, work, call, check):
    """`call(nota)` hace la llamada; `check(resultado)` acepta o lanza OutputRejected."""
    raw = replay(store, state, work)
    if raw is not None:
        return check(raw), state
    note = None
    while True:
        try:
            attempt, state = reserve(
                store,
                state,
                agent_id=agent_id,
                provider=provider,
                resource=resource,
                amount=amount,
                work=work,
            )
        except BranchBlocked as blocked:
            if note is None:
                raise
            raise BranchBlocked(blocked.code, f"{blocked} Último rechazo: {note}") from None
        try:
            raw = call(note)
            result = check(raw)
        except OutputRejected as error:
            note = error.note
            attempt.status = "consumed"
            state = store.save(state)
            continue
        except Exception:
            attempt.status = "consumed"
            store.save(state)
            raise
        receipt = {"work_key": work, "attempt_id": str(attempt.attempt_id), "result": raw}
        key = f"recibo_{attempt.attempt_id}"
        data = json.dumps(receipt, ensure_ascii=False, indent=2).encode() + b"\n"
        attempt.status, attempt.receipt_id = "received", key
        state = store.write(state, key, f"recibos/{key}.json", "consumption_receipt", data)
        return result, state

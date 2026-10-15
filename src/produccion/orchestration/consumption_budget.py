"""Reservar cuota antes de consumir; los límites son acumulados por proyecto."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.consumption import ConsumptionAttempt
from produccion.orchestration.known_failures import diagnostic_of, provider_limit
from produccion.storage.consumption_documents import load_ledger, load_policy, save_ledger


def require_policy(state, provider):
    policy = load_policy(state)
    if not policy:
        raise AutomationFailure(
            "POLICY_REQUIRED", "Hitos B–D: registra una política de consumo para ejecutar en real."
        )
    if provider not in policy.limits.providers:
        raise AutomationFailure(
            "PROVIDER_NOT_ALLOWED", "El proveedor no está permitido por la política."
        )
    return policy


def revision_limit(state, policy, agent_id):
    limit = policy.limits.max_resource_revisions
    if agent_id == "research_producer":
        from produccion.orchestration.research_preflight import current_batch

        authorized_candidates = current_batch(state) * policy.limits.max_attempts_per_work
        limit = max(limit, authorized_candidates - 1)
        # Un candidato devuelto por citar una URL no consultada no gasta un intento de
        # fuentes; sin esta holgura agotaba las revisiones antes de abrir la segunda tanda.
        returned = sum(a.kind == "research_source_rejection" for a in state.artifacts.values())
        limit += min(returned, policy.limits.max_attempts_per_work)
    return limit


def reserve(store, state, *, work_key, resource_key, agent_id, provider, resource, quantity):
    policy = require_policy(state, provider)
    ledger = load_ledger(state)
    unresolved = next((a for a in ledger.attempts if a.status in ("reserved", "uncertain")), None)
    if unresolved:
        raise AutomationFailure(
            "UNKNOWN_EXTERNAL_RESULT",
            "Hay una reserva incierta; revisa su resultado antes de consumir.",
            agent_id=unresolved.agent_id,
            work_key=unresolved.work_key,
            attempt_id=str(unresolved.attempt_id),
        )
    attempts = [a for a in ledger.attempts if a.work_key == work_key and a.status != "not_sent"]
    versions = {
        a.work_key
        for a in ledger.attempts
        if a.resource_key == resource_key and a.status != "not_sent"
    }
    if len(attempts) >= policy.limits.max_attempts_per_work:
        raise AutomationFailure(
            "ATTEMPT_LIMIT", "Se agotaron los intentos autorizados para este trabajo."
        )
    if work_key not in versions and len(versions) > revision_limit(state, policy, agent_id):
        raise AutomationFailure(
            "REVISION_LIMIT", "Se agotaron las revisiones autorizadas del recurso."
        )
    if ledger.spent(resource) + quantity > getattr(policy.limits, resource):
        raise AutomationFailure(
            "BUDGET_EXHAUSTED", "La política no tiene cuota suficiente para la próxima acción."
        )
    attempt = ConsumptionAttempt(
        work_key=work_key,
        resource_key=resource_key,
        agent_id=agent_id,
        provider=provider,
        resource=resource,
        reserved=quantity,
        policy_id=state.consumption_policy_id,
        policy_sha256=state.artifacts[state.consumption_policy_id].sha256,
    )
    ledger.attempts.append(attempt)
    return save_ledger(store, state, ledger), attempt


def settle(
    store, state, attempt_id, status, *, receipt_id=None, files=None, actor=None, reason=None
):
    ledger = load_ledger(state)
    attempt = next(a for a in ledger.attempts if a.attempt_id == attempt_id)
    attempt.status, attempt.receipt_id = status, receipt_id
    attempt.resolved_by, attempt.resolution_reason = actor, reason
    return save_ledger(store, state, ledger, files)


def charge_and_retry(store, state, work_key, attempt, reason):
    """Cobra el intento y devuelve el estado para repetir; None si no procede repetir."""
    attempts = sum(1 for a in load_ledger(state).attempts if a.work_key == work_key)
    if not reason or attempts >= load_policy(state).limits.max_attempts_per_work:
        return None
    return settle(
        store, state, attempt.attempt_id, "consumed", actor="corredor_automatico", reason=reason
    )


def stop_on_limit(store, state, attempt, error):
    """Ante un 429 cobra el intento y detiene el flujo hasta que el usuario revise la cuenta."""
    reason = provider_limit(error)
    if not reason:
        return
    settle(store, state, attempt.attempt_id, "consumed", actor="corredor_automatico", reason=reason)
    raise AutomationFailure(
        "PROVIDER_LIMIT",
        "El proveedor rechazó la llamada por límite de uso o saldo; revisa la cuenta y reanuda.",
        agent_id=attempt.agent_id,
        work_key=attempt.work_key,
        attempt_id=str(attempt.attempt_id),
        diagnostic=diagnostic_of(error),
    )

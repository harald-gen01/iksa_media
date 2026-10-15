"""Ejecutar texto con reserva y recibo recuperable ligados a entradas exactas."""

import json

from produccion.agents.contracts import AgentResult
from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import fingerprint
from produccion.orchestration.consumption_budget import (
    charge_and_retry,
    reserve,
    settle,
    stop_on_limit,
)
from produccion.orchestration.known_failures import (
    diagnostic_of,
    known_failure,
    limited,
    rejection_note,
    retryable_output,
)
from produccion.orchestration.plan_correction import scoped_plan
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.consumption_receipts import replay, stage_receipt, work_key


def source_inaccessible(result):
    return result.agent_id == "claim_auditor" and any(
        c.get("verdict") == "FUENTE_INACCESIBLE" for c in result.output.get("claims", [])
    )


def consumption_resource_key(state, request):
    correction = request.input.get("production_review")
    correction_scope = None
    if request.agent_id == "visual_producer" and correction:
        cause = json.loads(correction["content"])["input"]["resource_key"]
        if cause != request.agent_id:
            correction_scope = cause
    return fingerprint(
        {
            "project": str(state.project_id),
            "cycle": state.editorial_cycle,
            "role": request.agent_id,
            "instruction_sha256": request.instruction_sha256,
            **({"correction_scope": correction_scope} if correction_scope else {}),
            **(
                {"resource": request.input["resource_key"]}
                if request.agent_id == "production_reviewer"
                else {}
            ),
        }
    )


def execute_metered(engine, state, request, executor, *, retry=False):
    key = work_key(request)
    ledger = load_ledger(state)
    previous = next((a for a in reversed(ledger.attempts) if a.work_key == key), None)
    result = None
    if previous and previous.status == "received":
        result = replay(state, request, previous)
        if source_inaccessible(result):
            result = None
        elif retry:
            try:
                engine.validate_output(state, request, result)
            except ValueError:
                result = None
    elif previous and previous.status == "consumed" and not retry and not limited(previous):
        raise AutomationFailure(
            "RESULT_UNAVAILABLE", "Consumo resuelto sin salida; indica un reintento seguro."
        )
    note = None
    while result is None:
        resource_key = consumption_resource_key(state, request)
        state, previous = reserve(
            engine.store,
            state,
            work_key=key,
            resource_key=resource_key,
            agent_id=request.agent_id,
            provider=request.executor,
            resource=f"{request.executor}_calls",
            quantity=3
            if request.executor == "openai" and request.agent_id == "research_producer"
            else 1,
        )
        request = engine.prepare(state, request.agent_id, request.input, executor, note)
        try:
            result = AgentResult.model_validate(executor.run(request).model_dump())
        except Exception as error:
            stop_on_limit(engine.store, state, previous, error)
            retried = charge_and_retry(engine.store, state, key, previous, known_failure(error))
            if retried is not None:
                state, note = retried, rejection_note(error) or note
                continue
            settle(engine.store, state, previous.attempt_id, "uncertain")
            raise AutomationFailure(
                "UNKNOWN_EXTERNAL_RESULT",
                "La llamada terminó sin resultado cierto; revisa la reserva.",
                agent_id=request.agent_id,
                work_key=key,
                attempt_id=str(previous.attempt_id),
                diagnostic=diagnostic_of(error),
            ) from None
        try:
            engine.validate_output(state, request, result)
        except ValueError as error:
            # Salida incompleta: se repite sin registrarla; otro rechazo sigue su curso normal.
            retried = charge_and_retry(engine.store, state, key, previous, retryable_output(error))
            if retried is not None:
                state, result, note = retried, None, rejection_note(error) or note
                continue
        receipt_id, files = stage_receipt(state, request, result, previous)
        state = settle(
            engine.store, state, previous.attempt_id, "received", receipt_id=receipt_id, files=files
        )
        previous = load_ledger(state).attempts[-1]
        result = replay(state, request, previous)
    if source_inaccessible(result):
        raise AutomationFailure(
            "SOURCE_INACCESSIBLE",
            "Una fuente del brief no es accesible; se conserva la auditoría pendiente.",
            agent_id=request.agent_id,
            work_key=key,
            attempt_id=str(previous.attempt_id),
        )
    # Solo el sobre local cambia de revisión; el recibo conserva la solicitud enviada.
    current = engine.prepare(state, request.agent_id, request.input, executor)
    if (result.agent_id, result.executor, result.model) != (
        current.agent_id,
        current.executor,
        current.model,
    ):
        raise AutomationFailure(
            "OUTPUT_REJECTED", "La respuesta no corresponde al especialista solicitado."
        )
    output = scoped_plan(current, result.output)
    result = result.model_copy(update={"request_id": current.request_id, "output": output})
    try:
        return engine.apply_result(state, current, result)
    except ValueError as error:
        from produccion.orchestration.research_feedback import return_unobserved

        returned = return_unobserved(engine.store, state, current, result, error)
        if returned is not None:
            return returned
        raise AutomationFailure(
            "OUTPUT_REJECTED",
            "La respuesta recibida no cumple el contrato; requiere revisión o reintento seguro.",
            agent_id=request.agent_id,
            work_key=key,
            attempt_id=str(previous.attempt_id),
        ) from None

"""Recibos de modelo inmutables, conservando la solicitud original enviada."""

import json

from produccion.agents.contracts import AgentRequest, AgentResult
from produccion.domain.automation import AutomationFailure
from produccion.domain.fingerprints import content_hash, fingerprint
from produccion.domain.models import ArtifactRecord
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger


def work_key(request):
    return fingerprint(
        request.model_dump(mode="json", exclude={"request_id", "revision", "retry_note"})
    )


def stage_receipt(state, request, result, attempt):
    key = f"recibo_consumo_{attempt.attempt_id}"
    content = (
        json.dumps(
            {
                "work_key": work_key(request),
                "attempt_id": str(attempt.attempt_id),
                "request": request.model_dump(mode="json"),
                "result": result.model_dump(mode="json"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    path = f"10_manifiestos/{key}.json"
    state.artifacts[key] = ArtifactRecord(
        path=path,
        kind="consumption_receipt",
        status="approved",
        producer="orchestrator_general",
        sha256=content_hash(content),
    )
    return key, {path: content}


def replay(state, request, attempt):
    doc = artifact_document(state, attempt.receipt_id)
    original = AgentRequest.model_validate(doc["request"])
    result = AgentResult.model_validate(doc["result"])
    if (
        work_key(original) != work_key(request)
        or doc["work_key"] != work_key(request)
        or doc["attempt_id"] != str(attempt.attempt_id)
        or result.request_id != original.request_id
        or (result.agent_id, result.executor, result.model)
        != (
            original.agent_id,
            original.executor,
            original.model,
        )
    ):
        raise AutomationFailure(
            "RECEIPT_MISMATCH", "El recibo no corresponde a las entradas vigentes."
        )
    return result


def authorize_result(state, request, result):
    key = work_key(request)
    attempt = next((a for a in reversed(load_ledger(state).attempts) if a.work_key == key), None)
    if not attempt or attempt.status != "received" or not attempt.receipt_id:
        raise AutomationFailure(
            "RECEIPT_REQUIRED", "La salida comercial requiere un recibo de consumo."
        )
    saved = replay(state, request, attempt)
    if saved.model_dump(exclude={"request_id"}) != result.model_dump(exclude={"request_id"}):
        raise AutomationFailure("RECEIPT_MISMATCH", "La salida difiere del resultado recibido.")
    return {
        "consumption_attempt_id": str(attempt.attempt_id),
        "consumption_receipt_id": attempt.receipt_id,
    }

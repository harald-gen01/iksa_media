"""Exigir revisiones aprobatorias y trazables; un JSON aislado no concede autoridad."""

from produccion.agents.contracts import AgentRequest, AgentResult
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.fingerprints import fingerprint
from produccion.orchestration.production_targets import review_targets
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_receipts import authorize_result
from produccion.storage.production_reviews import current_review


def check_commercial_reviews(state):
    checked = []
    registry = AgentRegistry(system_root())
    targets = review_targets(state)
    mode = artifact_document(state, state.active_promotion_id).get("execution", "simulated")
    for target in targets.values():
        review = current_review(state, target)
        if not review or review.verdict != "APROBADO":
            raise ValueError(f"Falta revisión independiente vigente: {target.target_id}.")
        key = state.production_reviews[target.target_id]
        ref, doc = state.artifacts[key], artifact_document(state, key)
        if doc["executor"] != ("simulated" if mode == "simulated" else "gemini"):
            raise ValueError("La revisión mezcla simulación con ejecución real.")
        if doc["instruction_sha256"] != registry.instruction_hash("production_reviewer"):
            raise ValueError("La revisión usa instrucciones obsoletas.")
        task = state.tasks.get(doc["request_id"])
        if (
            not task
            or ref.status != "approved"
            or ref.producer != "production_reviewer"
            or (
                task.agent_id,
                task.executor,
                task.model,
                task.instruction_sha256,
                task.input_sha256,
                task.status,
            )
            != (
                "production_reviewer",
                doc["executor"],
                doc["model"],
                registry.instruction_hash("production_reviewer"),
                fingerprint(target),
                "completed",
            )
        ):
            raise ValueError("Revisión sin tarea independiente e instrucciones vigentes.")
        if key not in task.output_artifacts or target.target_id not in task.input_artifacts:
            raise ValueError("La tarea revisó otro recurso.")
        if doc["executor"] != "simulated":
            receipt = artifact_document(state, doc["consumption_receipt_id"])
            request = AgentRequest.model_validate(receipt["request"])
            result = AgentResult.model_validate(receipt["result"])
            if request.agent_id != "production_reviewer" or request.executor != "gemini":
                raise ValueError("El recibo no procede del revisor independiente.")
            if (
                request.project_id != state.project_id
                or request.input != target.model_dump(mode="json")
                or result.output != doc["output"]
            ):
                raise ValueError("La revisión no corresponde al recibo independiente.")
            evidence = authorize_result(state, request, result)
            if any(doc.get(field) != value for field, value in evidence.items()):
                raise ValueError("La revisión no corresponde a su reserva recibida.")
        checked.append(key)
        if target.kind == "text" and target.target_id.startswith("prompt_"):
            checked.append(target.target_id)
    return checked

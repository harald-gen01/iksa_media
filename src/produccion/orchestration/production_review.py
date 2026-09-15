"""Coordinar al revisor independiente usando reservas y recibos del motor."""

import json

from produccion.agents.executor import validate_request
from produccion.agents.production_media import media_parts
from produccion.domain.fingerprints import fingerprint
from produccion.domain.models import TaskRecord
from produccion.domain.production_review import ProductionReview
from produccion.orchestration.engine import Action, WorkflowEngine
from produccion.orchestration.production_targets import review_targets
from produccion.storage.consumption_receipts import authorize_result
from produccion.storage.execution_profiles import check_execution
from produccion.storage.production_files import add_text
from produccion.storage.production_reviews import current_review, require_review_budget


class ProductionReviewEngine(WorkflowEngine):
    def __init__(self, engine, target_id):
        super().__init__(engine.registry, engine.store)
        self.target_id = target_id

    def next_actions(self, state):
        if state.workflow_mode != "comercial_automatico" or state.stage.value != "PRODUCTION":
            return []
        return [Action(agent_id="production_reviewer", stage=state.stage, revision=state.revision)]

    def build_payload(self, state, role):
        if role != "production_reviewer":
            raise ValueError("Este coordinador solo ejecuta revisiones de producción.")
        target = review_targets(state).get(self.target_id)
        if target is None:
            raise ValueError("El recurso no pertenece a las entregas vigentes.")
        return target.model_dump(mode="json")

    def review(self, root, executor):
        state = self.store.load(root)
        target = review_targets(state)[self.target_id]
        media_parts(target, root)
        if current_review(state, target):
            return state
        require_review_budget(state, target.resource_key)
        return self.run(root, "production_reviewer", None, executor)

    def apply_result(self, state, request, result):
        validate_request(self.registry, request)
        if (request.project_id, request.revision, request.stage) != (
            state.project_id,
            state.revision,
            state.stage,
        ) or request.input != self.build_payload(state, request.agent_id):
            raise ValueError("La revisión pertenece a otro estado o recurso.")
        check_execution(
            state, request.executor, request.model, request.agent_id, request.instruction_sha256
        )
        if (result.request_id, result.agent_id, result.executor, result.model) != (
            request.request_id,
            request.agent_id,
            request.executor,
            request.model,
        ):
            raise ValueError("La respuesta no corresponde al revisor solicitado.")
        evidence = {}
        if result.executor != "simulated":
            if result.executor != "gemini":
                raise ValueError("La revisión comercial de producción exige Gemini.")
            evidence = authorize_result(state, request, result)
        output = ProductionReview.model_validate(result.output)
        key = "revision_produccion_" + request.request_id
        candidate, files = state.model_copy(deep=True), {}
        content = {
            "script_id": state.active_script_id,
            "input": request.input,
            "output": output.model_dump(mode="json"),
            "request_id": request.request_id,
            "executor": result.executor,
            "model": result.model,
            "instruction_sha256": request.instruction_sha256,
            "execution_profile_id": state.execution_profile_id,
            **evidence,
        }
        add_text(
            candidate,
            files,
            key,
            f"10_manifiestos/{key}.json",
            "production_review",
            "production_reviewer",
            json.dumps(content, ensure_ascii=False, indent=2) + "\n",
        )
        candidate.artifacts[key].status = "approved"
        candidate.production_reviews = {**candidate.production_reviews, self.target_id: key}
        candidate.tasks[request.request_id] = TaskRecord(
            agent_id="production_reviewer",
            status="completed",
            executor=result.executor,
            model=result.model,
            instruction_sha256=request.instruction_sha256,
            input_sha256=fingerprint(request.input),
            input_artifacts=[self.target_id],
            output_artifacts=[key],
        )
        return self.store.save(candidate, state.revision, generated_files=files)

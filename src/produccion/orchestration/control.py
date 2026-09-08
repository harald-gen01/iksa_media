"""Production Validator local: diagnostica y registra únicamente un veredicto listo."""

from produccion.domain.delivery import PendingArtifact, ProductionValidation
from produccion.domain.models import TaskRecord
from produccion.domain.states import WorkflowState
from produccion.orchestration.active_resources import active_resource_ids
from produccion.orchestration.control_checks import contract_issues, issue, required_ids
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore


def pending_artifacts(state):
    return [
        PendingArtifact(
            artifact_id=key,
            path=artifact.path,
            kind=artifact.kind,
            responsible_agent=artifact.producer,
            reason="Aporte humano o externo aún no registrado; no bloquea la entrega.",
        )
        for key in active_resource_ids(state)
        if (artifact := state.artifacts[key])
        if artifact.status == "pending"
    ]


class ControlCoordinator:
    def __init__(self, projects=None):
        self.projects = projects or ProjectStore()

    def validate(self, root):
        state, integrity = self.projects.verify(root)
        checked, problems = required_ids(state)
        if state.stage not in (WorkflowState.PRODUCTION, WorkflowState.READY_FOR_EDIT):
            problems.append(
                issue(
                    f"Etapa incompatible: {state.stage}.",
                    "project.json",
                    "orchestrator_general",
                    "Completar y aprobar el guion para entrar a PRODUCTION.",
                    blocker=True,
                )
            )
        for checkpoint, active in (
            ("brief", state.active_brief_id),
            ("guion", state.active_script_id),
        ):
            approved = any(
                a.checkpoint == checkpoint and a.artifact_id == active
                for a in state.approvals
            )
            if not approved:
                problems.append(
                    issue(
                        f"Falta aprobación humana vigente: {checkpoint}.",
                        active or checkpoint,
                        "orchestrator_general",
                        "Registrar el checkpoint sobre la versión y hash vigentes.",
                        blocker=True,
                    )
                )
        for message in integrity:
            path = message.split(": ", 1)[-1].split(" (", 1)[0]
            artifact_id = next(
                (key for key, artifact in state.artifacts.items() if artifact.path == path),
                path,
            )
            producer = state.artifacts.get(artifact_id)
            problems.append(
                issue(
                    message,
                    artifact_id,
                    producer.producer if producer else "orchestrator_general",
                    "Restaurar el archivo exacto o registrar una nueva versión válida.",
                    blocker=True,
                )
            )
        if not problems:
            problems.extend(contract_issues(state))
        verdict = (
            "BLOCKED"
            if any(problem.severity == "blocker" for problem in problems)
            else "INCOMPLETE"
            if problems
            else "READY_FOR_EDIT"
        )
        report = ProductionValidation(
            project_revision=state.revision,
            verdict=verdict,
            checked_artifact_ids=checked,
            issues=problems,
            pending_human=pending_artifacts(state),
        )
        if problems:
            return state, report
        if state.active_validation_id:
            old = state.artifacts[state.active_validation_id]
            saved = ProductionValidation.model_validate_json((state.root / old.path).read_bytes())
            comparable = report.model_copy(update={"project_revision": saved.project_revision})
            if saved == comparable or (
                state.stage == WorkflowState.READY_FOR_EDIT and state.active_delivery_id
            ):
                return state, saved
        candidate = state.model_copy(deep=True)
        key = f"control_r{state.revision:06d}"
        files = {}
        content = report.model_dump_json(indent=2) + "\n"
        add_text(
            candidate,
            files,
            key,
            f"10_manifiestos/{key}.json",
            "production_validation",
            "production_validator",
            content,
        )
        candidate.active_validation_id = key
        candidate.tasks[key] = TaskRecord(
            agent_id="production_validator",
            status="completed",
            input_artifacts=checked,
            output_artifacts=[key],
            executor="local",
        )
        saved_state = self.projects.save(candidate, state.revision, generated_files=files)
        return saved_state, report

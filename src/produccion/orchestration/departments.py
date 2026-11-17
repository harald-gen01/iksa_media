"""Coordinadores deterministas: enrutan y validan contratos, no generan contenido."""

import json

from produccion.agents.contracts import (
    CoordinationOutput,
    InputArtifact,
    ResearchInput,
    ResearchOutput,
    ValidationOutput,
    ValidatorInput,
    WriterInput,
)
from produccion.domain.layout import contained_path
from produccion.domain.models import ProjectState
from produccion.domain.output_rejection import OutputRejected
from produccion.domain.states import WorkflowState as S
from produccion.storage.authorization import require_authorized_input
from produccion.storage.project_store import ProjectStore


# Entrada original del usuario, registrada al crear el proyecto.
USER_IDEA = "idea_usuario"


def idea_id(state: ProjectState) -> str | None:
    return state.active_idea_id or next(
        (key for key, a in state.artifacts.items() if a.kind == "idea"), None
    )


def read_input(state: ProjectState, key: str | None, *, approved: bool = False) -> InputArtifact:
    artifact = state.artifacts.get(key)
    if artifact is None or artifact.status == "pending":
        raise ValueError("Falta una entrada producida para el departamento.")
    if approved:
        require_authorized_input(state, key)
    path = contained_path(state.root, artifact.path)
    if ProjectStore.file_digest(path) != artifact.sha256:
        raise ValueError("Entrada modificada después de registrarse.")
    return InputArtifact(
        artifact_id=key,
        version=artifact.version,
        sha256=artifact.sha256,
        content=path.read_text(encoding="utf-8"),
    )


class InvestigationCoordinator:
    agent_id = "coordinador_investigacion"

    def payload(self, state: ProjectState) -> dict:
        return ResearchInput(
            idea=read_input(state, idea_id(state)),
            previous_brief=read_input(state, state.active_brief_id)
            if state.active_brief_id
            else None,
            diagnosis=read_input(state, state.active_diagnosis_id)
            if state.active_diagnosis_id
            else None,
            reference_date=reference_date(state),
            user_idea=read_input(state, USER_IDEA) if USER_IDEA in state.artifacts else None,
        ).model_dump(mode="json")

    def accept(self, state: ProjectState, output: ResearchOutput, artifact_id: str) -> None:
        state.brief_version += 1
        state.active_brief_id = artifact_id
        state.stage = S.AWAITING_BRIEF_APPROVAL


class EditorialCoordinator:
    agent_id = "coordinador_editorial"

    def payload(self, state: ProjectState, agent_id: str) -> dict:
        if state.validator_round >= 3:
            raise ValueError("No existe una cuarta ronda editorial.")
        brief = read_input(state, state.active_brief_id, approved=True)
        diagnosis = (
            read_input(state, state.active_diagnosis_id)
            if state.active_diagnosis_id and state.validator_round
            else None
        )
        if agent_id == "writer":
            return WriterInput(
                brief=brief,
                previous_script=read_input(state, state.active_script_id)
                if state.active_script_id and state.validator_round
                else None,
                diagnosis=diagnosis,
                claim_audit=read_input(state, state.active_claim_audit_id)
                if state.active_claim_audit_id
                else None,
                cycle=state.editorial_cycle,
                next_round=state.validator_round + 1,
                reference_date=reference_date(state),
            ).model_dump(mode="json")
        return ValidatorInput(
            brief=brief,
            script=read_input(state, state.active_script_id),
            previous_diagnosis=diagnosis,
            cycle=state.editorial_cycle,
            round_number=state.validator_round + 1,
        ).model_dump(mode="json")

    def accept_verdict(
        self, state: ProjectState, output: ValidationOutput, artifact_id: str
    ) -> None:
        round_number = state.validator_round + 1
        if round_number > 3:
            raise ValueError("No existe una cuarta ronda; tercera pasada no admite REESCRIBIR.")
        if (round_number == 3 and output.verdict == "REESCRIBIR") or (
            round_number < 3 and output.verdict == "APROBADO CON OBSERVACIONES"
        ):
            raise OutputRejected(
                "validator_verdict_not_allowed",
                [f"pasada_{round_number}", output.verdict.replace(" ", "_")],
                "El veredicto no corresponde a la pasada: REESCRIBIR no existe en la "
                "tercera y APROBADO CON OBSERVACIONES solo existe en la tercera.",
            )
        state.validator_round = round_number
        state.active_diagnosis_id = artifact_id
        state.last_verdict = output.verdict
        state.stage = {"REESCRIBIR": S.WRITING, "REPLANTEAR": S.RESEARCH}.get(
            output.verdict, S.AUDITING_CLAIMS
        )


def reference_date(state: ProjectState) -> str:
    """El «hoy» del proyecto: su fecha de creación, estable al reanudar otro día.

    Se toma en la hora local del equipo; en hora universal salía un día adelantada.
    """
    return state.created_at.astimezone().date().isoformat()


def coordinator_report(state: ProjectState, artifact_ids: list[str]) -> CoordinationOutput:
    return CoordinationOutput(
        department_status=(
            f"{state.stage}; ciclo {state.editorial_cycle}; ronda {state.validator_round}"
        ),
        artifact_ids=artifact_ids,
        contract_checks=["Entrada vigente", "Salida conforme al contrato"],
        pending=[state.stage.value] if state.stage.name.startswith("AWAITING") else [],
        requested_transition=state.stage.value,
    )


def research_markdown(output: ResearchOutput) -> str:
    labels = [
        "Tema",
        "Anomalía",
        "Por qué importa ahora",
        "Conflicto posible",
        "Qué está en juego",
        "Datos brutales",
        "Hechos sorprendentes",
        "Contradicciones",
        "Fuentes",
        "Límites",
        "Protagonistas",
    ]
    sections = []
    for label, value in zip(labels, output.model_dump(mode="json").values(), strict=True):
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
        sections.append(f"## {label}\n\n{text}")
    return "\n\n".join(sections) + "\n"

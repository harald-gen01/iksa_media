from enum import StrEnum


class WorkflowState(StrEnum):
    IDEA = "IDEA"
    RESEARCH = "RESEARCH"
    AWAITING_BRIEF_APPROVAL = "AWAITING_BRIEF_APPROVAL"
    WRITING = "WRITING"
    VALIDATING = "VALIDATING"
    AUDITING_CLAIMS = "AUDITING_CLAIMS"
    AWAITING_SCRIPT_APPROVAL = "AWAITING_SCRIPT_APPROVAL"
    PRODUCTION = "PRODUCTION"
    READY_FOR_EDIT = "READY_FOR_EDIT"
    EDITING_BY_USER = "EDITING_BY_USER"
    READY_TO_PUBLISH = "READY_TO_PUBLISH"
    PUBLISHED_BY_USER = "PUBLISHED_BY_USER"


def allowed_transitions(state: WorkflowState, *, commercial: bool = False) -> set[WorkflowState]:
    s = WorkflowState
    return {
        s.IDEA: {s.RESEARCH},
        s.RESEARCH: {s.AWAITING_BRIEF_APPROVAL},
        s.AWAITING_BRIEF_APPROVAL: {s.WRITING, s.RESEARCH},
        s.WRITING: {s.VALIDATING},
        s.VALIDATING: {s.WRITING, s.RESEARCH, s.AUDITING_CLAIMS},
        s.AUDITING_CLAIMS: {
            s.WRITING,
            s.RESEARCH,
            s.PRODUCTION if commercial else s.AWAITING_SCRIPT_APPROVAL,
        },
        s.AWAITING_SCRIPT_APPROVAL: {s.PRODUCTION, s.RESEARCH, s.WRITING, s.AUDITING_CLAIMS},
        s.PRODUCTION: {s.WRITING, s.READY_FOR_EDIT}
        | ({s.AUDITING_CLAIMS} if commercial else set()),
        # Una corrección del usuario al empaque reabre producción sin tocar guion ni audio.
        s.READY_FOR_EDIT: {s.EDITING_BY_USER} | ({s.PRODUCTION} if commercial else set()),
        s.EDITING_BY_USER: {s.READY_TO_PUBLISH},
        s.READY_TO_PUBLISH: {s.PUBLISHED_BY_USER},
        s.PUBLISHED_BY_USER: set(),
    }[state].copy()

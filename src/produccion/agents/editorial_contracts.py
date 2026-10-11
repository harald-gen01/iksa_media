"""Vistas de revisión y veredictos por ronda, independientes del proveedor."""

from typing import Literal

from pydantic import Field

from produccion.agents.contracts import ResearchOutput, ScriptOutput, ValidationOutput
from produccion.domain.claims import ScriptSentence
from produccion.domain.models import Record


class BriefContent(Record):
    output: ResearchOutput


class ScriptContent(Record):
    output: ScriptOutput


class DiagnosisContent(Record):
    output: ValidationOutput


class ReviewContent(Record):
    brief: BriefContent
    script: ScriptContent


class ClaimReviewInput(ReviewContent):
    # Oraciones numeradas del guion; el auditor debe clasificar cada una.
    sentences: list[ScriptSentence] = Field(default_factory=list)
    reference_date: str | None = None


class ValidatorReviewInput(ReviewContent):
    previous_diagnosis: DiagnosisContent | None
    cycle: int = Field(ge=1)
    round_number: int = Field(ge=1, le=3)


class EarlyValidation(ValidationOutput):
    verdict: Literal["APROBADO", "REESCRIBIR", "REPLANTEAR"]


class FinalValidation(ValidationOutput):
    verdict: Literal["APROBADO", "APROBADO CON OBSERVACIONES", "REPLANTEAR"]


def review_output_type(request, default):
    if request.agent_id != "validator":
        return default
    return FinalValidation if request.input["round_number"] == 3 else EarlyValidation

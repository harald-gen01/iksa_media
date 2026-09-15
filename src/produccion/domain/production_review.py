"""Contrato independiente para revisar textos, prompts e imágenes de producción."""

from typing import Literal

from pydantic import Field, JsonValue, model_validator

from produccion.agents.contracts import EditorialIssue
from produccion.domain.models import Digest, Record, Text


class ReviewMedia(Record):
    path: Text
    sha256: Digest
    mime_type: Literal["image/png", "image/jpeg", "image/webp", "application/pdf"]


class ProductionReviewInput(Record):
    target_id: Text
    target_sha256: Digest
    resource_key: Text
    kind: Literal["text", "image"]
    material: Text
    context: dict[str, JsonValue]
    media: list[ReviewMedia] = Field(max_length=3)

    @model_validator(mode="after")
    def media_required(self):
        if (self.kind == "image") != bool(self.media):
            raise ValueError("La revisión de imagen exige los bytes del recurso.")
        return self


class ProductionChecks(Record):
    alignment: bool
    legibility: bool
    factual_fidelity: bool
    context_preserved: bool
    source_visible: bool
    balanced_composition: bool
    no_synthetic_evidence: bool
    editorial_constraints: bool


class ProductionReview(Record):
    verdict: Literal["APROBADO", "CORREGIR"]
    rationale: Text
    issues: list[EditorialIssue] = Field(max_length=5)
    checks: ProductionChecks

    @model_validator(mode="after")
    def consistent_verdict(self):
        passed = all(self.checks.model_dump().values())
        if (self.verdict == "APROBADO") != passed:
            raise ValueError("El veredicto no coincide con las comprobaciones.")
        if self.verdict == "CORREGIR" and not self.issues:
            raise ValueError("Una corrección exige diagnóstico accionable.")
        return self

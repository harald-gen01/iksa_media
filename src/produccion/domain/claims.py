"""Contrato del mapa exhaustivo de afirmaciones materiales del guion."""

from typing import Literal

from pydantic import Field, HttpUrl, field_validator, model_serializer, model_validator

from produccion.agents.contracts import InputArtifact
from produccion.domain.models import Record, Text


class ScriptSentence(Record):
    sentence_id: Text
    text: Text


class ClaimAuditInput(Record):
    brief: InputArtifact
    script: InputArtifact
    # Todas las oraciones del guion; el auditor debe clasificar cada una.
    sentences: list[ScriptSentence] = Field(default_factory=list)
    # Fecha de referencia del proyecto: contra ella se juzga qué tan vigente es una fuente.
    reference_date: str | None = None
    evidence: InputArtifact | None = None

    @model_serializer(mode="wrap")
    def compatible(self, handler):
        data = handler(self)
        if self.evidence is None:
            data.pop("evidence", None)
        return data


class ScriptClaim(Record):
    claim_id: Text
    script_excerpt: Text
    assertion: Text
    category: Literal["hecho", "interpretacion", "escenario"]
    materiality: Literal["cifra", "fecha", "identidad", "causalidad", "otra"]
    source_ids: list[Text] = Field(min_length=1)
    source_urls: list[Text] = Field(min_length=1)
    verdict: Literal["RESPALDADA", "EXAGERADA", "SIN_RESPALDO", "FUENTE_INACCESIBLE"]
    rationale: Text

    @field_validator("source_urls")
    @classmethod
    def valid_urls(cls, values):
        for value in values:
            HttpUrl(value)
        return values


class ClaimAudit(Record):
    claims: list[ScriptClaim] = Field(min_length=1)
    unmapped_material_claims: list[Text]
    # Oraciones sin contenido factual; toda otra debe quedar dentro de un extracto.
    narrative_sentence_ids: list[Text]
    overall_verdict: Literal["APROBADO", "RECHAZADO"]

    @model_validator(mode="after")
    def consistent_verdict(self):
        supported = all(claim.verdict == "RESPALDADA" for claim in self.claims)
        if self.overall_verdict == "APROBADO" and (
            not supported or self.unmapped_material_claims
        ):
            raise ValueError("Una auditoría aprobada exige cobertura y respaldo completos.")
        if self.overall_verdict == "RECHAZADO" and supported and not self.unmapped_material_claims:
            raise ValueError("Un rechazo debe identificar una afirmación material fallida.")
        return self

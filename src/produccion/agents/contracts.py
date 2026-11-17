"""Contratos de transporte; la validación de cada departamento se amplía en su hito."""

from typing import Literal
from uuid import UUID

from pydantic import Field, HttpUrl, JsonValue, field_validator, model_serializer, model_validator

from produccion.domain.models import ChannelProfile, Digest, Record, Text
from produccion.domain.render_recipe import RenderRecipe
from produccion.domain.source_retrieval import SourceRetrieval
from produccion.domain.states import WorkflowState


class IdeaInput(Record):
    ideas: list[Text] = Field(min_length=1)
    audience_context: Text


class DiscardedIdea(Record):
    idea: Text
    reason: Text


class IdeaOutput(Record):
    selected_idea: Text
    central_question: Text
    provisional_anomaly: Text
    provisional_conflict: Text
    timeliness: Text
    stakes: Text
    initial_hypothesis: Text
    discarded_ideas: list[DiscardedIdea]


class InputArtifact(Record):
    artifact_id: Text
    version: int = Field(ge=1)
    sha256: Digest
    content: Text


class WorkInput(Record):
    """Referencias y contenido de entradas resueltas por el motor, nunca rutas libres."""

    request: Text
    artifacts: list[InputArtifact]


class CoordinationOutput(Record):
    department_status: Text
    artifact_ids: list[Text]
    contract_checks: list[Text]
    pending: list[Text]
    requested_transition: Text


class ResearchSource(Record):
    source_id: Text
    title: Text
    url: Text
    primary: bool
    accessed_on: Text
    # Fecha del documento: AAAA, AAAA-MM o AAAA-MM-DD; «sin_fecha» si no la declara.
    published_on: str = Field(pattern=r"^(\d{4}(-\d{2}(-\d{2})?)?|sin_fecha)$")

    @field_validator("url")
    @classmethod
    def require_http_url(cls, value: str) -> str:
        HttpUrl(value)
        return value


class EvidenceFact(Record):
    statement: Text
    meaning: Text
    source_ids: list[Text] = Field(min_length=1)
    # Fecha o periodo al que corresponde el hecho, según su fuente.
    as_of: Text
    category: Literal["hecho", "interpretacion", "escenario"]


class SurprisingFacts(Record):
    findings: list[EvidenceFact] = Field(min_length=1)
    most_surprising: Text


class EvidenceLimit(Record):
    """Lo que la evidencia no permite afirmar, o un hecho que acota la historia."""

    statement: Text
    # «sin_evidencia»: declara una ausencia. «hecho»: afirma algo y exige su fuente.
    kind: Literal["sin_evidencia", "hecho"]
    source_ids: list[Text]

    @model_validator(mode="after")
    def fact_needs_source(self):
        if self.kind == "hecho" and not self.source_ids:
            raise ValueError("Un límite que afirma un hecho requiere fuente.")
        return self


class EntityProfile(Record):
    """Estado actual de una empresa o persona protagonista, siempre con fuente."""

    entity: Text
    facts: list[EvidenceFact] = Field(min_length=1)


class ResearchOutput(Record):
    tema: Text
    anomalia: Text
    por_que_importa_ahora: Text
    conflicto_posible: Text
    que_esta_en_juego: Text
    datos_brutales: list[EvidenceFact] = Field(min_length=5, max_length=10)
    hechos_sorprendentes: SurprisingFacts
    contradicciones: list[EvidenceFact] = Field(min_length=1)
    fuentes: list[ResearchSource] = Field(min_length=1)
    limites: list[EvidenceLimit] = Field(min_length=1)
    protagonistas: list[EntityProfile] = Field(min_length=1)

    @model_validator(mode="after")
    def check_sources(self):
        ids = {s.source_id for s in self.fuentes}
        if len(ids) != len(self.fuentes) or not any(s.primary for s in self.fuentes):
            raise ValueError("Se requieren IDs únicos y al menos una fuente primaria.")
        if any(not set(f.source_ids).issubset(ids) for f in self.sourced_facts()):
            raise ValueError("Hay hechos con referencias a fuentes ausentes.")
        dated = {s.source_id for s in self.fuentes if s.published_on != "sin_fecha"}
        for profile in self.protagonistas:
            if any(not dated.intersection(fact.source_ids) for fact in profile.facts):
                raise ValueError("El estado actual de un protagonista exige una fuente fechada.")
        return self

    def sourced_facts(self):
        """Toda afirmación del brief que cita fuentes; lo demás no es materia de hechos."""
        profiles = [fact for profile in self.protagonistas for fact in profile.facts]
        limits = [limit for limit in self.limites if limit.source_ids]
        return [
            *self.datos_brutales,
            *self.hechos_sorprendentes.findings,
            *self.contradicciones,
            *profiles,
            *limits,
        ]


class ScriptOutput(Record):
    script: Text


class EditorialIssue(Record):
    problem: Text
    location: Text
    correction_goal: Text


class ValidationOutput(Record):
    verdict: Literal["APROBADO", "APROBADO CON OBSERVACIONES", "REESCRIBIR", "REPLANTEAR"]
    rationale: Text
    issues: list[EditorialIssue] = Field(max_length=5)

    @model_validator(mode="after")
    def actionable_diagnosis(self):
        if self.verdict != "APROBADO" and not self.issues:
            raise ValueError("Un veredicto con observaciones o fallas requiere diagnóstico.")
        return self


class ResearchInput(Record):
    idea: InputArtifact
    previous_brief: InputArtifact | None
    diagnosis: InputArtifact | None
    # Fecha de referencia del proyecto (AAAA-MM-DD): el «hoy» de la investigación.
    reference_date: str | None = None
    # Lo que el usuario entregó al crear el video (su documento o su frase), tal cual.
    user_idea: InputArtifact | None = None


class WriterInput(Record):
    brief: InputArtifact
    previous_script: InputArtifact | None
    diagnosis: InputArtifact | None
    claim_audit: InputArtifact | None = None
    cycle: int = Field(ge=1)
    next_round: int = Field(ge=1, le=3)
    reference_date: str | None = None


class ValidatorInput(Record):
    brief: InputArtifact
    script: InputArtifact
    previous_diagnosis: InputArtifact | None
    cycle: int = Field(ge=1)
    round_number: int = Field(ge=1, le=3)


class Cut(Record):
    cut_id: Text
    text: Text


class CutsOutput(Record):
    cuts: list[Cut] = Field(min_length=1)


class Resource(Record):
    resource_id: Text
    cut_ids: list[Text]
    path: str | None
    provenance: Text
    status: Literal["pending", "produced", "verified"]


class ResourcesOutput(Record):
    resources: list[Resource]
    pending: list[Text]


class Visual(Record):
    visual_id: Text
    cut_ids: list[Text] = Field(min_length=1)
    act: Text
    filename: Text
    function: Literal["Mostrar", "Demostrar", "Explicar"]
    description: Text
    type: Literal["Escena realista", "Evidencia real", "Visual explicativo"]
    movement: Text
    exact_fact: str | None
    required_source: str | None
    status: Literal["Pendiente", "En producción", "Producido", "Verificado"]
    render_recipe: RenderRecipe | None = None

    @model_serializer(mode="wrap")
    def legacy_recipe(self, handler):
        value = handler(self)
        if "render_recipe" not in self.model_fields_set:
            value.pop("render_recipe", None)
        return value


class VisualOutput(Record):
    visuals: list[Visual] = Field(min_length=1)


class ProductionIssue(Record):
    problem: Text
    artifact_id: Text
    responsible_agent: Text
    acceptance: Text


class ProductionValidationOutput(Record):
    verdict: Literal["READY_FOR_EDIT", "INCOMPLETE", "BLOCKED"]
    issues: list[ProductionIssue]


class DeliveryOutput(Record):
    inventory: list[Resource]
    editing_guide: Text
    pending: list[Text]


class AgentRequest(Record):
    request_id: Digest
    project_id: UUID
    revision: int = Field(ge=0)
    stage: WorkflowState
    agent_id: Text
    instruction_sha256: Digest
    contract_version: int = Field(ge=1)
    channel: ChannelProfile
    executor: Literal["simulated", "openai", "gemini"]
    model: str | None
    input: dict[str, JsonValue]
    # Motivo del rechazo anterior del mismo trabajo; no forma parte de su huella.
    retry_note: Text | None = None

    @model_serializer(mode="wrap")
    def omit_empty_note(self, handler):
        data = handler(self)
        if self.retry_note is None:
            data.pop("retry_note", None)
        return data


class AgentResult(Record):
    request_id: Digest
    agent_id: Text
    executor: Literal["simulated", "openai", "gemini"]
    model: str | None
    output: dict[str, JsonValue]
    web_sources: list[str] = Field(default_factory=list)
    source_retrievals: list[SourceRetrieval] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def preserve_legacy(self, handler):
        data = handler(self)
        if "source_retrievals" not in self.model_fields_set:
            data.pop("source_retrievals", None)
        return data

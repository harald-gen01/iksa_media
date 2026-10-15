from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

from produccion.domain.automation import AutomationState
from produccion.domain.layout import DIRECTORIES, relative_path
from produccion.domain.states import WorkflowState
from produccion.domain.workflow_mode import WorkflowMode

Text = Annotated[str, Field(min_length=1)]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
MusicMode = Literal["ninguna", "propia", "lyria"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChannelProfile(Record):
    schema_version: Literal[1] = 1
    channel_id: UUID = Field(default_factory=uuid4)
    version: int = Field(default=1, ge=1)
    name: Text
    language: Text = "es-MX"
    tone: Text = "Narrativo, claro y natural"
    editorial_rules: list[Text] = Field(
        default_factory=lambda: [
            "Sustentar las afirmaciones materiales con evidencia.",
            "Distinguir hechos, interpretaciones y escenarios.",
        ]
    )


class ArtifactRecord(Record):
    path: Text
    kind: Text
    version: int = Field(default=1, ge=1)
    status: Literal["pending", "produced", "approved"] = "pending"
    sha256: Digest | None = None
    producer: Text

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        relative_path(value)
        if value == "10_manifiestos/events.jsonl":
            raise ValueError("La bitácora del sistema no es un artefacto de producción.")
        if value.split("/")[0] not in DIRECTORIES or "/" not in value:
            raise ValueError("El artefacto debe vivir en una carpeta de producción.")
        return value

    @model_validator(mode="after")
    def needs_hash(self) -> Self:
        if self.status != "pending" and self.sha256 is None:
            raise ValueError("Un artefacto producido requiere SHA-256.")
        return self


class ApprovalRecord(Record):
    approval_id: UUID = Field(default_factory=uuid4)
    checkpoint: Literal["brief", "guion"]
    artifact_id: Text
    version: int = Field(ge=1)
    sha256: Digest
    approved_by: Text
    approved_at: datetime = Field(default_factory=utc_now)


class TaskRecord(Record):
    agent_id: Text
    status: Literal["pending", "running", "completed", "failed", "UNKNOWN_EXTERNAL_RESULT"]
    input_artifacts: list[str] = Field(default_factory=list)
    output_artifacts: list[str] = Field(default_factory=list)
    request_id: str | None = None
    input_sha256: Digest | None = None
    instruction_sha256: Digest | None = None
    executor: Literal["simulated", "openai", "gemini", "elevenlabs", "local"] | None = None
    model: str | None = None


class ProjectState(Record):
    schema_version: Literal[1] = 1
    project_id: UUID = Field(default_factory=uuid4)
    title: Text
    root: Path
    channel_id: UUID
    channel_profile: ChannelProfile
    stage: WorkflowState = WorkflowState.IDEA
    revision: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    brief_version: int = Field(default=0, ge=0)
    script_version: int = Field(default=0, ge=0)
    visual_plan_version: int = Field(default=0, ge=0)
    validator_round: int = Field(default=0, ge=0, le=3)
    last_verdict: (
        Literal["APROBADO", "APROBADO CON OBSERVACIONES", "REESCRIBIR", "REPLANTEAR"] | None
    ) = None
    artifacts: dict[str, ArtifactRecord] = Field(default_factory=dict)
    approvals: list[ApprovalRecord] = Field(default_factory=list)
    tasks: dict[str, TaskRecord] = Field(default_factory=dict)
    cut_ids: list[str] = Field(default_factory=list)
    visual_coverage: dict[str, list[str]] = Field(default_factory=dict)
    pending: list[Text] = Field(default_factory=list)
    editorial_cycle: int = Field(default=0, ge=0)
    active_idea_id: str | None = None
    active_brief_id: str | None = None
    active_script_id: str | None = None
    active_diagnosis_id: str | None = None
    active_claim_audit_id: str | None = None
    active_cuts_id: str | None = None
    active_audio_id: str | None = None
    active_visual_plan_id: str | None = None
    active_visual_assets_id: str | None = None
    active_host_segments_id: str | None = None
    active_music_id: str | None = None
    active_packaging_id: str | None = None
    active_metadata_id: str | None = None
    active_validation_id: str | None = None
    active_delivery_id: str | None = None
    workflow_mode: WorkflowMode = WorkflowMode.SUPERVISED
    active_promotion_id: str | None = None
    execution_profile_id: str | None = None
    consumption_policy_id: str | None = None
    consumption_ledger_id: str | None = None
    automation: AutomationState | None = None
    # Música elegida para este video; sin valor se usa la configuración local.
    music_mode: MusicMode | None = None
    production_reviews: dict[str, str] = Field(default_factory=dict)
    active_audio_quality_id: str | None = None
    production_e_started: bool = False

    @model_serializer(mode="wrap")
    def preserve_legacy_fields(self, handler):
        data = handler(self)
        for field in (
            "workflow_mode", "active_promotion_id", "execution_profile_id",
            "consumption_policy_id", "consumption_ledger_id", "automation",
            "production_reviews", "active_audio_quality_id", "production_e_started",
        ):
            if field not in self.model_fields_set:
                data.pop(field, None)
        return data

    @field_validator("root")
    @classmethod
    def validate_root(cls, value: Path) -> Path:
        if not value.is_absolute():
            raise ValueError("La raíz debe ser absoluta.")
        return value

    @model_validator(mode="after")
    def consistent_references(self) -> Self:
        if self.channel_id != self.channel_profile.channel_id:
            raise ValueError("El ID del canal no coincide con el perfil.")
        paths = [a.path for a in self.artifacts.values()]
        if len(paths) != len(set(paths)):
            raise ValueError("Dos artefactos no pueden compartir archivo.")
        for approval in self.approvals:
            artifact = self.artifacts.get(approval.artifact_id)
            if (
                artifact is None
                or artifact.status != "approved"
                or (artifact.version, artifact.sha256) != (approval.version, approval.sha256)
            ):
                raise ValueError("Aprobación sin artefacto y versión correspondientes.")
        return self


class ProjectEvent(Record):
    event_id: UUID = Field(default_factory=uuid4)
    project_id: UUID
    revision: int = Field(ge=0)
    stage: WorkflowState
    kind: Literal["created", "updated"]
    timestamp: datetime
    state_sha256: Digest


class Transaction(Record):
    # Los archivos son contenido literal: quitar espacios cambiaría sus hashes.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    previous_sha256: Digest | None
    state: ProjectState
    event: ProjectEvent
    files: dict[str, str] = Field(default_factory=dict)

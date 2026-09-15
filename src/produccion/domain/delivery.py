"""Contratos deterministas de Control y Entrega."""

from typing import Literal

from pydantic import Field, model_serializer

from produccion.domain.models import Digest, Record, Text
from produccion.domain.workflow_mode import WorkflowMode


class ProductionIssue(Record):
    severity: Literal["error", "blocker"]
    problem: Text
    artifact_id: Text
    responsible_agent: Text
    acceptance: Text


class PendingArtifact(Record):
    artifact_id: Text
    path: Text
    kind: Text
    responsible_agent: Text
    reason: Text


class ProductionValidation(Record):
    schema_version: Literal[1] = 1
    project_revision: int = Field(ge=0)
    verdict: Literal["READY_FOR_EDIT", "INCOMPLETE", "BLOCKED"]
    checked_artifact_ids: list[Text]
    issues: list[ProductionIssue]
    pending_human: list[PendingArtifact]


class PackageEntry(Record):
    artifact_id: Text
    source_path: Text
    package_path: Text
    kind: Text
    sha256: Digest
    bytes: int = Field(ge=1)


class DeliveryManifest(Record):
    schema_version: Literal[1] = 1
    project_id: Text
    validation_id: Text
    validation_sha256: Digest
    files: list[PackageEntry]
    pending_human: list[PendingArtifact]
    editing_guide: Text
    workflow_mode: WorkflowMode = WorkflowMode.SUPERVISED
    promotion_id: str | None = None

    @model_serializer(mode="wrap")
    def preserve_legacy_inventory(self, handler):
        data = handler(self)
        if self.workflow_mode == WorkflowMode.SUPERVISED and self.promotion_id is None:
            data.pop("workflow_mode", None)
            data.pop("promotion_id", None)
        return data

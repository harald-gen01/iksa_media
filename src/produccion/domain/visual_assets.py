"""Solicitudes pendientes y procedencia declarada de recursos, sin autoaprobación."""

from typing import Literal

from pydantic import Field, HttpUrl, model_validator

from produccion.agents.contracts import InputArtifact
from produccion.domain.models import Digest, Record, Text
from produccion.domain.visual import VisualPlan


class VisualAssetsInput(Record):
    plan_ref: InputArtifact
    plan: VisualPlan
    simulated: bool


class VisualReceipt(Record):
    visual_id: Text
    sha256: Digest
    origin_kind: Literal["real", "generated", "rendered", "human"]
    origin: Text
    source_url: HttpUrl | None = None
    prompt: Text | None = None
    model: Text | None = None
    renderer: Text | None = None
    registered_by: Text
    simulated: bool = False

    @model_validator(mode="after")
    def provenance(self):
        if self.origin_kind == "real" and self.source_url is None:
            raise ValueError("El material real requiere URL de procedencia.")
        if self.origin_kind == "generated" and (not self.prompt or not self.model):
            raise ValueError("El material generado requiere prompt y modelo utilizado.")
        if self.origin_kind == "rendered" and not self.renderer:
            raise ValueError("La composición determinística requiere identificar el renderer.")
        return self


ReviewCheck = Literal["pass", "fail", "not_applicable"]


class VisualReviewChecks(Record):
    plan_alignment: ReviewCheck
    legibility: ReviewCheck
    source_fidelity: ReviewCheck
    context_preserved: ReviewCheck
    source_visible: ReviewCheck = "not_applicable"
    balanced_composition: ReviewCheck = "not_applicable"
    no_synthetic_evidence: ReviewCheck
    no_generated_text_or_data: ReviewCheck = "not_applicable"
    no_fake_interface_or_document: ReviewCheck = "not_applicable"
    restrained_documentary_style: ReviewCheck = "not_applicable"
    deterministic_composition: ReviewCheck = "not_applicable"


class VisualReview(Record):
    visual_id: Text
    asset_sha256: Digest
    verdict: Literal["APROBADO", "RECHAZADO"]
    checks: VisualReviewChecks
    source_url: HttpUrl | None = None
    source_locator: str | None = None
    verified_fact: str | None = None
    notes: Text
    reviewed_by: Text
    reviewer_role: Literal["coordinador_visual"] = "coordinador_visual"

    @model_validator(mode="after")
    def verdict_matches_checks(self):
        checks = self.checks.model_dump().values()
        if self.verdict == "APROBADO" and "fail" in checks:
            raise ValueError("Una revisión aprobada no puede contener fallas.")
        if self.verdict == "RECHAZADO" and "fail" not in checks:
            raise ValueError("Un rechazo debe identificar al menos una falla.")
        return self


class VisualAsset(Record):
    visual_id: Text
    cut_ids: list[Text]
    target_path: Text
    acquisition: Literal[
        "source_only", "narrative_generation", "deterministic_render", "generation"
    ]
    prompt: Text | None
    render_spec: Text | None = None
    required_source: str | None
    status: Literal["pending", "produced", "verified", "rejected"] = "pending"
    receipt: VisualReceipt | None = None
    verification: VisualReview | None = None
    blocker: str | None

    @model_validator(mode="after")
    def consistent_status(self):
        if self.acquisition == "source_only" and (
            not self.required_source or self.prompt is not None or self.render_spec is not None
        ):
            raise ValueError("La evidencia real solo puede obtenerse de su fuente.")
        if self.acquisition in ("generation", "narrative_generation") and (
            not self.prompt or self.render_spec is not None
        ):
            raise ValueError("Una escena generable exige solo un prompt narrativo.")
        if self.acquisition == "deterministic_render" and (
            self.prompt is not None or not self.render_spec
        ):
            raise ValueError("Un visual explicativo exige render determinístico sin prompt.")
        if (self.status != "pending") != (self.receipt is not None):
            raise ValueError("Un recurso recibido exige recibo y hash; pendiente no los tiene.")
        reviewed = self.status in ("verified", "rejected")
        if reviewed != (self.verification is not None):
            raise ValueError("El estado revisado exige su veredicto independiente.")
        if self.receipt and self.receipt.visual_id != self.visual_id:
            raise ValueError("Recibo de otro recurso visual.")
        if self.verification and self.receipt and (
            self.verification.visual_id != self.visual_id
            or self.verification.asset_sha256 != self.receipt.sha256
            or (self.status == "verified") != (self.verification.verdict == "APROBADO")
        ):
            raise ValueError("La revisión no corresponde al recurso, hash o estado.")
        if self.receipt and self.acquisition == "source_only" and (
            self.receipt.origin_kind != "real"
            or str(self.receipt.source_url) != self.required_source
        ):
            raise ValueError("La evidencia exige la fuente real exacta; nunca generación.")
        if self.receipt and self.acquisition == "narrative_generation" and (
            self.receipt.origin_kind != "generated"
        ):
            raise ValueError("La escena narrativa debe corresponder a generación registrada.")
        if self.receipt and self.acquisition == "deterministic_render" and (
            self.receipt.origin_kind != "rendered"
        ):
            raise ValueError("El explicativo debe proceder de un renderer determinístico.")
        return self


class VisualAssets(Record):
    schema_version: Literal[2, 3] = 3
    plan_id: Text
    plan_sha256: Digest
    instruction_sha256: Digest
    simulated: bool
    resources: list[VisualAsset] = Field(min_length=1)

    @model_validator(mode="after")
    def production_routes(self):
        if self.schema_version == 3 and any(
            resource.acquisition == "generation" for resource in self.resources
        ):
            raise ValueError("El esquema visual vigente no admite generación genérica.")
        return self

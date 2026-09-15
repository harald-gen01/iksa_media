"""Revisión independiente y recuperable de recursos visuales ya recibidos."""

from produccion.domain.visual_assets import VisualReview
from produccion.orchestration.visual import VisualCoordinator
from produccion.storage.project_store import ProjectStore
from produccion.storage.visual_store import VisualStore


class VisualReviewCoordinator:
    def __init__(self, registry, store=None):
        self.store = store or ProjectStore()
        self.visual = VisualCoordinator(registry, self.store)
        self.records = VisualStore(self.store)

    def register(self, root, review: VisualReview):
        with self.visual.project(root) as state:
            data = self.visual.plan_input(state)
            manifest = self.visual.load_assets(state, data)
            resource = next(
                (item for item in manifest.resources if item.visual_id == review.visual_id),
                None,
            )
            if resource is None:
                raise ValueError("La revisión pertenece a otro plan visual.")
            if resource.verification:
                if resource.verification == review:
                    return state
                if (
                    not state.production_e_started
                    or review.reviewed_by != state.production_reviews.get(review.visual_id)
                ):
                    raise ValueError("El recurso ya tiene otra revisión registrada.")
                resource.verification, resource.status = None, "produced"
            if resource.status != "produced" or resource.receipt is None:
                raise ValueError("Solo se revisan recursos recibidos aún no verificados.")
            path = state.root / resource.target_path
            digest = self.store.file_digest(path) if path.is_file() else None
            if review.asset_sha256 != resource.receipt.sha256 or digest != review.asset_sha256:
                raise ValueError("La revisión no corresponde al archivo y hash recibidos.")
            visual = next(item for item in data.plan.visuals if item.visual_id == review.visual_id)
            self._validate_semantics(visual, resource, review)
            candidate = manifest.model_copy(deep=True)
            target = next(
                item for item in candidate.resources if item.visual_id == review.visual_id
            )
            target.verification = review
            target.status = "verified" if review.verdict == "APROBADO" else "rejected"
            target.blocker = None if target.status == "verified" else review.notes
            return self.records.assets(state, candidate)

    @staticmethod
    def _validate_semantics(visual, resource, review):
        common = (
            review.checks.plan_alignment,
            review.checks.legibility,
            review.checks.balanced_composition,
            review.checks.no_synthetic_evidence,
        )
        if review.verdict == "APROBADO" and any(check != "pass" for check in common):
            raise ValueError("Aprobación visual sin alineación, legibilidad o autenticidad.")
        if (
            review.verdict == "APROBADO"
            and visual.type == "Escena realista"
            and any(
                check != "pass"
                for check in (
                    review.checks.no_generated_text_or_data,
                    review.checks.no_fake_interface_or_document,
                    review.checks.restrained_documentary_style,
                )
            )
        ):
            raise ValueError("La narrativa aprobada debe ser sobria y no fabricar información.")
        if (
            review.verdict == "APROBADO"
            and visual.type == "Visual explicativo"
            and review.checks.deterministic_composition != "pass"
        ):
            raise ValueError("El explicativo aprobado exige composición determinística.")
        sourced = visual.type == "Evidencia real" or visual.exact_fact is not None
        if review.verdict != "APROBADO" or not sourced:
            return
        if (
            review.source_url is None
            or str(review.source_url) != visual.required_source
            or not review.source_locator
            or review.checks.source_fidelity != "pass"
            or review.checks.context_preserved != "pass"
            or review.checks.source_visible != "pass"
        ):
            raise ValueError("La evidencia aprobada exige fuente, ubicación y contexto exactos.")
        if visual.type == "Evidencia real" and resource.acquisition != "source_only":
            raise ValueError("La evidencia aprobada no puede proceder de generación.")
        if visual.exact_fact is not None and review.verified_fact != visual.exact_fact:
            raise ValueError("El dato visible no coincide exactamente con el plan aprobado.")

"""Registrar el diagnóstico Gemini en el manifiesto visual, sin decisión propia."""

from produccion.domain.visual_assets import VisualReview, VisualReviewChecks
from produccion.orchestration.visual_review import VisualReviewCoordinator
from produccion.storage.authorization import artifact_document


def register_visual_review(engine, state, target, review):
    manifest = artifact_document(state, state.active_visual_assets_id)
    resource = next(r for r in manifest["resources"] if r["visual_id"] == target.target_id)
    receipt = artifact_document(state, resource["receipt"]["origin"])
    plan = artifact_document(state, state.active_visual_plan_id)["output"]
    visual = next(v for v in plan["visuals"] if v["visual_id"] == target.target_id)
    checks = review.checks

    def mark(value):
        return "pass" if value else "fail"

    result = VisualReview(
        visual_id=target.target_id,
        asset_sha256=target.target_sha256,
        verdict="APROBADO" if review.verdict == "APROBADO" else "RECHAZADO",
        checks=VisualReviewChecks(
            plan_alignment=mark(checks.alignment),
            legibility=mark(checks.legibility),
            source_fidelity=mark(checks.factual_fidelity),
            context_preserved=mark(checks.context_preserved),
            source_visible=mark(checks.source_visible),
            balanced_composition=mark(checks.balanced_composition),
            no_synthetic_evidence=mark(checks.no_synthetic_evidence),
            no_generated_text_or_data=mark(checks.editorial_constraints),
            no_fake_interface_or_document=mark(checks.editorial_constraints),
            restrained_documentary_style=mark(checks.editorial_constraints),
            deterministic_composition=mark(checks.editorial_constraints),
        ),
        source_url=visual["required_source"],
        source_locator=receipt["details"]["locator"],
        verified_fact=visual["exact_fact"],
        notes=review.rationale,
        reviewed_by=state.production_reviews[target.target_id],
    )
    return VisualReviewCoordinator(engine.registry, engine.store).register(state.root, result)

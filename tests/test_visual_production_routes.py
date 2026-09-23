"""Las tres familias visuales conservan métodos de producción incompatibles."""

import json
from types import SimpleNamespace

import pytest

from produccion.agents.contracts import Visual
from produccion.domain.visual import VisualPlan
from produccion.domain.visual_assets import VisualAssets, VisualReview, VisualReviewChecks
from produccion.orchestration.production_targets import visual_author_revision
from produccion.orchestration.visual_review import VisualReviewCoordinator


def item(number, kind, *, fact=None, source=None):
    suffix = {
        "Escena realista": "narrativa",
        "Evidencia real": "evidencia",
        "Visual explicativo": "explicacion",
    }[kind]
    return Visual(
        visual_id=f"visual_{number:03d}",
        cut_ids=[f"corte_{number:03d}"],
        act="Acto de prueba",
        filename=f"visual_{number:03d}_{suffix}_prueba.png",
        function={
            "Escena realista": "Mostrar",
            "Evidencia real": "Demostrar",
            "Visual explicativo": "Explicar",
        }[kind],
        description="Descripción verificable de prueba",
        type=kind,
        movement="Estático",
        exact_fact=fact,
        required_source=source,
        status="Pendiente",
    )


def test_prepare_assigns_exclusive_production_routes(visual_project):
    department, root, _, _ = visual_project()
    state = department.store.load(root)
    data = department.plan_input(state)
    data.plan = VisualPlan(
        visuals=[
            item(1, "Escena realista"),
            item(2, "Visual explicativo", fact="42", source="https://example.invalid/"),
            item(3, "Evidencia real", fact="42", source="https://example.invalid/"),
        ]
    )
    resources = department.producer.prepare(data, "a" * 64).resources
    narrative, explanation, evidence = resources
    assert narrative.acquisition == "narrative_generation"
    assert narrative.prompt and "Sin texto legible" in narrative.prompt
    assert narrative.render_spec is None
    assert explanation.acquisition == "deterministic_render"
    assert explanation.prompt is None and "42" in explanation.render_spec
    assert evidence.acquisition == "source_only"
    assert evidence.prompt is evidence.render_spec is None


@pytest.mark.parametrize("route,expected", [("deterministic_render", True), ("source_only", False)])
def test_visual_review_routes_correction_to_its_author(route, expected):
    target = SimpleNamespace(
        kind="image",
        target_id="visual_003",
        material=json.dumps({"resource": {"acquisition": route}}),
    )
    assert visual_author_revision(target) is expected


def test_current_schema_rejects_legacy_generic_generation(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    manifest = department.load_assets(state, department.plan_input(state)).model_dump(mode="json")
    resource = manifest["resources"][0]
    resource.update(acquisition="generation", prompt="Prompt legado", render_spec=None)
    with pytest.raises(ValueError, match="generación genérica"):
        VisualAssets.model_validate(manifest)
    manifest["schema_version"] = 2
    assert VisualAssets.model_validate(manifest).schema_version == 2


@pytest.mark.parametrize(
    ("kind", "checks", "message"),
    [
        ("Escena realista", {}, "narrativa"),
        ("Visual explicativo", {}, "determinística"),
    ],
)
def test_review_cannot_approve_without_route_specific_checks(kind, checks, message):
    visual = item(1, kind)
    review = VisualReview(
        visual_id="visual_001",
        asset_sha256="a" * 64,
        verdict="APROBADO",
        checks=VisualReviewChecks(
            plan_alignment="pass",
            legibility="pass",
            source_fidelity="not_applicable",
            context_preserved="not_applicable",
            balanced_composition="pass",
            no_synthetic_evidence="pass",
            **checks,
        ),
        notes="Prueba",
        reviewed_by="coordinador_visual",
    )
    resource = type("Resource", (), {"acquisition": "irrelevante"})()
    with pytest.raises(ValueError, match=message):
        VisualReviewCoordinator._validate_semantics(visual, resource, review)


def test_stale_plan_is_actionable_even_with_old_asset_manifest(visual_project, monkeypatch):
    department, root, engine, _ = visual_project()
    state = department.prepare(root)
    original = department.registry.instruction_hash
    monkeypatch.setattr(
        department.registry,
        "instruction_hash",
        lambda role: "f" * 64 if role == "visual_producer" else original(role),
    )
    actions = engine.next_actions(state)
    assert any(action.agent_id == "visual_producer" for action in actions)

"""La revisión semántica habilita solo el hash observado y permite corregir rechazos."""

from produccion.domain.visual_assets import VisualReceipt, VisualReview, VisualReviewChecks
from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.visual import VisualCoordinator
from produccion.orchestration.visual_review import VisualReviewCoordinator
from produccion.storage.project_store import digest


def receipt(visual_id, content):
    return VisualReceipt(
        visual_id=visual_id,
        sha256=digest(content),
        origin_kind="rendered",
        origin="Recurso de prueba",
        renderer="renderer-local-de-prueba",
        registered_by="visual_asset_producer",
        simulated=True,
    )


def review(visual_id, content, verdict="APROBADO"):
    failed = verdict == "RECHAZADO"
    return VisualReview(
        visual_id=visual_id,
        asset_sha256=digest(content),
        verdict=verdict,
        checks=VisualReviewChecks(
            plan_alignment="fail" if failed else "pass",
            legibility="pass",
            source_fidelity="not_applicable",
            context_preserved="not_applicable",
            balanced_composition="pass",
            no_synthetic_evidence="pass",
            deterministic_composition="pass",
        ),
        notes="Falla deliberada" if failed else "Coincide con el plan",
        reviewed_by="Codex",
    )


def test_approved_review_enables_exact_file(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    content = b"visual revisado"
    path = root / state.artifacts["visual_001"].path
    path.write_bytes(content)
    state = department.register(root, receipt("visual_001", content))
    assert state.artifacts["visual_001"].status == "pending"
    verifier = VisualReviewCoordinator(department.registry)
    state = verifier.register(root, review("visual_001", content))
    assert state.artifacts["visual_001"].status == "produced"
    before = (root / "project.json").read_bytes()
    assert verifier.register(root, review("visual_001", content)) == state
    assert (root / "project.json").read_bytes() == before


def test_rejected_review_allows_corrected_file(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    path = root / state.artifacts["visual_001"].path
    original, corrected = b"visual incorrecto", b"visual corregido"
    path.write_bytes(original)
    department.register(root, receipt("visual_001", original))
    verifier = VisualReviewCoordinator(department.registry)
    state = verifier.register(root, review("visual_001", original, "RECHAZADO"))
    assert state.artifacts["visual_001"].status == "pending"
    path.write_bytes(corrected)
    state = department.register(root, receipt("visual_001", corrected))
    data = department.plan_input(state)
    resource = next(
        r
        for r in department.load_assets(state, data).resources
        if r.visual_id == "visual_001"
    )
    assert resource.status == "produced" and resource.verification is None


def test_evidence_approval_requires_exact_source_and_fact(visual_project):
    department, root, _, _ = visual_project()
    state = department.store.load(root)
    data = department.plan_input(state)
    visual = data.plan.visuals[0]
    visual.type = "Evidencia real"
    visual.required_source = "https://example.invalid/demo"
    visual.exact_fact = "Dato exacto"
    resource = department.producer.prepare(data, "a" * 64).resources[0]
    candidate = review(visual.visual_id, b"evidencia")
    try:
        VisualReviewCoordinator._validate_semantics(visual, resource, candidate)
    except ValueError as error:
        assert "fuente" in str(error)
    else:
        raise AssertionError("La evidencia sin fuente y ubicación no puede aprobarse")
    candidate.source_url = visual.required_source
    candidate.source_locator = "Página 1, tabla principal"
    candidate.verified_fact = visual.exact_fact
    candidate.checks.source_fidelity = "pass"
    candidate.checks.context_preserved = "pass"
    candidate.checks.source_visible = "pass"
    VisualReviewCoordinator._validate_semantics(visual, resource, candidate)


def test_control_enables_only_reviewed_visual(hito8_project):
    registry, root, _ = hito8_project()
    department = VisualCoordinator(registry)
    state = department.store.load(root)
    content = b"visual listo"
    path = root / state.artifacts["visual_001"].path
    path.write_bytes(content)
    state = department.register(root, receipt("visual_001", content))
    assert state.artifacts["visual_001"].status == "pending"
    VisualReviewCoordinator(registry).register(root, review("visual_001", content))
    state, report = ControlCoordinator().validate(root)
    assert not report.issues
    assert state.artifacts["visual_001"].status == "produced"
    assert "visual_001" in report.checked_artifact_ids

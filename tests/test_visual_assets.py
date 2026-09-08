"""Recursos aportados: archivos reales, hash y procedencia, sin aprobación implícita."""

import base64

import pytest

from produccion.domain.visual_assets import VisualReceipt
from produccion.storage.project_store import digest

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aJXkAAAAASUVORK5CYII="
)


def receipt(visual_id="visual_001", **changes):
    return VisualReceipt(
        **dict(
            dict(
                visual_id=visual_id,
                sha256=digest(PNG),
                origin_kind="rendered",
                origin="Imagen mínima de prueba, no publicable",
                renderer="renderer-local-de-prueba",
                registered_by="Prueba",
                simulated=True,
            ),
            **changes,
        )
    )


def test_prepare_register_repeat_and_remain_unverified(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    first_manifest = state.active_visual_assets_id
    data = department.plan_input(state)
    manifest = department.load_assets(state, data)
    assert all(
        r.status == "pending"
        and r.acquisition == "deterministic_render"
        and "16:9" in r.render_spec
        and r.prompt is None
        for r in manifest.resources
    )
    assert all(r.receipt is None for r in manifest.resources)
    before = (root / "project.json").read_bytes()
    assert department.prepare(root) == state
    assert (root / "project.json").read_bytes() == before
    for resource in manifest.resources:
        path = root / resource.target_path
        path.write_bytes(PNG)
        state = department.register(root, receipt(resource.visual_id))
        before = (root / "project.json").read_bytes()
        assert department.register(root, receipt(resource.visual_id)) == state
        assert (root / "project.json").read_bytes() == before
        assert state.artifacts[resource.visual_id].status == "pending"
    assert first_manifest in state.artifacts
    assert state.active_visual_assets_id != first_manifest
    assert len(state.approvals) == 2
    assert state.stage.value == "PRODUCTION"
    assert department.report(root).department_status == "VISUAL_PENDING"
    assert department.store.verify(root)[1] == []


@pytest.mark.parametrize(
    "failure", ["missing", "empty", "wrong_hash", "foreign", "mixed", "symlink"]
)
def test_invalid_registration_preserves_state(visual_project, tmp_path, failure):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    path = root / state.artifacts["visual_001"].path
    record = receipt()
    if failure == "empty":
        path.touch()
    elif failure == "symlink":
        source = tmp_path / "outside.png"
        source.write_bytes(PNG)
        path.symlink_to(source)
    elif failure != "missing":
        path.write_bytes(PNG)
    if failure == "wrong_hash":
        record = receipt(sha256="0" * 64)
    elif failure == "foreign":
        record = receipt("visual_999")
    elif failure == "mixed":
        record = receipt(simulated=False)
    before = (root / "project.json").read_bytes()
    with pytest.raises(ValueError):
        department.register(root, record)
    assert (root / "project.json").read_bytes() == before


def test_registered_file_and_provenance_cannot_be_replaced(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    path = root / state.artifacts["visual_001"].path
    path.write_bytes(PNG)
    department.register(root, receipt())
    with pytest.raises(ValueError, match="procedencia"):
        department.register(root, receipt(origin="otra procedencia"))
    path.write_bytes(b"MODIFICADO")
    with pytest.raises(ValueError, match="modificados"):
        department.report(root)


@pytest.mark.parametrize(
    "fields",
    [
        {"origin_kind": "generated"},
        {"origin_kind": "real"},
        {"origin_kind": "real", "source_url": "file:///etc/passwd"},
    ],
)
def test_receipt_requires_real_provenance(fields):
    with pytest.raises(ValueError):
        receipt(**fields)


def test_fake_evidence_is_rejected_by_specialist(visual_project):
    department, root, _, _ = visual_project()
    state = department.store.load(root)
    data = department.plan_input(state)
    data.plan.visuals[0].type = "Evidencia real"
    data.plan.visuals[0].required_source = "https://example.invalid/demo"
    manifest = department.producer.prepare(data, "a" * 64)
    resource = manifest.resources[0]
    assert resource.acquisition == "source_only"
    assert resource.prompt is None
    for record in (
        receipt(origin_kind="generated", model="test", prompt="prueba"),
        receipt(origin_kind="real", source_url="https://wrong.invalid/"),
    ):
        with pytest.raises(ValueError, match="material real"):
            department.producer.receive(root, data.plan, manifest, record)

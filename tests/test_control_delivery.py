"""Control distingue corrupción de aportes externos todavía pendientes."""

import json

from produccion.domain.contribution import ContributionReceipt
from produccion.domain.delivery import DeliveryManifest
from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator
from produccion.storage.contribution_store import ContributionStore
from produccion.storage.project_store import ProjectStore, digest


def test_pending_external_assets_do_not_block(hito8_project):
    _, root, engine = hito8_project()
    assert engine.next_actions(engine.store.load(root))[-1].agent_id == "production_validator"
    state, report = ControlCoordinator().validate(root)
    assert report.verdict == "READY_FOR_EDIT"
    assert state.active_validation_id
    kinds = {pending.kind for pending in report.pending_human}
    assert {"visual_asset", "host_video", "music_track", "youtube_thumbnail"} <= kinds
    assert not report.issues
    assert state.stage.value == "PRODUCTION"
    assert engine.next_actions(state)[-1].agent_id == "production_packager"


def test_missing_required_file_blocks_then_restores(hito8_project):
    _, root, _ = hito8_project()
    path = root / "03_cortes/corte_001.txt"
    original = path.read_bytes()
    before = (root / "project.json").read_bytes()
    path.unlink()
    state, report = ControlCoordinator().validate(root)
    assert state.active_validation_id is None
    assert report.verdict == "BLOCKED"
    assert any("Falta archivo" in problem.problem for problem in report.issues)
    assert (root / "project.json").read_bytes() == before
    path.write_bytes(original)
    _, restored = ControlCoordinator().validate(root)
    assert restored.verdict == "READY_FOR_EDIT"


def test_package_is_reproducible_and_inventory_verifies(hito8_project):
    _, root, _ = hito8_project()
    state, manifest = DeliveryCoordinator().package(root)
    package = root / "READY_FOR_EDIT"
    assert state.stage.value == "READY_FOR_EDIT"
    assert not any("falta Control" in item for item in state.pending)
    assert (package / "INSTRUCCIONES_IMOVIE.md").is_file()
    stored = DeliveryManifest.model_validate_json((package / "inventario.json").read_bytes())
    assert stored == manifest
    assert not any((package / pending.path).exists() for pending in manifest.pending_human)
    for entry in manifest.files:
        assert ProjectStore.file_digest(package / entry.package_path) == entry.sha256
    before = {p.relative_to(package): p.read_bytes() for p in package.rglob("*") if p.is_file()}
    repeated, same = DeliveryCoordinator().package(root)
    after = {p.relative_to(package): p.read_bytes() for p in package.rglob("*") if p.is_file()}
    assert repeated == state and same == manifest and after == before


def test_divergent_ready_for_edit_is_preserved(hito8_project):
    _, root, _ = hito8_project()
    foreign = root / "READY_FOR_EDIT/archivo_usuario.txt"
    foreign.write_text("conservar", encoding="utf-8")
    try:
        DeliveryCoordinator().package(root)
    except ValueError as error:
        assert "entrega distinta" in str(error)
    else:
        raise AssertionError("Una entrega desconocida no puede sobrescribirse")
    assert foreign.read_text(encoding="utf-8") == "conservar"
    assert ProjectStore().load(root).stage.value == "PRODUCTION"


def test_inventory_contains_no_credentials(hito8_project):
    _, root, _ = hito8_project()
    _, manifest = DeliveryCoordinator().package(root)
    data = json.loads(manifest.model_dump_json())
    assert all(".env" not in entry["source_path"] for entry in data["files"])


def test_produced_external_asset_and_receipt_are_packaged(hito8_project):
    _, root, engine = hito8_project()
    state = engine.store.load(root)
    key = "video_intro_001"
    path = root / state.artifacts[key].path
    payload = b"video aportado"
    path.write_bytes(payload)
    ContributionStore().register(
        root,
        ContributionReceipt(
            artifact_id=key,
            sha256=digest(payload),
            origin="GeminiFlow revisado por el usuario",
            registered_by="prueba",
        ),
    )
    _, report = ControlCoordinator().validate(root)
    assert key in report.checked_artifact_ids and f"recibo_{key}" in report.checked_artifact_ids
    _, manifest = DeliveryCoordinator().package(root)
    packaged = {entry.artifact_id for entry in manifest.files}
    assert {key, f"recibo_{key}"} <= packaged

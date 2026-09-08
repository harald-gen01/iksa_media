"""Ventanas de interrupción y conservación de entregas divergentes."""

import pytest

from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator
from produccion.storage.delivery_store import entries
from produccion.storage.project_store import ProjectStore


def test_published_package_is_reused_after_state_save_failure(hito8_project, monkeypatch):
    _, root, _ = hito8_project()
    store = ProjectStore()
    ControlCoordinator(store).validate(root)
    original_save = store.save
    monkeypatch.setattr(
        store,
        "save",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("corte simulado")),
    )
    with pytest.raises(RuntimeError, match="corte simulado"):
        DeliveryCoordinator(store).package(root)
    assert any((root / "READY_FOR_EDIT").iterdir())
    assert store.load(root).stage.value == "PRODUCTION"
    monkeypatch.setattr(store, "save", original_save)
    state, _ = DeliveryCoordinator(store).package(root)
    assert state.stage.value == "READY_FOR_EDIT"


def test_partial_temporary_is_completed_without_overwriting(hito8_project):
    _, root, _ = hito8_project()
    store = ProjectStore()
    state, report = ControlCoordinator(store).validate(root)
    validation = state.artifacts[state.active_validation_id]
    temporary = root / f".READY_FOR_EDIT.{validation.sha256[:12]}.tmp"
    first = entries(state, report)[0]
    target = temporary / first.package_path
    target.parent.mkdir(parents=True)
    target.write_bytes((root / first.source_path).read_bytes())
    saved, manifest = DeliveryCoordinator(store).package(root)
    assert saved.stage.value == "READY_FOR_EDIT"
    assert len(manifest.files) > 1 and not temporary.exists()


def test_modified_published_package_is_reported_not_repaired(hito8_project):
    _, root, _ = hito8_project()
    coordinator = DeliveryCoordinator()
    state, manifest = coordinator.package(root)
    target = root / "READY_FOR_EDIT" / manifest.files[0].package_path
    target.write_bytes(b"alterado")
    revision = state.revision
    with pytest.raises(ValueError, match="entrega distinta"):
        coordinator.package(root)
    assert target.read_bytes() == b"alterado"
    assert ProjectStore().load(root).revision == revision

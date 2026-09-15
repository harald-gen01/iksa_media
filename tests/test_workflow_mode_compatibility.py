"""Persistencia heredada, CLI y recuperación conservan el modo supervisado."""

import json

import pytest
from typer.testing import CliRunner

from produccion.cli import app
from produccion.domain.delivery import DeliveryManifest
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.states import WorkflowState
from produccion.domain.workflow_mode import WorkflowMode
from produccion.storage.channel_store import ChannelStore
from produccion.storage.project_store import ProjectStore, state_bytes


def test_legacy_state_and_interrupted_journal_preserve_bytes(tmp_path, monkeypatch):
    profile = ChannelProfile(name="Histórico")
    state = ProjectState(
        title="Histórico",
        root=tmp_path / "legacy",
        channel_id=profile.channel_id,
        channel_profile=profile,
    )
    store = ProjectStore()
    created = store.create(state)
    original = (state.root / "project.json").read_bytes()
    assert "workflow_mode" not in json.loads(original)
    assert store.load(state.root).workflow_mode == WorkflowMode.SUPERVISED
    assert state_bytes(store.load(state.root)) == original
    assert store.verify(state.root)[1] == []
    assert (state.root / "project.json").read_bytes() == original
    original_commit = store._commit
    monkeypatch.setattr(store, "_commit", lambda *_: (_ for _ in ()).throw(OSError("corte")))
    with pytest.raises(OSError):
        store.save(created.model_copy(update={"stage": WorkflowState.RESEARCH}), 0)
    journal = json.loads((state.root / ".project.pending.json").read_bytes())
    assert "workflow_mode" not in journal["state"]
    monkeypatch.setattr(store, "_commit", original_commit)
    recovered = store.recover(state.root)
    assert recovered.stage == WorkflowState.RESEARCH
    assert recovered.workflow_mode == WorkflowMode.SUPERVISED
    assert store.recover(state.root) == recovered


@pytest.mark.parametrize("mode", ["supervisado", "comercial_automatico"])
def test_cli_creates_explicit_mode_and_reopening_preserves_it(tmp_path, mode):
    profile = tmp_path / "canal.json"
    ChannelStore().create(profile, ChannelProfile(name="Canal local"))
    root = tmp_path / "video"
    args = [
        "proyecto",
        "crear",
        "--ruta",
        str(root),
        "--titulo",
        "Modo",
        "--perfil",
        str(profile),
        "--modo",
        mode,
    ]
    runner = CliRunner()
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert f"Modo: {mode}" in result.output
    before = (root / "project.json").read_bytes()
    assert json.loads(before)["workflow_mode"] == mode
    other = "supervisado" if mode == "comercial_automatico" else "comercial_automatico"
    result = runner.invoke(app, [*args[:-1], other])
    assert result.exit_code == 0
    assert (root / "project.json").read_bytes() == before


def test_legacy_delivery_keeps_identical_serialization():
    data = dict(
        schema_version=1,
        project_id="legacy",
        validation_id="control_1",
        validation_sha256="a" * 64,
        files=[],
        pending_human=[],
        editing_guide="Guía",
    )
    raw = json.dumps(data, indent=2, ensure_ascii=False)
    manifest = DeliveryManifest.model_validate_json(raw)
    assert manifest.workflow_mode == WorkflowMode.SUPERVISED
    assert manifest.model_dump_json(indent=2) == raw

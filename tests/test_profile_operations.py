"""CLI, journal y revisiones de producción ligadas al perfil."""

import pytest
from profile_helpers import PAYLOAD, RoutedFake, profiled_project
from test_profile_revision import revise
from typer.testing import CliRunner

from produccion.cli import app
from produccion.config import OPENAI_MODEL_FIELDS, Settings
from produccion.domain.execution_profile import build_profile
from produccion.storage.event_log import EventLog
from produccion.storage.execution_profiles import ensure_profile, load_profile


def test_cli_revision_is_explicit_and_keeps_future_work(tmp_path, monkeypatch):
    engine, state, settings, _ = profiled_project(tmp_path)
    settings.role_models["writer"] = settings.role_models["writer"].model_copy(
        update={"model": "replacement"}
    )
    monkeypatch.setattr(Settings, "load", lambda _: settings)
    args = [
        "perfil-ejecucion",
        "revisar",
        "--ruta",
        str(state.root),
        "--por",
        "usuario",
        "--motivo",
        "Cambiar modelo",
    ]
    before = (state.root / "project.json").read_bytes()
    preview = CliRunner().invoke(app, args)
    assert preview.exit_code == 0 and "writer" in preview.output
    assert before == (state.root / "project.json").read_bytes()
    saved = CliRunner().invoke(app, [*args, "--confirmar"])
    assert saved.exit_code == 0, saved.output
    assert load_profile(engine.store.load(state.root)).version == 2


def test_profile_revision_recovers_atomically(tmp_path, monkeypatch):
    engine, state, _, _ = profiled_project(tmp_path)
    append = EventLog.append
    monkeypatch.setattr(EventLog, "append", lambda *args: (_ for _ in ()).throw(OSError("stop")))
    with pytest.raises(OSError):
        revise(engine, state, "writer")
    monkeypatch.setattr(EventLog, "append", append)
    recovered = engine.store.recover(state.root)
    assert load_profile(recovered).version == 2
    assert engine.store.verify(state.root)[1] == []
    before = (state.root / "project.json").read_bytes()
    engine.store.recover(state.root)
    assert before == (state.root / "project.json").read_bytes()


def test_idea_can_be_revised_without_erasing_old_result(tmp_path):
    engine, state, _, profile = profiled_project(tmp_path)
    state = engine.run(state.root, "idea_producer", PAYLOAD, RoutedFake(engine.registry, profile))
    first = state.active_idea_id
    state, profile = revise(engine, state, "idea_producer")
    state = engine.run(state.root, "idea_producer", PAYLOAD, RoutedFake(engine.registry, profile))
    assert first in state.artifacts and state.active_idea_id != first


def test_packaging_revision_preserves_audio_and_versions(hito7_project):
    registry, root, engine, _ = hito7_project(real=True)
    state = engine.store.load(root)
    settings = Settings(
        role_models={
            role: {"provider": "openai", "model": "test-model"} for role in OPENAI_MODEL_FIELDS
        }
    )
    profile = build_profile(state, registry, settings)
    state = ensure_profile(state, profile, engine.store)
    old_audio, old_packaging = state.active_audio_id, state.active_packaging_id
    revised, profile = revise(engine, state, "packaging_producer")
    assert revised.active_audio_id == old_audio
    assert revised.active_packaging_id is None and revised.active_metadata_id is None
    revised = engine.run(root, "packaging_producer", None, RoutedFake(registry, profile))
    assert revised.active_packaging_id != old_packaging
    assert old_packaging in revised.artifacts

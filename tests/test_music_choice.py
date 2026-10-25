"""La música elegida para un video se guarda en él y sobrevive al reanudar."""

import pytest
from test_idea_production import WHEN, setup
from typer.testing import CliRunner

from produccion.cli import app
from produccion.orchestration.idea_production import read_idea, start_project
from produccion.orchestration.music_choice import music_choice


def project(tmp_path, music=None):
    defaults, engine, _ = setup(tmp_path)
    idea = read_idea("Una idea", None, defaults.audience_context)
    root, _ = start_project(
        engine, defaults, idea, "Una idea", pin_profile=None, now=WHEN, music=music
    )
    return defaults, engine.store, root


def test_the_choice_made_at_creation_is_kept_when_resuming(tmp_path):
    defaults, store, root = project(tmp_path, "lyria")
    assert store.load(root).music_mode == "lyria" and defaults.music == "ninguna"
    # Reanudar sin --musica usa lo guardado, no la configuración local.
    assert music_choice(store, root, None, defaults.music) == "lyria"


def test_without_a_choice_the_local_configuration_is_frozen_in_the_video(tmp_path):
    defaults, store, root = project(tmp_path)
    assert store.load(root).music_mode == "ninguna"
    assert music_choice(store, root, None, "lyria") == "ninguna"


def test_a_new_explicit_choice_replaces_the_saved_one(tmp_path):
    defaults, store, root = project(tmp_path, "lyria")
    revision = store.load(root).revision
    assert music_choice(store, root, "propia", defaults.music) == "propia"
    assert store.load(root).music_mode == "propia"
    assert music_choice(store, root, None, defaults.music) == "propia"
    # Repetir la misma elección no reescribe el proyecto.
    music_choice(store, root, "propia", defaults.music)
    assert store.load(root).revision == revision + 1
    with pytest.raises(ValueError, match="ninguna"):
        music_choice(store, root, "radio", defaults.music)


def test_a_project_without_a_saved_choice_uses_the_local_configuration(tmp_path):
    defaults, store, root = project(tmp_path)
    state = store.load(root)
    legacy = state.model_copy(update={"music_mode": None})
    store.save(legacy, state.revision)
    assert music_choice(store, root, None, "propia") == "propia"


def test_producir_resumes_with_the_music_chosen_when_the_video_was_created(
    tmp_path, monkeypatch
):
    defaults, _, _ = setup(tmp_path)
    monkeypatch.setattr("produccion.produce_cli.load_defaults", lambda: defaults)
    asked = []

    def assemble(root, music, generator=None, library=None, profile=None):
        asked.append(music)
        raise ValueError("solo se registra el modo pedido")

    monkeypatch.setattr("produccion.produce_cli.assemble_video", assemble)
    cli = CliRunner()
    args = ["producir", "--idea", "Una idea", "--musica", "lyria", "--json"]
    cli.invoke(app, args)
    root = next((tmp_path / "videos").iterdir())
    cli.invoke(app, ["producir", "--reanudar", str(root), "--json"])
    assert asked == ["lyria", "lyria"] and defaults.music == "ninguna"

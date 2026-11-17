"""Una idea crea su proyecto y llega a READY_FOR_EDIT sin pasos manuales."""

import json
from datetime import datetime

import pytest
from typer.testing import CliRunner

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.cli import app
from produccion.config import system_root
from produccion.domain.models import ChannelProfile
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.idea_production import (
    ProductionDefaults,
    load_defaults,
    pending_idea,
    read_idea,
    run_until_done,
    save_defaults,
    slug,
    start_project,
)
from produccion.storage.channel_store import ChannelStore

WHEN = datetime(2026, 10, 9, 12, 0, 0)


def setup(tmp_path, max_actions=1000):
    profile = tmp_path / "canal.json"
    ChannelStore().create(profile, ChannelProfile(name="Canal de prueba"))
    (tmp_path / "videos").mkdir()
    defaults = ProductionDefaults(
        projects_root=tmp_path / "videos",
        channel_profile=profile,
        audience_context="Audiencia de prueba",
        execution="simulada",
        max_actions=max_actions,
    )
    registry = AgentRegistry(system_root())
    engine = WorkflowEngine(registry)
    runner = AutomationRunner(engine, lambda _: SimulatedExecutor(registry))
    return defaults, engine, runner


def test_one_idea_reaches_ready_for_edit_without_manual_steps(tmp_path):
    defaults, engine, runner = setup(tmp_path, max_actions=7)
    idea = read_idea("¿Por qué sube la renta?", None, defaults.audience_context)
    root, payload = start_project(engine, defaults, idea, "Por qué sube la renta",
                                  pin_profile=None, now=WHEN)
    assert root == (tmp_path / "videos" / "20261009-120000-por-que-sube-la-renta").resolve()
    assert json.loads((root / "idea" / "idea.json").read_text()) == payload
    state = run_until_done(runner, root, "simulada", defaults.max_actions, payload)
    assert state.stage == "READY_FOR_EDIT" and state.automation.status == "complete"
    assert not state.approvals and state.workflow_mode == "comercial_automatico"
    brief = json.loads((root / state.artifacts[state.active_brief_id].path).read_text())
    assert brief["input_refs"]["user_idea"]["artifact_id"] == "idea_usuario"
    revision = state.revision
    again = run_until_done(runner, root, "simulada", defaults.max_actions)
    assert again.stage == "READY_FOR_EDIT" and again.revision in (revision, revision + 1)


def test_each_idea_gets_its_own_folder_and_none_is_reused(tmp_path):
    defaults, engine, _ = setup(tmp_path)
    idea = read_idea("Una idea", None, defaults.audience_context)
    first, _ = start_project(engine, defaults, idea, "Una idea", pin_profile=None, now=WHEN)
    with pytest.raises(ValueError, match="Ya existe una carpeta"):
        start_project(engine, defaults, idea, "Una idea", pin_profile=None, now=WHEN)
    later = WHEN.replace(second=1)
    second, _ = start_project(engine, defaults, idea, "Una idea", pin_profile=None, now=later)
    assert first != second and first.parent == second.parent
    assert pending_idea(engine.store.load(first))["ideas"] == ["Una idea"]


def test_idea_sources_and_configuration_are_validated(tmp_path):
    defaults, _, _ = setup(tmp_path)
    file = tmp_path / "idea.json"
    file.write_text(json.dumps({"ideas": ["Desde archivo"], "audience_context": "Propia"}))
    assert read_idea(None, file, "Por defecto").audience_context == "Propia"
    file.write_text("Texto libre de una idea")
    assert read_idea(None, file, "Por defecto").ideas == ["Texto libre de una idea"]
    with pytest.raises(ValueError, match="no ambas"):
        read_idea("a", file, "x")
    assert slug("¿Qué pasó con México, S.A. de C.V.?") == "que-paso-con-mexico-s-a"

    config = tmp_path / "config.json"
    with pytest.raises(ValueError, match="configuración inicial"):
        load_defaults(config)
    assert load_defaults(save_defaults(defaults, config) and config) == defaults
    inside = defaults.model_copy(update={"projects_root": system_root() / "tests"})
    with pytest.raises(ValueError, match="dentro del repositorio"):
        save_defaults(inside, config)


def test_command_runs_from_idea_and_resumes_the_same_project(tmp_path, monkeypatch):
    defaults, _, _ = setup(tmp_path)
    monkeypatch.setattr("produccion.produce_cli.load_defaults", lambda: defaults)
    cli = CliRunner()
    result = cli.invoke(app, ["producir", "--idea", "Una idea de prueba", "--json"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["etapa"] == "READY_FOR_EDIT" and summary["bloqueo"] is None
    assert summary["video"].endswith("10_manifiestos/armado/contenido_v001.mp4")
    assert summary["ruta"].startswith(str((tmp_path / "videos").resolve()))
    resumed = cli.invoke(app, ["producir", "--reanudar", summary["ruta"], "--json"])
    assert resumed.exit_code == 0 and json.loads(resumed.output)["ruta"] == summary["ruta"]
    assert len(list((tmp_path / "videos").iterdir())) == 1
    assert cli.invoke(app, ["producir", "--json"]).exit_code == 1

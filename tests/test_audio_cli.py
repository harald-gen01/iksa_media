import json

from typer.testing import CliRunner

from produccion.cli import app
from produccion.domain.fingerprints import fingerprint


def test_cli_declines_then_approves_exact_batch(audio_project, monkeypatch):
    coordinator, root, synth = audio_project(real=True)
    monkeypatch.setattr("produccion.audio_cli.synthesizer", lambda choice: synth)
    args = ["audio", "generar", "--ruta", str(root), "--sintetizador", "elevenlabs"]
    declined = CliRunner().invoke(app, args, input="n\n")
    assert declined.exit_code == 0, declined.output
    assert "Caracteres a enviar" in declined.output and "SHA-256" in declined.output
    state = coordinator.store.load(root)
    assert synth.calls == [] and coordinator.records.load(state).approvals == []
    accepted = CliRunner().invoke(app, args, input="y\n")
    assert accepted.exit_code == 0, accepted.output
    assert "AUDIO_COMPLETE" in accepted.output and len(synth.calls) == 3
    before = (root / "project.json").read_bytes()
    repeated = CliRunner().invoke(app, args)
    assert repeated.exit_code == 0, repeated.output
    assert "¿Autorizas" not in repeated.output
    assert (root / "project.json").read_bytes() == before and len(synth.calls) == 3


def test_cli_existing_approval_resumes_without_asking_again(audio_project, monkeypatch):
    coordinator, root, synth = audio_project(real=True)
    state = coordinator.prepare(root, synth)
    view = coordinator.preflight(root, synth)
    coordinator.authorize(root, synth, state.revision, fingerprint(view), "Usuario de prueba")
    monkeypatch.setattr("produccion.audio_cli.synthesizer", lambda choice: synth)
    result = CliRunner().invoke(app, ["audio", "generar", "--ruta", str(root)])
    assert result.exit_code == 0, result.output
    assert "¿Autorizas" not in result.output and len(synth.calls) == 3


def test_cli_simulation_and_retry_report(audio_project, monkeypatch):
    coordinator, root, synth = audio_project()
    synth.fail = {"corte_001"}
    monkeypatch.setattr("produccion.audio_cli.synthesizer", lambda choice: synth)
    args = ["audio", "generar", "--ruta", str(root)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1 and "UNKNOWN_EXTERNAL_RESULT" in result.output
    synth.fail.clear()
    result = CliRunner().invoke(app, args + ["--reintentar-corte", "corte_001"])
    assert result.exit_code == 0, result.output
    assert "SIMULACIÓN" in result.output and len(synth.calls) == 4


def test_cli_cuts_with_explicit_acts_and_local_agent(audio_project, tmp_path):
    coordinator, root, _ = audio_project(cut=False, text="Uno. Dos.")
    acts = tmp_path / "actos.json"
    acts.write_text(json.dumps([{"start": 0, "act": "A"}, {"start": 5, "act": "B"}]))
    result = CliRunner().invoke(
        app,
        [
            "cortes",
            "crear",
            "--ruta",
            str(root),
            "--actos",
            str(acts),
        ],
    )
    assert result.exit_code == 0, result.output
    cuts = coordinator.inputs.cuts(coordinator.store.load(root))
    assert [c.act for c in cuts.cuts] == ["A", "B"]
    _, other, _ = audio_project(cut=False)
    result = CliRunner().invoke(
        app,
        [
            "agente",
            "ejecutar",
            "--ruta",
            str(other),
            "--id",
            "script_cutter",
            "--ejecutor",
            "openai",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Ejecutor: local" in result.output

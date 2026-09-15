"""Integración de la nueva autoridad con consumidores, entrega y recuperación."""

import json

import pytest
from commercial_helpers import approve_brief, awaiting_commercial_audit, commercial_flow
from test_control_cli import isolated_cli

from produccion.integrations.elevenlabs import SimulatedSynthesizer
from produccion.orchestration.audio import AudioCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator
from produccion.orchestration.visual import VisualCoordinator
from produccion.storage.event_log import EventLog
from produccion.storage.project_store import ProjectStore
from produccion.storage.promotion_checks import validate_promotion


def test_commercial_authority_survives_cli_handoff(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    state = engine.store.load(root)
    brief = state.artifacts[state.active_brief_id]
    approved = isolated_cli(
        "aprobar",
        "brief",
        "--ruta",
        str(root),
        "--version",
        "1",
        "--sha256",
        brief.sha256,
        "--por",
        "prueba",
        "--confirmar",
    )
    assert approved.returncode == 0, approved.stdout + approved.stderr
    continued = isolated_cli("ejecutar", "--ruta", str(root))
    assert continued.returncode == 0, continued.stdout + continued.stderr
    assert "PRODUCTION" in continued.stdout
    audio = AudioCoordinator(engine.registry)
    synth = SimulatedSynthesizer()
    audio.prepare(root, synth)
    audio.run(root, synth)
    engine.run(root, "visual_producer", None, executor)
    VisualCoordinator(engine.registry).prepare(root)
    for role in (
        "host_segments_writer",
        "music_producer",
        "packaging_producer",
        "metadata_producer",
    ):
        engine.run(root, role, None, executor)
    incomplete = isolated_cli("entrega", "preparar", "--ruta", str(root))
    assert incomplete.returncode != 0  # Sin revisiones/recursos de E ya no se entrega.
    continued = isolated_cli("flujo", "automatico", "--ruta", str(root), "--max-acciones", "100")
    assert continued.returncode == 0, continued.stdout + continued.stderr
    delivered = isolated_cli("entrega", "preparar", "--ruta", str(root))
    assert delivered.returncode == 0, delivered.stdout + delivered.stderr
    state = engine.store.load(root)
    inventory = json.loads((root / "READY_FOR_EDIT/inventario.json").read_bytes())
    assert inventory["workflow_mode"] == "comercial_automatico"
    assert inventory["promotion_id"] == state.active_promotion_id
    assert state.active_promotion_id in {item["artifact_id"] for item in inventory["files"]}
    promotion = validate_promotion(state)
    assert {
        getattr(promotion, role).artifact_id
        for role in ("brief", "script", "diagnosis", "claim_audit")
    } <= {item["artifact_id"] for item in inventory["files"]}
    assert {item["kind"] for item in inventory["pending_human"]} >= {"host_video", "music_track"}
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    before = {p: p.read_bytes() for p in (root / "READY_FOR_EDIT").rglob("*") if p.is_file()}
    assert DeliveryCoordinator().package(root)[0] == state
    assert all(p.read_bytes() == content for p, content in before.items())


@pytest.mark.parametrize("phase", ["before_manifest", "after_manifest"])
def test_promotion_recovers_without_another_model_call(tmp_path, monkeypatch, phase):
    engine, root, executor = awaiting_commercial_audit(tmp_path)
    before = engine.store.load(root)

    def interrupt(*_):
        raise OSError("interrupción de prueba")

    with monkeypatch.context() as patch:
        if phase == "before_manifest":
            patch.setattr(engine.store, "_commit", interrupt)
        else:
            patch.setattr(EventLog, "append", interrupt)
        with pytest.raises(OSError):
            engine.run(root, "claim_auditor", None, executor)
    with pytest.raises(ValueError, match="interrumpida"):
        engine.store.load(root)
    recovered = ProjectStore().recover(root)
    assert recovered.revision == before.revision + 1
    validate_promotion(recovered)
    monkeypatch.setattr(executor, "run", lambda *_: pytest.fail("No repetir consumo"))
    assert engine.run(root, "claim_auditor", None, executor) == recovered
    assert ProjectStore().recover(root) == recovered


def test_new_brief_clears_previous_authority(tmp_path):
    engine, root, executor = commercial_flow(tmp_path)
    approve_brief(engine, root)
    executor.verdicts = ("REPLANTEAR",)
    state = engine.advance(root, executor)
    assert state.brief_version == 2 and state.active_promotion_id is None
    assert len(state.approvals) == 1
    approve_brief(engine, root)
    executor.verdicts = ("APROBADO",)
    state = engine.advance(root, executor)
    assert validate_promotion(state).brief.version == 2
    assert [a.checkpoint for a in state.approvals] == ["brief", "brief"]

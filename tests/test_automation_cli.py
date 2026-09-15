"""El corredor se reabre en procesos sin acceso a la red."""

import json

from commercial_helpers import approve_brief, commercial_flow
from consumption_helpers import LIMITS
from test_control_cli import isolated_cli


def test_process_handoff_and_persistent_operational_block(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    args = ("flujo", "automatico", "--ruta", str(root), "--ejecucion", "simulada")
    first = isolated_cli(*args)
    assert first.returncode == 0, first.stderr
    assert "AWAITING_BRIEF_APPROVAL" in first.stdout
    approve_brief(engine, root)
    limited = isolated_cli(*args, "--max-acciones", "1")
    assert limited.returncode == 0 and "ACTION_LIMIT" in limited.stdout
    resumed = isolated_cli(*args, "--max-acciones", "100")
    assert resumed.returncode == 0 and "READY_FOR_EDIT" in resumed.stdout
    status = isolated_cli("flujo", "estado", "--ruta", str(root))
    assert status.returncode == 0 and "READY_FOR_EDIT" in status.stdout
    state = engine.store.load(root)
    assert state.active_cuts_id and [a.checkpoint for a in state.approvals] == ["brief"]


def test_policy_cli_records_and_reuses_authorized_limits(tmp_path):
    engine, root, _ = commercial_flow(tmp_path)
    path = tmp_path / "limits.json"
    path.write_text(json.dumps(LIMITS))
    args = (
        "consumo",
        "registrar",
        "--ruta",
        str(root),
        "--archivo",
        str(path),
        "--por",
        "prueba",
        "--motivo",
        "Prueba sin red",
    )
    registered = isolated_cli(*args)
    assert registered.returncode == 0, registered.stderr
    before = engine.store.load(root)
    assert isolated_cli(*args).returncode == 0
    assert engine.store.load(root) == before
    status = isolated_cli("consumo", "estado", "--ruta", str(root))
    assert status.returncode == 0 and "openai_calls" in status.stdout

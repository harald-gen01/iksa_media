"""Demostración en procesos nuevos, con conexiones bloqueadas explícitamente."""

import json
import subprocess
import sys

from typer.testing import CliRunner

from produccion.cli import app
from produccion.storage.project_store import ProjectStore


def isolated_cli(*args):
    code = (
        "import runpy,socket; "
        "deny=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Red prohibida')); "
        "socket.socket.connect=deny; socket.socket.connect_ex=deny; "
        "socket.create_connection=deny; socket.getaddrinfo=deny; "
        "runpy.run_module('produccion',run_name='__main__')"
    )
    result = subprocess.run(
        [sys.executable, "-c", code, *args],
        capture_output=True,
        text=True,
        timeout=30,
        cwd="/private/tmp",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_cli_plan_prepare_status_and_repeat_without_network(audio_project):
    _, root, _ = audio_project()
    assert "imágenes aún no producidas" in isolated_cli("visual", "planificar", "--ruta", str(root))
    state = ProjectStore().load(root)
    before = (root / "project.json").read_bytes()
    isolated_cli("visual", "planificar", "--ruta", str(root))
    assert (root / "project.json").read_bytes() == before
    assert state.active_visual_plan_id
    assert "VISUAL_PENDING" in isolated_cli("visual", "preparar", "--ruta", str(root))
    before = (root / "project.json").read_bytes()
    report = json.loads(isolated_cli("visual", "estado", "--ruta", str(root)))
    assert "Cortes cubiertos: 3/3" in report["contract_checks"]
    assert "Recursos recibidos: 0/2" in report["contract_checks"]
    assert "Recursos verificados: 0/2" in report["contract_checks"]
    isolated_cli("visual", "preparar", "--ruta", str(root))
    assert (root / "project.json").read_bytes() == before
    isolated_cli("proyecto", "verificar", "--ruta", str(root))
    assert not list((root / "06_visuales").iterdir())


def test_cli_rejects_unreviewed_hash_and_never_auto_approves(visual_project):
    department, root, _, _ = visual_project()
    state = department.prepare(root)
    (root / state.artifacts["visual_001"].path).write_bytes(b"archivo de prueba")
    receipt = root / "recibo.json"
    receipt.write_text(
        json.dumps(
            dict(
                visual_id="visual_001",
                sha256="0" * 64,
                    origin_kind="rendered",
                    origin="Prueba",
                    renderer="renderer-local-de-prueba",
                registered_by="Prueba",
                simulated=True,
            )
        )
    )
    before = (root / "project.json").read_bytes()
    result = CliRunner().invoke(
        app, ["visual", "registrar", "--ruta", str(root), "--recibo", str(receipt)]
    )
    assert result.exit_code == 1
    assert "hash" in result.output
    assert (root / "project.json").read_bytes() == before

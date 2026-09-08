"""Control y Entrega funcionan en procesos nuevos y sin red."""

import subprocess
import sys

from produccion.storage.project_store import ProjectStore


def isolated_cli(*args):
    code = (
        "import runpy,socket; "
        "deny=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Red prohibida')); "
        "socket.socket.connect=deny; socket.socket.connect_ex=deny; "
        "socket.create_connection=deny; socket.getaddrinfo=deny; "
        "runpy.run_module('produccion',run_name='__main__')"
    )
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        capture_output=True,
        text=True,
        timeout=30,
        cwd="/private/tmp",
    )


def test_control_and_delivery_cli(hito8_project):
    _, root, _ = hito8_project()
    validation = isolated_cli("control", "validar", "--ruta", str(root))
    assert validation.returncode == 0, validation.stdout + validation.stderr
    assert "Veredicto: READY_FOR_EDIT" in validation.stdout
    assert "Pendientes humanos no bloqueantes" in validation.stdout
    delivery = isolated_cli("entrega", "preparar", "--ruta", str(root))
    assert delivery.returncode == 0, delivery.stdout + delivery.stderr
    assert "READY_FOR_EDIT:" in delivery.stdout
    state = ProjectStore().load(root)
    assert state.stage.value == "READY_FOR_EDIT" and state.active_delivery_id
    before = (root / "project.json").read_bytes()
    repeated = isolated_cli("entrega", "preparar", "--ruta", str(root))
    assert repeated.returncode == 0, repeated.stdout + repeated.stderr
    assert (root / "project.json").read_bytes() == before

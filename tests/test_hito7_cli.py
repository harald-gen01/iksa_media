"""Recorrido CLI del Hito 7 en procesos nuevos con conexiones bloqueadas."""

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
    result = subprocess.run(
        [sys.executable, "-c", code, *args],
        capture_output=True,
        text=True,
        timeout=30,
        cwd="/private/tmp",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_hito7_cli_independent_processes_no_external_work(audio_project):
    _, root, _ = audio_project()
    commands = (
        (("humano", "generar"), "no se generó"),
        (("musica", "generar"), "no se buscó"),
        (("youtube", "empaque"), "elección final"),
        (("youtube", "metadatos"), "no se publicó"),
    )
    for command, message in commands:
        assert message in isolated_cli(*command, "--ruta", str(root))
    state = ProjectStore().load(root)
    assert all(
        (
            state.active_host_segments_id,
            state.active_music_id,
            state.active_packaging_id,
            state.active_metadata_id,
        )
    )
    assert len(state.approvals) == 2 and state.stage.value == "PRODUCTION"
    assert not list((root / "08_conductor/intro").iterdir())
    assert not list((root / "08_conductor/tomas_a_camara").iterdir())
    assert not list((root / "08_conductor/outro").iterdir())
    assert not (root / "09_empaque_youtube/miniatura_v001.png").exists()
    assert "0 errores" in isolated_cli("proyecto", "verificar", "--ruta", str(root))
    before = (root / "project.json").read_bytes()
    for command, _ in commands:
        isolated_cli(*command, "--ruta", str(root))
    assert (root / "project.json").read_bytes() == before

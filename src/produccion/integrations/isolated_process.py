"""Llamada a un proceso aparte, sin credenciales y con límites, para abrir archivos externos."""

import json
import os
import resource
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def limit_process(file_bytes=20_000_000):
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    if sys.platform != "darwin":  # macOS no aplica este límite de memoria.
        resource.setrlimit(resource.RLIMIT_AS, (2_000_000_000, 2_000_000_000))
    resource.setrlimit(resource.RLIMIT_FSIZE, (file_bytes, file_bytes))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def call_isolated(module, data, request, *, timeout=45):
    """(resultado, bytes de salida) del módulo; sus ValueError llegan con el mismo mensaje."""
    with TemporaryDirectory(prefix="produccion-aislado-") as temporary:
        directory = Path(temporary)
        (directory / "source.bin").write_bytes(data)
        (directory / "request.json").write_text(json.dumps(request, ensure_ascii=False))
        environment = {
            key: os.environ[key] for key in ("PATH", "LANG", "TMPDIR") if key in os.environ
        }
        try:
            result = subprocess.run(
                [sys.executable, "-m", module, temporary],
                cwd=temporary,
                env=environment,
                timeout=timeout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise ValueError("El archivo externo superó el tiempo de proceso.") from None
        if result.returncode:
            error = directory / "error.json"
            message = json.loads(error.read_text())["message"] if error.exists() else ""
            raise ValueError(message[:300] or "No se pudo procesar el archivo externo.")
        output = (directory / "output.bin").read_bytes()
        return json.loads((directory / "result.json").read_text()), output


def serve(handler):
    """Lado del proceso aparte: handler(bytes, solicitud) -> (resultado, bytes)."""
    directory = Path(sys.argv[1])
    limit_process(60_000_000)
    try:
        request = json.loads((directory / "request.json").read_text())
        result, output = handler((directory / "source.bin").read_bytes(), request)
        (directory / "output.bin").write_bytes(output)
        (directory / "result.json").write_text(json.dumps(result, ensure_ascii=False))
    except ValueError as error:
        (directory / "error.json").write_text(json.dumps({"message": str(error)}))
        sys.exit(2)
    except Exception:
        sys.exit(2)

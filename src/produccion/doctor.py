"""Diagnóstico local; no inicializa clientes ni hace llamadas de red."""

import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryFile

from imageio_ffmpeg import get_ffmpeg_exe, get_ffmpeg_version

from produccion.config import OPENAI_MODEL_FIELDS, Settings


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


def diagnose(root: Path) -> list[Check]:
    python_ok = sys.version_info[:2] == (3, 11)
    venv_ok = (
        sys.prefix != sys.base_prefix
        and Path(sys.prefix).resolve() == (root / ".venv").resolve()
        and (root / ".venv" / "pyvenv.cfg").is_file()
    )
    checks = [
        Check("Python", "ok" if python_ok else "error", "Se requiere Python 3.11."),
        Check("Ambiente virtual", "ok" if venv_ok else "error", "Usar uv run en este sistema."),
    ]
    try:
        ffmpeg = Path(get_ffmpeg_exe()).resolve()
        ffmpeg_ok = ffmpeg.is_file() and ffmpeg.is_relative_to((root / ".venv").resolve())
        version = get_ffmpeg_version()
    except (OSError, RuntimeError):
        ffmpeg_ok, version = False, "no disponible"
    checks.append(
        Check(
            "FFmpeg",
            "ok" if ffmpeg_ok else "error",
            f"Versión {version} dentro de .venv." if ffmpeg_ok else "Ejecutar uv sync.",
        )
    )
    try:
        if not (root / "pyproject.toml").is_file() or not (root / "AGENTS.md").is_file():
            raise OSError("Checkout incompleto")
        with TemporaryFile(dir=root, prefix=".doctor-") as probe:
            probe.write(b"ok")
            probe.flush()
    except OSError:
        checks.append(Check("Repositorio", "error", "Revisar estructura y permisos de escritura."))
    else:
        checks.append(Check("Repositorio", "ok", "Estructura y escritura disponibles."))

    try:
        settings = Settings.load(root)
    except (OSError, UnicodeError, ValueError):
        checks.append(Check("Configuración", "error", "No se pudo leer el .env del sistema."))
        return checks

    services = [
        ("OpenAI", ("openai_api_key",)),
        ("ElevenLabs", ("elevenlabs_api_key", "elevenlabs_voice_id", "elevenlabs_model_id")),
    ]
    if any(settings.provider_for(role) == "gemini" for role in OPENAI_MODEL_FIELDS):
        services.append(("Gemini", ("gemini_api_key",)))
    for service, fields in services:
        missing = [field.upper() for field in fields if not getattr(settings, field)]
        for role, legacy_field in OPENAI_MODEL_FIELDS.items():
            if settings.provider_for(role) == service.lower():
                try:
                    settings.model_for(role)
                except ValueError:
                    missing.append(legacy_field.upper())
        checks.append(
            Check(
                service,
                "opcional no configurado" if missing else "ok",
                ("Falta: " + ", ".join(missing))
                if missing
                else "Valores presentes; conexión no verificada.",
            )
        )
    return checks

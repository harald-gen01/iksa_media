"""Entrada única: configurar una vez y producir cada video desde una idea."""

import json
from pathlib import Path
from typing import Annotated

import typer

from produccion.agents.factory import executor_for
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.execution_profile import build_profile
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.idea_production import (
    ProductionDefaults,
    load_defaults,
    pending_idea,
    read_idea,
    run_until_done,
    save_defaults,
    start_project,
)
from produccion.orchestration.music_choice import music_choice
from produccion.project_cli import user_errors
from produccion.storage.execution_profiles import ensure_profile
from produccion.video_cli import assemble_video

EXIT_BLOCKED = 2


def configure(
    raiz: Annotated[Path, typer.Option("--raiz", help="Carpeta donde se crean los videos.")],
    perfil: Annotated[Path, typer.Option("--perfil", help="Perfil JSON del canal.")],
    contexto: Annotated[str, typer.Option("--contexto", help="Audiencia y tratamiento.")],
    ejecucion: Annotated[str, typer.Option("--ejecucion")] = "real",
    contacto: Annotated[
        str | None, typer.Option("--contacto", help="Correo declarado a la SEC, que lo exige.")
    ] = None,
    musica: Annotated[str, typer.Option("--musica", help="ninguna, propia o lyria.")] = "ninguna",
    biblioteca: Annotated[
        Path | None, typer.Option("--biblioteca", help="Carpeta de la biblioteca de audio.")
    ] = None,
) -> None:
    """Guarda la configuración inicial reusable; no almacena credenciales."""
    with user_errors():
        defaults = save_defaults(
            ProductionDefaults(
                projects_root=raiz.expanduser().resolve(),
                channel_profile=perfil.expanduser().resolve(),
                audience_context=contexto,
                execution=ejecucion,
                contact_email=contacto,
                music=musica,
                audio_library=biblioteca.expanduser().resolve() if biblioteca else None,
            )
        )
        typer.echo(defaults.model_dump_json(indent=2))


def produce(
    idea: Annotated[str | None, typer.Option("--idea", help="La idea del video.")] = None,
    archivo: Annotated[Path | None, typer.Option("--archivo", help="Archivo con la idea.")] = None,
    reanudar: Annotated[Path | None, typer.Option("--reanudar", help="Ruta de un video.")] = None,
    titulo: Annotated[str | None, typer.Option("--titulo")] = None,
    contexto: Annotated[str | None, typer.Option("--contexto")] = None,
    ejecucion: Annotated[str | None, typer.Option("--ejecucion")] = None,
    sin_video: Annotated[bool, typer.Option("--sin-video", help="No ensamblar el MP4.")] = False,
    musica: Annotated[
        str | None, typer.Option("--musica", help="ninguna, propia o lyria.")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Crea el proyecto desde una idea y avanza hasta READY_FOR_EDIT o un bloqueo."""
    with user_errors():
        defaults = load_defaults()
        registry = AgentRegistry(system_root())
        engine = WorkflowEngine(registry)
        runner = AutomationRunner(
            engine,
            lambda mode: executor_for(
                "simulado" if mode == "simulada" else "configurado", registry
            ),
        )
        payload = None
        if reanudar is not None:
            state = engine.store.load(reanudar)
            root = state.root
            execution = state.automation.execution if state.automation else defaults.execution
            payload = pending_idea(state)
        else:
            execution = ejecucion or defaults.execution
            entry = read_idea(idea, archivo, contexto or defaults.audience_context)
            title = titulo or " ".join(entry.ideas[0].split())[:70]

            def pin(state):
                profile = build_profile(state, registry, Settings.load(system_root()))
                ensure_profile(state, profile, engine.store)

            root, payload = start_project(
                engine,
                defaults,
                entry,
                title,
                pin_profile=pin if execution == "real" else None,
                music=musica,
            )
        music_mode = music_choice(engine.store, root, musica, defaults.music)
        state = run_until_done(runner, root, execution, defaults.max_actions, payload)
        video = music_video = None
        notes = []
        if state.stage.value == "READY_FOR_EDIT" and not sin_video:
            # El video base no usa APIs; la música se añade después de la entrega y aparte.
            state, base, music, notes = assemble_video(
                state.root,
                music_mode,
                library=defaults.audio_library,
                profile=defaults.channel_profile,
            )
            video = str(state.root / base.output_path)
            music_video = str(state.root / music.output_path) if music else None
        summary = {
            "ruta": str(state.root),
            "video": video,
            "video_con_musica": music_video,
            "avisos": "; ".join(notes) or None,
            "etapa": state.stage.value,
            "estado": state.automation.status,
            "bloqueo": state.automation.block.code if state.automation.block else None,
            "mensaje": state.automation.block.safe_message if state.automation.block else None,
            "diagnostico": state.automation.block.diagnostic if state.automation.block else None,
            "reanudar": f"produccion producir --reanudar '{state.root}'",
        }
        typer.echo(
            json.dumps(summary, ensure_ascii=False, indent=2)
            if as_json
            else "\n".join(f"{key}: {value}" for key, value in summary.items() if value)
        )
        if state.automation.status == "blocked":
            raise typer.Exit(EXIT_BLOCKED)

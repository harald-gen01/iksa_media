"""Video base ensamblado localmente; solo la música generada consume un proveedor."""

from typing import Annotated

import typer

from produccion.config import Settings, system_root
from produccion.integrations.lyria import LyriaMusic
from produccion.integrations.video_render import VideoRenderer
from produccion.orchestration.idea_production import CONFIG, load_defaults
from produccion.orchestration.music_choice import music_choice
from produccion.orchestration.music_coordination import commission_tracks
from produccion.orchestration.postproduction import (
    commission_base,
    commission_mix,
    unmixed_tracks,
)
from produccion.project_cli import RootOption, user_errors
from produccion.storage.project_store import ProjectStore

video_app = typer.Typer(no_args_is_help=True, help="Ensamblar el video con narración y visuales.")
MODES = ("ninguna", "propia", "lyria")


def local_defaults():
    """(modo de música, biblioteca) de la configuración local, si existe."""
    if not (system_root() / CONFIG).exists():
        return "ninguna", None
    defaults = load_defaults()
    return defaults.music, defaults.audio_library


def assemble_video(root, music="ninguna", generator=None, library=None):
    """Orquesta la postproducción: video base, música según el modo y mezcla.

    Devuelve (estado, base, mezcla o None, avisos). «ninguna» solo entrega el base;
    «propia» mezcla las pistas colocadas; «lyria» encarga antes las que falten. El
    orquestador pide cada cosa al coordinador de su departamento, que no se llaman
    entre sí.
    """
    if music not in MODES:
        raise ValueError("La música debe ser «ninguna», «propia» o «lyria».")
    projects, renderer = ProjectStore(), VideoRenderer()
    state, base = commission_base(projects, renderer, root)
    notes = []
    if music == "ninguna":
        if unmixed_tracks(state, base):
            notes.append("Hay pistas en 07_musica; usa --musica propia para mezclarlas.")
        return state, base, None, notes
    if music == "lyria":
        simulated = bool(state.automation) and state.automation.execution != "real"
        if simulated and generator is None:
            notes.append("Ejecución simulada: no se genera música.")
        else:
            generator = generator or LyriaMusic(Settings.load(system_root()))
            state, _, missing, added = commission_tracks(
                projects, generator, renderer, state.root, library
            )
            notes += [f"{scene} quedó sin pista: {reason}" for scene, reason in missing.items()]
            if added:
                notes.append(f"Biblioteca de audio: {len(added)} pista(s) nueva(s).")
    state, mix = commission_mix(projects, renderer, state.root)
    return state, base, mix, notes


@video_app.command("ensamblar")
def assemble(
    ruta: RootOption,
    musica: Annotated[
        str | None, typer.Option("--musica", help="ninguna, propia o lyria.")
    ] = None,
) -> None:
    """Crea el MP4 con narración y visuales; con --musica mezcla o genera las pistas."""
    with user_errors():
        mode, library = local_defaults()
        mode = music_choice(ProjectStore(), ruta, musica, mode)
        state, base, music, notes = assemble_video(ruta, mode, library=library)
        typer.echo(f"Video base: {state.root / base.output_path}")
        typer.echo(f"Escenas: {len(base.scenes)} | cortes: {len(base.segments)}")
        if music:
            typer.echo(f"Video con música: {state.root / music.output_path}")
            if music.silent_scenes:
                typer.echo("Escenas sin pista: " + ", ".join(music.silent_scenes))
        for note in notes:
            typer.echo(note)

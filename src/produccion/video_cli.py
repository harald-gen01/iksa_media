"""Video base ensamblado localmente; solo la música generada consume un proveedor."""

from typing import Annotated

import typer

from produccion.agents.gemini_executor import GeminiExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.automation import AutomationFailure
from produccion.domain.youtube_brand import load_youtube_brand
from produccion.integrations.host_voice import HostVoice
from produccion.integrations.image_generation import OpenAIImages
from produccion.integrations.lyria import LyriaMusic
from produccion.integrations.video_render import VideoRenderer
from produccion.orchestration.idea_production import CONFIG, load_defaults
from produccion.orchestration.music_choice import music_choice
from produccion.orchestration.music_coordination import commission_tracks
from produccion.orchestration.postproduction import (
    commission_base,
    commission_cover,
    commission_frame,
    commission_mix,
    unmixed_tracks,
)
from produccion.project_cli import RootOption, user_errors
from produccion.storage.project_store import ProjectStore

video_app = typer.Typer(no_args_is_help=True, help="Ensamblar el video con narración y visuales.")
MODES = ("ninguna", "propia", "lyria")


def local_defaults():
    """(modo de música, biblioteca, perfil del canal) de la configuración local, si existe."""
    if not (system_root() / CONFIG).exists():
        return "ninguna", None, None
    defaults = load_defaults()
    return defaults.music, defaults.audio_library, defaults.channel_profile


def host_providers(brand, root):
    """Voz, imágenes y revisor reales de las piezas del conductor."""
    settings = Settings.load(system_root())
    registry = AgentRegistry(system_root())
    return (
        HostVoice(settings, brand.host_voice),
        OpenAIImages(settings),
        GeminiExecutor(registry, settings, project_root=root),
    )


def frame(projects, renderer, state, profile, host, music, notes):
    """Apertura, cierre y portada con el conductor; sin perfil o sin piezas devuelve None.

    Lo segundo y una portada pendiente se informan en `notes`.
    """
    if profile is None:
        return None
    simulated = bool(state.automation) and state.automation.execution != "real"
    if host is None and simulated:
        notes.append("Ejecución simulada: no se generan las piezas del conductor.")
        return None
    brand, hashes = load_youtube_brand(profile, state.channel_id)
    host = host or host_providers(brand, state.root)
    try:
        framed = commission_frame(projects, renderer, state.root, brand, hashes, host, music)
    except AutomationFailure as failure:
        block = failure.block
        notes.append(f"Apertura y cierre pendientes: {block.code}: {block.safe_message}")
        return None
    # La portada con el conductor no detiene la entrega de los videos.
    try:
        state, cover = commission_cover(projects, host[1], host[2], state.root, brand)
    except AutomationFailure as failure:
        block = failure.block
        notes.append(f"Portada para YouTube pendiente: {block.code}: {block.safe_message}")
        return framed
    except ValueError as error:
        notes.append(f"Portada para YouTube pendiente: {error}")
        return framed
    notes.append(f"Portada para YouTube: {state.root / cover}")
    return state, framed[1], framed[2]


def assemble_video(root, music="ninguna", generator=None, library=None, profile=None, host=None):
    """Orquesta la postproducción: contenido, música según el modo, mezcla y video completo.

    Devuelve (estado, base, con música o None, avisos). Con el perfil del canal, base y
    música son los videos completos de `video_final/`; sin él, solo el contenido.
    «ninguna» no lleva música; «propia» mezcla las pistas colocadas; «lyria» encarga
    antes las que falten. El orquestador pide cada cosa al coordinador de su
    departamento, que no se llaman entre sí. `host` sustituye voz, imágenes y revisor.
    """
    if music not in MODES:
        raise ValueError("La música debe ser «ninguna», «propia» o «lyria».")
    projects, renderer = ProjectStore(), VideoRenderer()
    state, base = commission_base(projects, renderer, root)
    notes, mix = [], None
    if music == "ninguna" and unmixed_tracks(state, base):
        notes.append("Hay pistas en 07_musica; usa --musica propia para mezclarlas.")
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
    if music != "ninguna":
        state, mix = commission_mix(projects, renderer, state.root)
    framed = frame(projects, renderer, state, profile, host, music != "ninguna", notes)
    if framed is None:
        return state, base, mix, notes
    return framed[0], framed[1], framed[2], notes


@video_app.command("ensamblar")
def assemble(
    ruta: RootOption,
    musica: Annotated[
        str | None, typer.Option("--musica", help="ninguna, propia o lyria.")
    ] = None,
) -> None:
    """Crea el MP4 con narración y visuales; con --musica mezcla o genera las pistas."""
    with user_errors():
        mode, library, profile = local_defaults()
        mode = music_choice(ProjectStore(), ruta, musica, mode)
        state, base, music, notes = assemble_video(ruta, mode, library=library, profile=profile)
        typer.echo(f"Video base: {state.root / base.output_path}")
        if music:
            typer.echo(f"Video con música: {state.root / music.output_path}")
        for note in notes:
            typer.echo(note)

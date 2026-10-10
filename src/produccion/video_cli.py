"""Video base ensamblado localmente; no llama a modelos ni consume APIs."""

import typer

from produccion.integrations.video_render import VideoRenderer
from produccion.orchestration.video_assembly import VideoAssembler
from produccion.orchestration.video_music import mix_music
from produccion.project_cli import RootOption, user_errors
from produccion.storage.project_store import ProjectStore

video_app = typer.Typer(no_args_is_help=True, help="Ensamblar el video con narración y visuales.")


def assemble_video(root):
    """Ensambla el video base y, si hay pistas colocadas, la versión con música."""
    projects, renderer = ProjectStore(), VideoRenderer()
    state, base = VideoAssembler(projects, renderer).assemble(root)
    state, music = mix_music(projects, renderer, state.root)
    return state, base, music


@video_app.command("ensamblar")
def assemble(ruta: RootOption) -> None:
    """Crea el MP4 con narración, visuales y marcas de escena; mezcla la música disponible."""
    with user_errors():
        state, base, music = assemble_video(ruta)
        typer.echo(f"Video base: {state.root / base.output_path}")
        typer.echo(f"Escenas: {len(base.scenes)} | cortes: {len(base.segments)}")
        if music:
            typer.echo(f"Video con música: {state.root / music.output_path}")
            if music.silent_scenes:
                typer.echo("Escenas sin pista: " + ", ".join(music.silent_scenes))
        else:
            typer.echo("Sin pistas en 07_musica; consulta la guía de escenas en video_final/.")

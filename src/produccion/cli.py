"""Interfaz local de producción."""

import typer

from produccion.agent_cli import agents_app
from produccion.audio_cli import audio_app
from produccion.automation_cli import flow_app
from produccion.config import system_root
from produccion.consumption_cli import consumption_app
from produccion.control_cli import control_app, delivery_app
from produccion.cut_cli import cuts_app
from produccion.doctor import diagnose
from produccion.execution_profile_cli import profiles_app
from produccion.hito7_cli import human_app, music_app, youtube_app
from produccion.produce_cli import configure, produce
from produccion.project_cli import channels, projects
from produccion.rama_cli import branch
from produccion.source_cli import sources_app
from produccion.video_cli import video_app
from produccion.visual_cli import visual_app
from produccion.workflow_cli import approvals_app, execute_workflow

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)
app.add_typer(projects, name="proyecto")
app.add_typer(sources_app, name="fuentes")
app.add_typer(profiles_app, name="perfil-ejecucion")
app.add_typer(channels, name="canal")
app.add_typer(agents_app, name="agente")
app.add_typer(approvals_app, name="aprobar")
app.add_typer(cuts_app, name="cortes")
app.add_typer(audio_app, name="audio")
app.add_typer(flow_app, name="flujo")
app.add_typer(consumption_app, name="consumo")
app.add_typer(visual_app, name="visual")
app.add_typer(video_app, name="video")
app.add_typer(human_app, name="humano")
app.add_typer(music_app, name="musica")
app.add_typer(youtube_app, name="youtube")
app.add_typer(control_app, name="control")
app.add_typer(delivery_app, name="entrega")
app.command("ejecutar")(execute_workflow)
app.command("configurar")(configure)
app.command("producir")(produce)
app.command("rama")(branch)


@app.callback()
def main() -> None:
    """Motor de producción local."""


@app.command()
def doctor() -> None:
    """Revisa el ambiente y la configuración sin consumir servicios externos."""
    checks = diagnose(system_root())
    for check in checks:
        typer.echo(f"{check.status} | {check.name} | {check.detail}")
    raise typer.Exit(code=int(any(check.status == "error" for check in checks)))

"""Comandos locales de segmentación del guion aprobado."""

import json
from pathlib import Path
from typing import Annotated

import typer

from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.cuts import ActBoundary
from produccion.domain.layout import absolute_root
from produccion.orchestration.audio import AudioCoordinator
from produccion.project_cli import RootOption, show, user_errors

cuts_app = typer.Typer(no_args_is_help=True)


@cuts_app.command("crear")
def create_cuts(
    ruta: RootOption,
    palabras: Annotated[int, typer.Option("--palabras", min=1, max=200)] = 48,
    actos: Annotated[
        Path | None, typer.Option("--actos", help="JSON de fronteras de actos.")
    ] = None,
):
    """Crea los TXT y el manifiesto compartido por Audio y Visual."""
    with user_errors():
        boundaries = []
        if actos:
            boundaries = [
                ActBoundary.model_validate(a)
                for a in json.loads(absolute_root(actos).read_text(encoding="utf-8"))
            ]
        coordinator = AudioCoordinator(AgentRegistry(system_root()))
        state = coordinator.cut(ruta, target_words=palabras, acts=boundaries)
        show(state)
        typer.echo(f"Cortes: {len(state.cut_ids)} | {state.artifacts[state.active_cuts_id].path}")

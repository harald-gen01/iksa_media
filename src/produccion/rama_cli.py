"""Comando de las ramas por plataforma: del video entregado a su propio READY_FOR_EDIT."""

from pathlib import Path
from typing import Annotated

import typer

from produccion.produce_cli import EXIT_BLOCKED
from produccion.project_cli import RootOption, user_errors
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.ejecutor_openai import BranchCallError
from produccion.ramas.estado import branch_root
from produccion.ramas.flujo import run_branch

RESOURCES = ("openai_calls", "gemini_calls", "images", "elevenlabs_characters")


def branch(
    plataforma: Annotated[str, typer.Argument(help="Plataforma de la rama, p. ej. facebook.")],
    ruta: RootOption,
    perfil: Annotated[Path, typer.Option("--perfil", help="Perfil JSON del canal.")],
    youtube: Annotated[
        str | None, typer.Option("--youtube", help="Link del video completo para el post.")
    ] = None,
) -> None:
    """Produce los shorts de la rama y su paquete de publicación; reanuda sin pagar doble."""
    with user_errors():
        try:
            inventory, state = run_branch(ruta, plataforma, perfil, youtube)
        except (BranchBlocked, BranchCallError) as error:
            typer.echo(f"bloqueo | {error}", err=True)
            command = f"produccion rama {plataforma} --ruta '{ruta}' --perfil '{perfil}'"
            typer.echo(f"reanudar: {command}", err=True)
            raise typer.Exit(EXIT_BLOCKED) from None
        folder = branch_root(ruta, plataforma) / "READY_FOR_EDIT"
        typer.echo(f"entrega: {folder}")
        for item in inventory["shorts"]:
            warning = f" | aviso: {item['warning']}" if item["warning"] else ""
            typer.echo(f"{item['short']}: {item['duration_seconds']:.1f} s{warning}")
        typer.echo(f"link: {inventory['youtube_url'] or 'sin link'}")
        limits = state.policies[-1].limits
        for resource in RESOURCES:
            spent = state.ledger.spent(resource)
            typer.echo(f"consumo {resource}: {spent}/{getattr(limits, resource)}")

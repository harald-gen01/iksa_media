"""Registro explícito de presupuesto y resolución de consumo incierto."""

import json
from enum import Enum
from pathlib import Path
from typing import Annotated

import typer

from produccion.orchestration.consumption_policy import register_policy
from produccion.orchestration.consumption_resolution import resolve_consumption
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.consumption_documents import load_ledger, load_policy
from produccion.storage.project_store import ProjectStore

consumption_app = typer.Typer(no_args_is_help=True)


class Resolution(str, Enum):
    not_sent = "not_sent"
    consumed = "consumed"


@consumption_app.command("registrar")
def register(
    ruta: RootOption,
    archivo: Annotated[Path, typer.Option("--archivo")],
    por: Annotated[str, typer.Option("--por")],
    motivo: Annotated[str, typer.Option("--motivo")],
):
    """Registra límites autorizados en JSON; repetir límites idénticos no crea versión."""
    with user_errors():
        show(register_policy(ruta, json.loads(archivo.read_text()), por, motivo))


@consumption_app.command("estado")
def status(ruta: RootOption):
    """Muestra política, reservas y consumo acumulado sin contactar proveedores."""
    with user_errors():
        state = ProjectStore().load(ruta)
        policy, ledger = load_policy(state), load_ledger(state)
        typer.echo(policy.model_dump_json(indent=2) if policy else "Sin política registrada.")
        typer.echo(ledger.model_dump_json(indent=2))


@consumption_app.command("resolver")
def resolve(
    ruta: RootOption,
    intento: Annotated[str, typer.Option("--intento")],
    resultado: Annotated[Resolution, typer.Option("--resultado")],
    por: Annotated[str, typer.Option("--por")],
    evidencia: Annotated[str, typer.Option("--evidencia")],
):
    """Registra evidencia: not_sent libera reserva; consumed conserva su cargo."""
    with user_errors():
        show(resolve_consumption(ruta, intento, resultado.value, por, evidencia))

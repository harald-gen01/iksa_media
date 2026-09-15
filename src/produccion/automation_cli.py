"""Ejecución comercial reanudable y consulta del primer pendiente."""

import json
from enum import Enum
from pathlib import Path
from typing import Annotated

import typer

from produccion.agents.factory import executor_for
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.layout import contained_path
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.research_authorization import authorize_second_batch
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore

flow_app = typer.Typer(no_args_is_help=True)


class Execution(str, Enum):
    simulated = "simulada"
    real = "real"


@flow_app.command("automatico")
def automatic(
    ruta: RootOption,
    ejecucion: Annotated[Execution, typer.Option("--ejecucion")] = Execution.simulated,
    max_acciones: Annotated[int, typer.Option("--max-acciones", min=1, max=1000)] = 20,
    entrada: Annotated[Path | None, typer.Option("--entrada")] = None,
    reintentar_seguro: Annotated[bool, typer.Option("--reintentar-seguro")] = False,
):
    """Avanza hasta checkpoint, bloqueo o límite; conserva cada resultado recibido."""
    with user_errors():
        registry = AgentRegistry(system_root())
        runner = AutomationRunner(
            WorkflowEngine(registry),
            lambda mode: executor_for(
                "simulado" if mode == "simulada" else "configurado", registry
            ),
        )
        state = runner.run(
            ruta,
            execution=ejecucion.value,
            max_actions=max_acciones,
            initial_input=json.loads(entrada.read_text()) if entrada else None,
            retry=reintentar_seguro,
        )
        show(state)
        typer.echo(state.automation.model_dump_json(indent=2))
        if state.automation.status == "blocked":
            raise typer.Exit(1)


@flow_app.command("estado")
def status(ruta: RootOption):
    """Consulta el estado operativo sin avanzar ni consumir."""
    with user_errors():
        state = WorkflowEngine(AgentRegistry(system_root())).store.load(ruta)
        typer.echo(
            state.automation.model_dump_json(indent=2)
            if state.automation
            else "Sin ejecución automática."
        )


@flow_app.command("autorizar-segunda-investigacion")
def authorize_research(
    ruta: RootOption,
    por: Annotated[str, typer.Option("--por")],
    motivo: Annotated[str, typer.Option("--motivo")],
    confirmar: Annotated[bool, typer.Option("--confirmar")] = False,
):
    """Registra la única tanda adicional tras agotar el preflight de fuentes."""
    with user_errors():
        store = ProjectStore()
        state = store.load(ruta)
        if not confirmar:
            typer.echo("Repite con --confirmar para registrar la segunda y última tanda.")
            return
        with file_lock(contained_path(state.root, ".automation.lock")):
            state = authorize_second_batch(
                store, store.load(ruta), authorized_by=por, reason=motivo
            )
        show(state)

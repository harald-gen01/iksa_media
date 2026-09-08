import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.layout import absolute_root
from produccion.orchestration.engine import WorkflowEngine
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.project_store import ProjectStore

agents_app = typer.Typer(
    no_args_is_help=True, help="Consultar contratos y ejecutar agentes habilitados."
)


class ExecutorChoice(StrEnum):
    simulated = "simulado"
    openai = "openai"


@agents_app.command("listar")
def list_agents() -> None:
    """Muestra todo el catálogo y el hito de integración de cada rol."""
    with user_errors():
        for spec in AgentRegistry(system_root()).specs.values():
            status = (
                "integrado"
                if spec.agent_id
                in (
                    "idea_producer",
                    "research_producer",
                    "writer",
                    "validator",
                    "claim_auditor",
                    "script_cutter",
                    "audio_producer",
                    "visual_producer",
                    "visual_asset_producer",
                    "host_segments_writer",
                    "music_producer",
                    "packaging_producer",
                    "metadata_producer",
                    "production_validator",
                    "production_packager",
                )
                else (
                    "coordinación en código"
                    if spec.milestone == 4
                    or spec.agent_id in ("coordinador_audio", "coordinador_visual")
                    else f"pendiente Hito {spec.milestone}"
                )
            )
            typer.echo(
                f"{spec.agent_id} | {spec.input_type.__name__} -> "
                f"{spec.output_type.__name__} | {status}"
            )


@agents_app.command("contrato")
def agent_contract(agent_id: Annotated[str, typer.Option("--id")]) -> None:
    """Muestra JSON Schema de entrada/salida sin ejecutar el rol."""
    with user_errors():
        spec = AgentRegistry(system_root()).get(agent_id)
        typer.echo(
            json.dumps(
                {
                    "agent_id": spec.agent_id,
                    "contract_version": spec.contract_version,
                    "execution": spec.execution,
                    "instructions_path": spec.instructions_path,
                    "input_schema": spec.input_type.model_json_schema(),
                    "output_schema": spec.output_type.model_json_schema(),
                },
                ensure_ascii=False,
                indent=2,
            )
        )


@agents_app.command("acciones")
def available_actions(ruta: RootOption) -> None:
    """Consulta las acciones habilitadas sin avanzar el proyecto."""
    with user_errors():
        engine = WorkflowEngine(AgentRegistry(system_root()))
        state = ProjectStore().load(ruta)
        actions = engine.next_actions(state)
        typer.echo(json.dumps([a.model_dump(mode="json") for a in actions], indent=2))


@agents_app.command("corregir-auditoria")
def correct_rejected_audit(ruta: RootOption) -> None:
    """Reabre Writer desde una auditoría rechazada sin alterar artefactos históricos."""
    with user_errors():
        engine = WorkflowEngine(AgentRegistry(system_root()))
        state = engine.reopen_rejected_claim_audit(ruta)
        show(state)
        typer.echo("Auditoría entregada al Writer; guion y aprobación previos se conservan.")


@agents_app.command("incorporar-edicion")
def incorporate_script_edit(ruta: RootOption) -> None:
    """Versiona el TXT editado y conserva la validación que corresponda."""
    with user_errors():
        from produccion.orchestration.script_amendment import adopt_manual_script

        state = adopt_manual_script(ruta)
        show(state)
        typer.echo("Edición humana versionada; la versión previa fue restaurada.")


@agents_app.command("ejecutar")
def execute_agent(
    ruta: RootOption,
    agent_id: Annotated[str, typer.Option("--id")],
    entrada: Annotated[
        Path | None, typer.Option("--entrada", help="JSON inicial para Idea Producer.")
    ] = None,
    ejecutor: Annotated[ExecutorChoice, typer.Option("--ejecutor")] = ExecutorChoice.simulated,
    reintentar: Annotated[bool, typer.Option("--reintentar")] = False,
) -> None:
    """Ejecuta un rol. Elegir openai invoca la API con el modelo configurado."""
    with user_errors():
        payload = (
            json.loads(absolute_root(entrada).read_text(encoding="utf-8"))
            if entrada is not None
            else None
        )
        registry = AgentRegistry(system_root())
        if registry.get(agent_id).execution == "local":
            state = WorkflowEngine(registry).run(ruta, agent_id, payload, None)
            typer.echo("Ejecutor: local")
            show(state)
            return
        if ejecutor == ExecutorChoice.openai:
            from produccion.agents.openai_executor import OpenAIExecutor

            executor = OpenAIExecutor(registry, Settings.load(system_root()))
        else:
            executor = SimulatedExecutor(registry)
        state = WorkflowEngine(registry).run(ruta, agent_id, payload, executor, retry=reintentar)
        typer.echo(f"Ejecutor: {ejecutor.value}")
        show(state)
        typer.echo(
            "Resultado registrado. Consulta acciones o ejecuta hasta el siguiente checkpoint."
        )

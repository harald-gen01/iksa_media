from typing import Annotated

import typer

from produccion.agent_cli import ExecutorChoice
from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.layout import contained_path
from produccion.orchestration.engine import WorkflowEngine
from produccion.project_cli import RootOption, show, user_errors

approvals_app = typer.Typer(
    no_args_is_help=True, help="Registrar decisiones humanas sobre versiones."
)


def executor_for(choice: ExecutorChoice, registry: AgentRegistry):
    if choice == ExecutorChoice.openai:
        from produccion.agents.openai_executor import OpenAIExecutor

        return OpenAIExecutor(registry, Settings.load(system_root()))
    return SimulatedExecutor(registry)


def execute_workflow(
    ruta: RootOption,
    ejecutor: Annotated[ExecutorChoice, typer.Option("--ejecutor")] = ExecutorChoice.simulated,
    hasta_checkpoint: Annotated[
        bool,
        typer.Option(
            "--hasta-checkpoint", help="Compatibilidad: el flujo siempre respeta ambos checkpoints."
        ),
    ] = False,
) -> None:
    """Continúa Investigación/Editorial hasta aprobación humana o producción."""
    with user_errors():
        registry = AgentRegistry(system_root())
        engine = WorkflowEngine(registry)
        current = engine.store.load(ruta)
        executor = None if current.stage.value == "PRODUCTION" else executor_for(ejecutor, registry)
        state = engine.advance(ruta, executor)
        show(state)
        if state.stage.name.startswith("AWAITING"):
            checkpoint = "brief" if state.stage.name == "AWAITING_BRIEF_APPROVAL" else "guion"
            key = engine.approval_target(state, checkpoint)
            artifact = state.artifacts[key]
            typer.echo(f"Revisar: {state.root / state.artifacts[key + '_lectura'].path}")
            typer.echo(
                f"Aprobación pendiente: {checkpoint}, versión {artifact.version}, "
                f"SHA-256 {artifact.sha256}"
            )
        elif state.stage.value == "PRODUCTION":
            if not state.active_claim_audit_id:
                typer.echo(
                    "Auditoría factual pendiente: agente ejecutar --id claim_auditor "
                    "--ejecutor simulado|openai."
                )
            if any(a.kind == "audio" and a.status == "pending" for a in state.artifacts.values()):
                typer.echo("Cortes preparados. Continúa con audio generar --ruta RUTA.")
            else:
                typer.echo("Audio terminado. Consulta visual estado --ruta RUTA.")
            if not state.active_visual_plan_id:
                typer.echo(
                    "Visual disponible: visual planificar --ruta RUTA --ejecutor simulado|openai."
                )
            elif not state.active_visual_assets_id:
                typer.echo("Plan visual listo: visual preparar --ruta RUTA.")
            if not state.active_host_segments_id:
                typer.echo("Contenido humano disponible: humano generar --ruta RUTA.")
            if not state.active_music_id:
                typer.echo("Guía musical disponible: musica generar --ruta RUTA.")
            if not state.active_packaging_id:
                typer.echo("Empaque disponible: youtube empaque --ruta RUTA.")
            elif not state.active_metadata_id:
                typer.echo("Metadatos disponibles: youtube metadatos --ruta RUTA.")


def approve(checkpoint, ruta, version, sha256, por, confirmar=False):
    with user_errors():
        engine = WorkflowEngine(AgentRegistry(system_root()))
        state, issues = engine.store.verify(ruta)
        if issues:
            raise ValueError("Hay archivos faltantes o modificados.")
        key = engine.approval_target(state, checkpoint)
        artifact = state.artifacts[key]
        if (artifact.version, artifact.sha256) != (version, sha256):
            raise ValueError("La versión o hash indicados ya no son los vigentes.")
        typer.echo(f"{checkpoint}: versión {version} | SHA-256 {sha256}")
        typer.echo(contained_path(state.root, state.artifacts[key + "_lectura"].path).read_text())
        if checkpoint == "guion":
            diagnosis = state.artifacts[state.active_diagnosis_id + "_lectura"]
            typer.echo(contained_path(state.root, diagnosis.path).read_text())
        if not confirmar and not typer.confirm(
            "¿Apruebas esta versión para continuar?", default=False
        ):
            typer.echo("Sin aprobación; el proyecto conserva su estado.")
            return
        saved = engine.record_approval(ruta, checkpoint, version, sha256, por, state.revision)
        show(saved)


VersionOption = Annotated[int, typer.Option("--version", min=1)]
HashOption = Annotated[str, typer.Option("--sha256")]
ActorOption = Annotated[str, typer.Option("--por", help="Nombre de quien registra la decisión.")]
ConfirmOption = Annotated[
    bool,
    typer.Option("--confirmar", help="Registra una aprobación humana ya expresada."),
]


@approvals_app.command("brief")
def approve_brief(
    ruta: RootOption,
    version: VersionOption,
    sha256: HashOption,
    por: ActorOption = "usuario",
    confirmar: ConfirmOption = False,
) -> None:
    """Aprueba el brief vigente y abre un ciclo editorial de hasta tres pasadas."""
    approve("brief", ruta, version, sha256, por, confirmar)


@approvals_app.command("guion")
def approve_script(
    ruta: RootOption,
    version: VersionOption,
    sha256: HashOption,
    por: ActorOption = "usuario",
    confirmar: ConfirmOption = False,
) -> None:
    """Aprueba el guion revisado y autoriza su paso a producción."""
    approve("guion", ruta, version, sha256, por, confirmar)

"""Comandos locales de Control y Entrega."""

import typer

from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator
from produccion.project_cli import RootOption, show, user_errors

control_app = typer.Typer(no_args_is_help=True, help="Diagnóstico final determinista.")
delivery_app = typer.Typer(no_args_is_help=True, help="Paquete verificado para iMovie.")


@control_app.command("validar")
def validate_production(ruta: RootOption) -> None:
    """Comprueba contratos y archivos; no corrige ni fabrica pendientes."""
    with user_errors():
        state, report = ControlCoordinator().validate(ruta)
        typer.echo(f"Veredicto: {report.verdict}")
        for problem in report.issues:
            typer.echo(
                f"{problem.severity} | {problem.problem} → {problem.artifact_id} → "
                f"{problem.responsible_agent} → {problem.acceptance}"
            )
        typer.echo(f"Pendientes humanos no bloqueantes: {len(report.pending_human)}")
        if report.verdict == "READY_FOR_EDIT":
            artifact = state.artifacts[state.active_validation_id]
            typer.echo(f"Diagnóstico: {state.root / artifact.path}")
        raise typer.Exit(0 if report.verdict == "READY_FOR_EDIT" else 1)


@delivery_app.command("preparar")
def prepare_delivery(ruta: RootOption) -> None:
    """Copia versiones vigentes y publica READY_FOR_EDIT por renombrado."""
    with user_errors():
        state, manifest = DeliveryCoordinator().package(ruta)
        show(state)
        typer.echo(
            f"READY_FOR_EDIT: {state.root / 'READY_FOR_EDIT'} | "
            f"{len(manifest.files)} archivos | "
            f"{len(manifest.pending_human)} pendientes humanos"
        )

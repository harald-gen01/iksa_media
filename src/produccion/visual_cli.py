"""Planificación explícita y registro local de recursos, sin generación de imágenes."""

from pathlib import Path
from typing import Annotated

import typer

from produccion.agent_cli import ExecutorChoice
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.layout import absolute_root
from produccion.domain.visual_assets import VisualReceipt, VisualReview
from produccion.evidence_render import EvidenceComposition, compose_evidence
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.renderer_refresh import refresh_renderers
from produccion.orchestration.visual import VisualCoordinator
from produccion.orchestration.visual_review import VisualReviewCoordinator
from produccion.pdf_render import render_pdf_page
from produccion.project_cli import RootOption, show, user_errors
from produccion.visual_diagram import DiagramSpec, render_diagram
from produccion.visual_render import BarComparison, render_bar_comparison
from produccion.workflow_cli import executor_for

visual_app = typer.Typer(no_args_is_help=True, help="Plan visual, pendientes y procedencia.")


@visual_app.command("planificar")
def plan_visual(
    ruta: RootOption,
    ejecutor: Annotated[ExecutorChoice, typer.Option("--ejecutor")] = ExecutorChoice.simulated,
    reintentar: Annotated[bool, typer.Option("--reintentar")] = False,
) -> None:
    """Diseña y valida cobertura; openai consume el modelo del plan, no genera imágenes."""
    with user_errors():
        registry = AgentRegistry(system_root())
        state = WorkflowEngine(registry).run(
            ruta, "visual_producer", None, executor_for(ejecutor, registry), retry=reintentar
        )
        show(state)
        typer.echo("Plan aceptado por contrato; imágenes aún no producidas. Usa visual preparar.")


@visual_app.command("preparar")
def prepare_visual(ruta: RootOption) -> None:
    """Prepara rutas narrativas, determinísticas y documentales; no produce imágenes."""
    with user_errors():
        department = VisualCoordinator(AgentRegistry(system_root()))
        show(department.prepare(ruta))
        typer.echo(department.report(ruta).model_dump_json(indent=2))


@visual_app.command("refrescar-renderers")
def refresh_visual_renderers(ruta: RootOption) -> None:
    """Versiona recursos locales cuando cambia su renderer determinístico."""
    with user_errors():
        department = VisualCoordinator(AgentRegistry(system_root()))
        show(refresh_renderers(department, ruta))


@visual_app.command("estado")
def visual_status(ruta: RootOption) -> None:
    """Consulta cobertura, recursos y pendientes; no modifica archivos."""
    with user_errors():
        report = VisualCoordinator(AgentRegistry(system_root())).report(ruta)
        typer.echo(report.model_dump_json(indent=2))


@visual_app.command("registrar")
def register_visual(
    ruta: RootOption,
    recibo: Annotated[
        Path, typer.Option("--recibo", help="JSON de procedencia y SHA-256 revisado.")
    ],
) -> None:
    """Registra un archivo existente con nombre exacto bajo 06_visuales; no lo aprueba."""
    with user_errors():
        receipt = VisualReceipt.model_validate_json(absolute_root(recibo).read_bytes())
        state = VisualCoordinator(AgentRegistry(system_root())).register(ruta, receipt)
        show(state)
        typer.echo("Recurso recibido y hash registrado. Calidad y fidelidad aún no verificadas.")


@visual_app.command("verificar")
def verify_visual(
    ruta: RootOption,
    revision: Annotated[
        Path, typer.Option("--revision", help="JSON de revisión semántica independiente.")
    ],
) -> None:
    """Registra fidelidad visual revisada contra plan, fuente y hash exactos."""
    with user_errors():
        review = VisualReview.model_validate_json(absolute_root(revision).read_bytes())
        registry = AgentRegistry(system_root())
        state = VisualReviewCoordinator(registry).register(ruta, review)
        show(state)
        typer.echo(f"Revisión {review.verdict}: {review.visual_id}.")


@visual_app.command("renderizar-barras")
def render_bars(
    especificacion: Annotated[Path, typer.Option("--especificacion")],
    salida: Annotated[Path, typer.Option("--salida")],
) -> None:
    """Construye una comparación explicativa 16:9 sin generación de imagen."""
    with user_errors():
        spec = BarComparison.model_validate_json(absolute_root(especificacion).read_bytes())
        result = render_bar_comparison(spec, absolute_root(salida))
        typer.echo(f"Render determinístico: {result}")


@visual_app.command("renderizar-diagrama")
def render_editorial_diagram(
    especificacion: Annotated[Path, typer.Option("--especificacion")],
    salida: Annotated[Path, typer.Option("--salida")],
) -> None:
    """Construye tarjetas, líneas, redes o superposiciones sin modelo generativo."""
    with user_errors():
        spec = DiagramSpec.model_validate_json(absolute_root(especificacion).read_bytes())
        result = render_diagram(spec, absolute_root(salida))
        typer.echo(f"Render determinístico: {result}")


@visual_app.command("componer-evidencia")
def compose_source_evidence(
    fuente: Annotated[Path, typer.Option("--fuente")],
    especificacion: Annotated[Path, typer.Option("--especificacion")],
    salida: Annotated[Path, typer.Option("--salida")],
) -> None:
    """Recorta y rotula una captura real sin generación de contenido."""
    with user_errors():
        spec = EvidenceComposition.model_validate_json(
            absolute_root(especificacion).read_bytes()
        )
        result = compose_evidence(absolute_root(fuente), spec, absolute_root(salida))
        typer.echo(f"Evidencia compuesta: {result}")


@visual_app.command("renderizar-pagina-pdf")
def render_source_pdf_page(
    fuente: Annotated[Path, typer.Option("--fuente")],
    pagina: Annotated[int, typer.Option("--pagina", min=1)],
    salida: Annotated[Path, typer.Option("--salida")],
) -> None:
    """Convierte una página documental exacta en PNG sin recrear su contenido."""
    with user_errors():
        result = render_pdf_page(absolute_root(fuente), pagina, absolute_root(salida))
        typer.echo(f"Página PDF renderizada: {result}")

"""Comandos explícitos del Hito 7; ninguno publica, descarga o genera video."""

from pathlib import Path
from typing import Annotated

import typer

from produccion.agent_cli import ExecutorChoice
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.contribution import ContributionReceipt
from produccion.domain.layout import absolute_root
from produccion.orchestration.engine import WorkflowEngine
from produccion.orchestration.packaging_revision import revise_thumbnail_text, revise_title
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.contribution_store import ContributionStore
from produccion.storage.hito7_store import specification
from produccion.storage.thumbnail_review_store import ThumbnailReviewStore
from produccion.workflow_cli import executor_for

human_app = typer.Typer(no_args_is_help=True, help="Textos exactos para conductor y GeminiFlow.")
music_app = typer.Typer(no_args_is_help=True, help="Guía para buscar música; no descarga pistas.")
youtube_app = typer.Typer(no_args_is_help=True, help="Empaque y metadatos; no publica videos.")


def execute(role, root, choice, retry):
    registry = AgentRegistry(system_root())
    state = WorkflowEngine(registry).run(
        root, role, None, executor_for(choice, registry), retry=retry
    )
    show(state)
    active = specification(role)[3]
    key = getattr(state, active)
    typer.echo(f"Revisar: {state.root / state.artifacts[key + '_lectura'].path}")
    return state


ExecutorOption = Annotated[ExecutorChoice, typer.Option("--ejecutor")]
RetryOption = Annotated[bool, typer.Option("--reintentar")]
ReceiptOption = Annotated[Path, typer.Option("--recibo")]


def register(root, receipt_path, kind):
    receipt = ContributionReceipt.model_validate_json(absolute_root(receipt_path).read_bytes())
    state = ContributionStore().register(root, receipt, expected_kind=kind)
    show(state)
    typer.echo("Archivo y procedencia recibidos; falta verificación de Control y Entrega.")


@human_app.command("generar")
def generate_human(
    ruta: RootOption,
    ejecutor: ExecutorOption = ExecutorChoice.simulated,
    reintentar: RetryOption = False,
) -> None:
    """Crea textos y dirección; los MP4 de GeminiFlow quedan pendientes."""
    with user_errors():
        execute("host_segments_writer", ruta, ejecutor, reintentar)
        typer.echo("Textos listos; no se generó ni se marcó terminado ningún video.")


@human_app.command("registrar")
def register_human(ruta: RootOption, recibo: ReceiptOption) -> None:
    """Recibe un MP4 ya generado o grabado; no llama a GeminiFlow."""
    with user_errors():
        register(ruta, recibo, "host_video")


@music_app.command("generar")
def generate_music(
    ruta: RootOption,
    ejecutor: ExecutorOption = ExecutorChoice.simulated,
    reintentar: RetryOption = False,
) -> None:
    """Crea una guía por escena y tabla vacía para elección humana."""
    with user_errors():
        execute("music_producer", ruta, ejecutor, reintentar)
        typer.echo("Guía lista; no se buscó, eligió ni descargó ninguna pista.")


@music_app.command("registrar")
def register_music(ruta: RootOption, recibo: ReceiptOption) -> None:
    """Recibe una pista elegida con enlace y atribución; no la descarga."""
    with user_errors():
        register(ruta, recibo, "music_track")


@youtube_app.command("empaque")
def generate_packaging(
    ruta: RootOption,
    ejecutor: ExecutorOption = ExecutorChoice.simulated,
    reintentar: RetryOption = False,
) -> None:
    """Propone pares de título y miniatura; la imagen queda pendiente."""
    with user_errors():
        execute("packaging_producer", ruta, ejecutor, reintentar)
        typer.echo("Propuestas listas; el usuario conserva la elección final.")


@youtube_app.command("revisar-texto-miniatura")
def revise_thumbnail(
    ruta: RootOption,
    texto: Annotated[str, typer.Option("--texto")],
) -> None:
    """Versiona una corrección humana del texto principal; no edita el PNG."""
    with user_errors():
        state = revise_thumbnail_text(ruta, texto)
        show(state)
        typer.echo("Texto versionado; producir el PNG correspondiente por separado.")


@youtube_app.command("revisar-titulo")
def revise_video_title(ruta: RootOption, titulo: Annotated[str, typer.Option("--titulo")]) -> None:
    """Versiona el título elegido por el usuario; conserva el fondo de la miniatura."""
    with user_errors():
        show(revise_title(ruta, titulo))


@youtube_app.command("metadatos")
def generate_metadata(
    ruta: RootOption,
    ejecutor: ExecutorOption = ExecutorChoice.simulated,
    reintentar: RetryOption = False,
) -> None:
    """Prepara descripción y clasificación; sin tiempos no crea capítulos."""
    with user_errors():
        execute("metadata_producer", ruta, ejecutor, reintentar)
        typer.echo("Metadatos listos; no se publicó ni programó nada en YouTube.")


@youtube_app.command("registrar-miniatura")
def register_thumbnail(ruta: RootOption, recibo: ReceiptOption) -> None:
    """Recibe la miniatura producida; no la selecciona ni publica."""
    with user_errors():
        register(ruta, recibo, "youtube_thumbnail")


@youtube_app.command("aprobar-miniatura")
def approve_thumbnail(
    ruta: RootOption,
    confirmar: Annotated[bool, typer.Option("--confirmar")] = False,
) -> None:
    """Registra revisión humana; no crea un checkpoint editorial adicional."""
    with user_errors():
        if not confirmar:
            raise ValueError("La aprobación exige --confirmar.")
        state = ThumbnailReviewStore().approve(ruta)
        show(state)
        typer.echo("Miniatura vigente aprobada por el usuario y ligada a su hash.")

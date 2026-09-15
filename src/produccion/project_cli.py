from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from produccion.config import Settings, system_root
from produccion.default_consumption import ensure_canonical_policy
from produccion.domain.layout import absolute_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.domain.workflow_mode import WorkflowMode
from produccion.storage.channel_store import ChannelStore
from produccion.storage.project_store import JOURNAL, MANIFEST, ProjectStore

projects = typer.Typer(no_args_is_help=True, help="Crear, consultar y verificar videos.")
channels = typer.Typer(no_args_is_help=True, help="Perfiles de canal independientes del sistema.")
RootOption = Annotated[Path, typer.Option("--ruta", help="Ruta absoluta del video.")]
FileOption = Annotated[Path, typer.Option("--archivo", help="Ruta absoluta del perfil JSON.")]


@contextmanager
def user_errors():
    try:
        yield
    except ValidationError as error:
        fields = ", ".join(".".join(map(str, e["loc"])) or "documento" for e in error.errors())
        typer.echo(f"error | Datos inválidos: {fields}. Revisa el esquema del archivo.", err=True)
        raise typer.Exit(1) from None
    except OSError:
        typer.echo("error | No se pudo acceder a los archivos; revisa ruta y permisos.", err=True)
        raise typer.Exit(1) from None
    except ValueError as error:
        typer.echo(f"error | {error}", err=True)
        raise typer.Exit(1) from None


def show(state: ProjectState, as_json: bool = False) -> None:
    if as_json:
        typer.echo(state.model_dump_json(indent=2))
        return
    typer.echo(f"Proyecto: {state.title}\nID: {state.project_id}\nRuta: {state.root}")
    typer.echo(
        f"Canal: {state.channel_profile.name} | {state.channel_id} "
        f"| perfil v{state.channel_profile.version}"
    )
    typer.echo(f"Etapa: {state.stage} | Revisión: {state.revision} | Modo: {state.workflow_mode}")
    typer.echo(
        f"Brief: v{state.brief_version} | Guion: v{state.script_version} "
        f"| Ciclo: {state.editorial_cycle} | Pasadas: {state.validator_round}/3"
    )
    if state.last_verdict:
        typer.echo(f"Veredicto: {state.last_verdict}")
    typer.echo(f"Artefactos: {len(state.artifacts)} | Aprobaciones: {len(state.approvals)}")
    for pending in state.pending:
        typer.echo(f"Pendiente: {pending}")


@projects.command("crear")
def create_project(
    ruta: RootOption,
    titulo: Annotated[str, typer.Option("--titulo")],
    perfil: Annotated[Path | None, typer.Option("--perfil", help="Perfil JSON del canal.")] = None,
    permitir_no_vacia: Annotated[bool, typer.Option("--permitir-no-vacia")] = False,
    modo: Annotated[WorkflowMode, typer.Option("--modo")] = WorkflowMode.SUPERVISED,
) -> None:
    """Inicializa carpetas y manifiesto; conserva un proyecto que ya exista."""
    with user_errors():
        root = absolute_root(ruta)
        store = ProjectStore()
        if (root / MANIFEST).exists() or (root / JOURNAL).exists():
            state = store.load(root)
            typer.echo("Proyecto existente; se conservan su título, perfil y estado.")
        else:
            if perfil is None:
                raise ValueError("Para un video nuevo indica --perfil con un perfil de canal.")
            channel = ChannelStore().load(perfil)
            state = store.create(
                ProjectState(
                    title=titulo,
                    root=root,
                    channel_id=channel.channel_id,
                    channel_profile=channel,
                    workflow_mode=modo,
                ),
                allow_nonempty=permitir_no_vacia,
            )
        if state.workflow_mode == WorkflowMode.COMMERCIAL:
            state = ensure_canonical_policy(root, store=store)
        show(state)


@projects.command("estado")
def project_status(
    ruta: RootOption,
    as_json: Annotated[
        bool, typer.Option("--json", help="Imprimir el manifiesto validado.")
    ] = False,
) -> None:
    """Lee el estado persistente sin modificar archivos."""
    with user_errors():
        show(ProjectStore().load(ruta), as_json)


@projects.command("verificar")
def verify_project(ruta: RootOption) -> None:
    """Comprueba esquema, bitácora, carpetas y hashes de archivos registrados."""
    with user_errors():
        state, issues = ProjectStore().verify(ruta)
        for issue in issues:
            typer.echo(f"error | {issue}")
        pending = sum(a.status == "pending" for a in state.artifacts.values())
        typer.echo(f"Verificación: {len(issues)} errores | {pending} artefactos pendientes.")
        raise typer.Exit(1 if issues else 0)


@projects.command("recuperar")
def recover_project(ruta: RootOption) -> None:
    """Completa una actualización interrumpida sin duplicar revisiones ni eventos."""
    with user_errors():
        show(ProjectStore().recover(ruta))


@channels.command("crear")
def create_channel(
    archivo: FileOption,
    nombre: Annotated[str | None, typer.Option("--nombre")] = None,
    idioma: Annotated[str, typer.Option("--idioma")] = "es-MX",
    tono: Annotated[str, typer.Option("--tono")] = "Narrativo, claro y natural",
    regla: Annotated[list[str] | None, typer.Option("--regla", help="Se puede repetir.")] = None,
) -> None:
    """Crea un perfil con ID estable; CHANNEL_NAME puede aportar el nombre."""
    with user_errors():
        name = nombre if nombre is not None else Settings.load(system_root()).channel_name
        if not name:
            raise ValueError("Indica --nombre o configura CHANNEL_NAME.")
        values = {"name": name, "language": idioma, "tone": tono}
        if regla is not None:
            values["editorial_rules"] = regla
        profile = ChannelStore().create(archivo, ChannelProfile.model_validate(values))
        typer.echo(profile.model_dump_json(indent=2))


@channels.command("renombrar")
def rename_channel(archivo: FileOption, nombre: Annotated[str, typer.Option("--nombre")]) -> None:
    """Incrementa la versión del perfil y conserva el ID y los videos existentes."""
    with user_errors():
        typer.echo(ChannelStore().rename(archivo, nombre).model_dump_json(indent=2))

"""Consulta y revisión explícita de perfiles fijados, sin llamadas a proveedores."""

from typing import Annotated

import typer

from produccion.agents.registry import AgentRegistry
from produccion.config import Settings, system_root
from produccion.domain.execution_profile import build_profile
from produccion.domain.layout import contained_path
from produccion.orchestration.profile_revision import affected_roles, invalidate_profile
from produccion.project_cli import RootOption, show, user_errors
from produccion.storage.execution_profiles import ensure_profile, load_profile, stage_profile
from produccion.storage.files import file_lock
from produccion.storage.project_store import ProjectStore

profiles_app = typer.Typer(no_args_is_help=True)


@profiles_app.command("estado")
def status(ruta: RootOption):
    with user_errors():
        profile = load_profile(ProjectStore().load(ruta))
        typer.echo(
            profile.model_dump_json(indent=2) if profile else "Sin perfil fijado (heredado)."
        )


@profiles_app.command("fijar")
def register(ruta: RootOption, simulado: bool = False):
    with user_errors():
        store = ProjectStore()
        state = store.load(ruta)
        with file_lock(contained_path(state.root, ".execution.lock")):
            state = store.load(ruta)
            profile = build_profile(
                state,
                AgentRegistry(system_root()),
                Settings.load(system_root()),
                simulated=simulado,
            )
            show(ensure_profile(state, profile, store))


@profiles_app.command("revisar")
def revise(
    ruta: RootOption,
    por: Annotated[str, typer.Option()],
    motivo: Annotated[str, typer.Option()],
    confirmar: bool = False,
):
    with user_errors():
        store = ProjectStore()
        state = store.load(ruta)
        with file_lock(contained_path(state.root, ".execution.lock")):
            state = store.load(ruta)
            previous = load_profile(state)
            if previous is None:
                raise ValueError("Primero fija un perfil de ejecución.")
            profile = build_profile(
                state,
                AgentRegistry(system_root()),
                Settings.load(system_root()),
                simulated=previous.execution == "simulated",
                actor=por,
                reason=motivo,
            )
            changed = affected_roles(previous, profile)
            if not changed:
                typer.echo("Sin cambios de configuración.")
                return
            typer.echo("Roles afectados: " + ", ".join(sorted(changed)))
            candidate = state.model_copy(deep=True)
            invalidate_profile(state, candidate, previous, profile)
            typer.echo("Etapa resultante: " + candidate.stage.value)
            if not confirmar:
                typer.echo("Repite con --confirmar para registrar esta revisión explícita.")
                return
            profile.version, profile.previous_id = previous.version + 1, state.execution_profile_id
            files = stage_profile(candidate, profile)
            show(store.save(candidate, state.revision, generated_files=files))

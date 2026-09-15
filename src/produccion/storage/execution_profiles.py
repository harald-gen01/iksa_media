"""Publicar y comprobar perfiles mediante la transacción del proyecto."""

import hashlib

from produccion.domain.execution_profile import ExecutionProfile
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord


def load_profile(state, files=None):
    if not state.execution_profile_id:
        return None
    ref = state.artifacts.get(state.execution_profile_id)
    if not ref or ref.kind != "execution_profile":
        raise ValueError("Perfil de ejecución sin artefacto.")
    raw = (files or {}).get(ref.path)
    data = raw.encode() if raw is not None else contained_path(state.root, ref.path).read_bytes()
    if hashlib.sha256(data).hexdigest() != ref.sha256:
        raise ValueError("Perfil de ejecución modificado.")
    profile = ExecutionProfile.model_validate_json(data)
    if profile.project_id != state.project_id or profile.version != ref.version:
        raise ValueError("Perfil de ejecución ajeno al proyecto o versión.")
    return profile


def stage_profile(state, profile):
    key = f"perfil_ejecucion_v{profile.version:03d}"
    path = f"10_manifiestos/{key}.json"
    content = profile.model_dump_json(indent=2) + "\n"
    state.artifacts[key] = ArtifactRecord(
        kind="execution_profile",
        path=path,
        version=profile.version,
        status="produced",
        producer="orchestrator_general",
        sha256=hashlib.sha256(content.encode()).hexdigest(),
    )
    state.execution_profile_id = key
    return {path: content}


def check_execution(state, provider, model, role, instruction_sha256):
    modes = {t.executor for t in state.tasks.values()} - {None, "local"}
    if provider != "local" and (
        (provider == "simulated" and modes - {"simulated"})
        or (provider != "simulated" and "simulated" in modes)
    ):
        raise ValueError("No se mezclan resultados simulados y reales en el mismo proyecto.")
    profile = load_profile(state)
    if not profile and provider == "gemini":
        raise ValueError("Gemini requiere un perfil fijado; usa --ejecutor configurado.")
    if profile:
        configured = profile.roles.get(role)
        if not configured or (
            configured.provider,
            configured.model,
            configured.instruction_sha256,
        ) != (provider, model, instruction_sha256):
            raise ValueError("El rol difiere del perfil de ejecución; requiere revisión explícita.")


def validate_profile_change(old, candidate, files):
    for key, ref in old.artifacts.items():
        if ref.kind == "execution_profile" and candidate.artifacts.get(key) != ref:
            raise ValueError("El historial de perfiles es inmutable.")
    profile = load_profile(candidate, files)
    previous = load_profile(old)
    if profile:
        for key, task in candidate.tasks.items():
            if task == old.tasks.get(key) or task.executor in (None, "local"):
                continue
            selected = profile.roles.get(task.agent_id)
            if not selected or (task.executor, task.model, task.instruction_sha256) != (
                selected.provider,
                selected.model,
                selected.instruction_sha256,
            ):
                raise ValueError("La tarea no corresponde al perfil de ejecución.")
    if previous and not profile:
        raise ValueError("No se puede eliminar el perfil de ejecución.")
    if old.execution_profile_id == candidate.execution_profile_id:
        return
    if profile is None:
        return
    if previous:
        if (profile.previous_id, profile.version, profile.execution) != (
            old.execution_profile_id,
            previous.version + 1,
            previous.execution,
        ):
            raise ValueError("Revisión de perfil inválida.")
        from produccion.orchestration.profile_revision import ROLE_FIELDS, invalidate_profile

        expected = old.model_copy(deep=True)
        invalidate_profile(old, expected, previous, profile)
        for field in {
            *ROLE_FIELDS.values(),
            "stage",
            "active_promotion_id",
            "cut_ids",
            "visual_coverage",
            "pending",
            "production_reviews",
            "active_audio_quality_id",
        }:
            if getattr(candidate, field) != getattr(expected, field):
                raise ValueError("La revisión debe invalidar exactamente sus derivados.")
    else:
        if profile.version != 1 or profile.previous_id:
            raise ValueError("El perfil inicial requiere versión uno.")
        for task in old.tasks.values():
            if task.executor in (None, "local"):
                continue
            selected = profile.roles.get(task.agent_id)
            if not selected or (task.executor, task.model, task.instruction_sha256) != (
                selected.provider,
                selected.model,
                selected.instruction_sha256,
            ):
                raise ValueError("El perfil no corresponde a las tareas históricas.")


def ensure_profile(state, profile, store):
    current = load_profile(state)
    if current:
        if (current.execution, current.roles, current.image_model) != (
            profile.execution,
            profile.roles,
            profile.image_model,
        ):
            raise ValueError(
                "Configuración distinta del perfil fijado; requiere revisión explícita."
            )
        return state
    candidate = state.model_copy(deep=True)
    files = stage_profile(candidate, profile)
    return store.save(candidate, state.revision, generated_files=files)

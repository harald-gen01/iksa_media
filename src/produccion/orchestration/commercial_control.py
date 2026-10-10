"""Compuerta comercial adicional; supervisado conserva las reglas del motor original."""

from produccion.orchestration.commercial_asset_checks import check_commercial_assets
from produccion.orchestration.commercial_audio_checks import check_commercial_audio
from produccion.orchestration.commercial_review_checks import check_commercial_reviews
from produccion.orchestration.control_checks import ACTIVE, issue
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger, load_policy
from produccion.storage.execution_profiles import load_profile


def commercial_checks(state):
    checked, problems = [], []
    if state.workflow_mode != "comercial_automatico":
        return checked, problems
    for check in (
        check_mode_and_outputs,
        check_commercial_audio,
        check_commercial_assets,
        check_commercial_reviews,
    ):
        try:
            checked.extend(check(state))
        except (KeyError, ValueError, OSError, TypeError, AttributeError) as error:
            problems.append(
                issue(
                    f"Control comercial: {error}",
                    check.__name__,
                    "production_validator",
                    "Restaurar o producir entradas y revisiones vigentes; repetir Control.",
                    blocker=True,
                )
            )
    return list(dict.fromkeys(checked)), problems


def model_authored(state, artifact_id):
    """Sigue las revisiones locales del usuario hasta el entregable que escribió el modelo."""
    for _ in range(50):
        doc = artifact_document(state, artifact_id)
        task = state.tasks.get(doc["request_id"])
        if doc["executor"] != "local" or not task or task.executor != "local":
            return artifact_id
        if artifact_id not in task.output_artifacts or not task.input_artifacts:
            raise ValueError("La revisión local no conserva su entregable de origen.")
        artifact_id = task.input_artifacts[0]
    raise ValueError("La cadena de revisiones locales es demasiado larga.")


def check_mode_and_outputs(state):
    profile = load_profile(state)
    simulated = (
        artifact_document(state, state.active_promotion_id).get("execution", "simulated")
        == "simulated"
    )
    if not simulated:
        if not profile or profile.execution != "real" or not load_policy(state):
            raise ValueError("Falta perfil y política comercial real.")
        if any(a.status in ("reserved", "uncertain") for a in load_ledger(state).attempts):
            raise ValueError("Hay consumo incierto pendiente de reconciliar.")
    for field, role in ACTIVE.items():
        ref = state.artifacts[getattr(state, field)]
        if ref.status == "pending":
            raise ValueError(f"Falta salida canónica producida: {field}.")
        if role not in (
            "visual_producer",
            "host_segments_writer",
            "music_producer",
            "packaging_producer",
            "metadata_producer",
        ):
            continue
        authored = model_authored(state, getattr(state, field))
        doc = artifact_document(state, authored)
        if doc["executor"] != ("simulated" if simulated else "openai"):
            raise ValueError("Los autores no corresponden al modo de ejecución.")
        task = state.tasks.get(doc["request_id"])
        if (
            not task
            or authored not in task.output_artifacts
            or (
                doc["project_id"],
                doc["agent_id"],
                task.agent_id,
                task.status,
                task.executor,
                task.model,
            )
            != (str(state.project_id), role, role, "completed", doc["executor"], doc["model"])
        ):
            raise ValueError("Falta tarea de autoría del entregable.")
        if profile:
            selected = profile.roles[role]
            if (doc["executor"], doc["model"], doc["instruction_sha256"]) != (
                selected.provider,
                selected.model,
                selected.instruction_sha256,
            ):
                raise ValueError("El entregable no corresponde al perfil vigente.")
    from produccion.agents.registry import AgentRegistry
    from produccion.config import system_root
    from produccion.orchestration.hito7 import ROLES, Hito7Coordinator
    from produccion.orchestration.visual import VisualCoordinator

    registry = AgentRegistry(system_root())
    coordinator = Hito7Coordinator(registry, None)
    if any(coordinator.requires_revision(state, role) for role in ROLES):
        raise ValueError("Hay textos derivados de entradas o instrucciones obsoletas.")
    visual = VisualCoordinator(registry)
    visual.load_assets(state, visual.plan_input(state))
    chain, key = [], state.execution_profile_id
    while key:
        if key in chain:
            raise ValueError("La cadena de perfiles contiene un ciclo.")
        chain.append(key)
        key = load_profile(state.model_copy(update={"execution_profile_id": key})).previous_id
    return chain

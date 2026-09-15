"""Puerta de consumo; la autorización editorial no permite gastar en proveedores."""

from produccion.domain.workflow_mode import WorkflowMode


def require_execution_authorization(project, provider):
    if project.workflow_mode == WorkflowMode.COMMERCIAL and provider != "simulated":
        from produccion.orchestration.consumption_budget import require_policy

        require_policy(project, provider)
        from produccion.storage.execution_profiles import load_profile

        profile = load_profile(project)
        if not profile or profile.execution != "real":
            raise ValueError(
                "La ejecución comercial real requiere un perfil multiproveedor fijado."
            )

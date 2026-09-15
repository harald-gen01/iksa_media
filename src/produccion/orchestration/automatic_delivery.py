"""Conectar Control y Packager sin modificar diagnósticos ni consumir proveedores."""

from produccion.domain.automation import AutomationFailure
from produccion.domain.layout import contained_path
from produccion.orchestration.control import ControlCoordinator
from produccion.orchestration.delivery import DeliveryCoordinator
from produccion.storage.files import file_lock


def automatic_delivery(store, root):
    with file_lock(contained_path(root, ".execution.lock")):
        _, report = ControlCoordinator(store).validate(root)
    if report.verdict != "READY_FOR_EDIT":
        first = report.issues[0]
        raise AutomationFailure(
            "CONTROL_BLOCKED",
            first.problem,
            agent_id=first.responsible_agent,
            work_key=first.artifact_id,
        )
    return DeliveryCoordinator(store).package(root)[0]

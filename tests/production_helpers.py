"""Escenarios de revisión y audio controlados, sin consumo externo."""

from collections import Counter

from commercial_helpers import approve_brief, commercial_flow

from produccion.agents.executor import SimulatedExecutor
from produccion.orchestration.automation import AutomationRunner


class ReviewScenario(SimulatedExecutor):
    reject_resource = None
    rejections = 1

    def __init__(self, registry):
        super().__init__(registry)
        self.calls = Counter()
        self.requests = []

    def run(self, request):
        self.requests.append(request)
        result = super().run(request)
        key = request.input.get("resource_key")
        if request.agent_id == "production_reviewer":
            self.calls[key] += 1
            if key == self.reject_resource and self.calls[key] <= self.rejections:
                result.output.update(
                    verdict="CORREGIR",
                    rationale="Falta alineación con el brief.",
                    issues=[
                        dict(
                            problem="Desalineación",
                            location="Recurso completo",
                            correction_goal="Alinear con el brief sin inventar datos.",
                        )
                    ],
                )
                result.output["checks"]["alignment"] = False
        return result


def production_flow(tmp_path, *, resource=None, rejections=1, services=None):
    engine, root, executor = commercial_flow(tmp_path, ReviewScenario)
    executor.reject_resource, executor.rejections = resource, rejections
    approve_brief(engine, root)
    runner = AutomationRunner(engine, lambda _: executor, services)
    return engine, root, executor, runner

"""Ejecutores sin permisos de escritura ni autoridad sobre el estado del proyecto."""

from typing import Protocol

from produccion.agents.contracts import (
    AgentRequest,
    AgentResult,
    IdeaInput,
    IdeaOutput,
    ResearchOutput,
    ScriptOutput,
    ValidationOutput,
)
from produccion.agents.registry import AgentRegistry


class AgentExecutor(Protocol):
    name: str

    def model_for(self, agent_id: str) -> str | None: ...

    def run(self, request: AgentRequest) -> AgentResult: ...


def validate_request(registry: AgentRegistry, request: AgentRequest) -> None:
    spec = registry.get(request.agent_id)
    if spec.agent_id not in (
        "idea_producer",
        "research_producer",
        "writer",
        "validator",
        "claim_auditor",
        "visual_producer",
        "host_segments_writer",
        "music_producer",
        "packaging_producer",
        "metadata_producer",
        "production_reviewer",
    ):
        raise ValueError(
            f"{request.agent_id}: ejecución disponible a partir del Hito {spec.milestone}."
        )
    if request.contract_version != spec.contract_version:
        raise ValueError("Versión de contrato obsoleta.")
    if request.instruction_sha256 != registry.instruction_hash(request.agent_id):
        raise ValueError("Las instrucciones cambiaron; prepara una nueva solicitud.")
    spec.input_type.model_validate(request.input)


class SimulatedExecutor:
    name = "simulated"
    model = None

    def __init__(self, registry: AgentRegistry, verdicts: tuple[str, ...] = ("APROBADO",)):
        self.registry = registry
        self.verdicts = verdicts

    def model_for(self, agent_id: str) -> str | None:
        return self.model

    def run(self, request: AgentRequest) -> AgentResult:
        validate_request(self.registry, request)
        if request.agent_id != "idea_producer":
            return self._department_result(request)
        data = IdeaInput.model_validate(request.input)
        output = IdeaOutput(
            selected_idea=data.ideas[0],
            central_question=f"SIMULACIÓN: ¿Qué falta investigar sobre {data.ideas[0]}?",
            provisional_anomaly="SIMULACIÓN: anomalía por investigar.",
            provisional_conflict="SIMULACIÓN: conflicto por contrastar.",
            timeliness="SIMULACIÓN: actualidad pendiente de investigación.",
            stakes="SIMULACIÓN: consecuencias por investigar.",
            initial_hypothesis="SIMULACIÓN: hipótesis sin evidencia; no usar como contenido final.",
            discarded_ideas=[
                {"idea": idea, "reason": "SIMULACIÓN: se usa la primera entrada."}
                for idea in data.ideas[1:]
            ],
        )
        return AgentResult(
            request_id=request.request_id,
            agent_id=request.agent_id,
            executor=self.name,
            model=self.model,
            output=output.model_dump(),
        )

    def _department_result(self, request: AgentRequest) -> AgentResult:
        label = "SIMULACIÓN: material ficticio, no usar para publicar."
        if request.agent_id == "production_reviewer":
            from produccion.domain.production_review import ProductionReview

            output = ProductionReview(
                verdict="APROBADO", rationale=label, issues=[],
                checks=dict(alignment=True, legibility=True, factual_fidelity=True,
                            context_preserved=True, source_visible=True,
                            balanced_composition=True, no_synthetic_evidence=True,
                            editorial_constraints=True),
            )
        elif request.agent_id in (
            "host_segments_writer",
            "music_producer",
            "packaging_producer",
            "metadata_producer",
        ):
            from produccion.agents.hito7_simulated import result

            output = result(request.agent_id, request.input)
        elif request.agent_id == "visual_producer":
            from produccion.agents.visual_simulated import simulated_plan

            output = simulated_plan(request.input)
        elif request.agent_id == "research_producer":
            fact = {
                "statement": label,
                "meaning": "Solo verifica el flujo de prueba.",
                "source_ids": ["simulada"],
                "category": "escenario",
                "as_of": "SIMULACIÓN",
            }
            output = ResearchOutput(
                tema=label,
                anomalia=label,
                por_que_importa_ahora=label,
                conflicto_posible=label,
                que_esta_en_juego=label,
                datos_brutales=[dict(fact, statement=f"{label} Dato {i}") for i in range(5)],
                hechos_sorprendentes={"findings": [fact], "most_surprising": label},
                contradicciones=[fact],
                fuentes=[
                    {
                        "source_id": "simulada",
                        "title": label,
                        "url": "https://example.invalid/demo",
                        "primary": True,
                        "accessed_on": "SIMULACIÓN",
                        "published_on": "2026",
                    }
                ],
                limites=[{"statement": label, "kind": "sin_evidencia", "source_ids": []}],
                protagonistas=[{"entity": label, "facts": [fact]}],
            )
        elif request.agent_id == "claim_auditor":
            from produccion.orchestration.claims import simulated_audit

            output = simulated_audit(request.input)
        elif request.agent_id == "writer":
            output = ScriptOutput(
                script=f"{label} Guion de prueba, ciclo {request.input['cycle']}, "
                f"ronda {request.input['next_round']}."
            )
        else:
            round_number = request.input["round_number"]
            verdict = self.verdicts[min(round_number - 1, len(self.verdicts) - 1)]
            output = ValidationOutput(
                verdict=verdict,
                rationale=label,
                issues=[]
                if verdict == "APROBADO"
                else [
                    {
                        "problem": label,
                        "location": "Apertura",
                        "correction_goal": "Corregir la premisa de prueba.",
                    }
                ],
            )
        return AgentResult(
            request_id=request.request_id,
            agent_id=request.agent_id,
            executor=self.name,
            model=self.model,
            output=output.model_dump(mode="json"),
        )

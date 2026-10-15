"""Contrato del plan visual; su aceptación no verifica recursos todavía inexistentes."""

import re

from pydantic import model_validator

from produccion.agents.contracts import InputArtifact, VisualOutput
from produccion.domain.output_rejection import OutputRejected
from produccion.domain.revisable_input import RevisableInput


class VisualInput(RevisableInput):
    script: InputArtifact
    cuts: InputArtifact
    brief: InputArtifact
    previous_plan: InputArtifact | None = None


class VisualPlan(VisualOutput):
    @model_validator(mode="after")
    def valid_plan(self):
        names = set()
        for number, visual in enumerate(self.visuals, 1):
            expected = f"visual_{number:03d}"
            if number > 999 or visual.visual_id != expected:
                raise ValueError("Los identificadores visuales deben ser consecutivos desde 001.")
            pattern = rf"{expected}_(narrativa|evidencia|explicacion)_[a-z0-9_]+\.(png|jpg|webp)"
            if not re.fullmatch(pattern, visual.filename) or visual.filename in names:
                raise ValueError("Nombre visual inseguro, duplicado o fuera de convención.")
            names.add(visual.filename)
            if len(visual.cut_ids) != len(set(visual.cut_ids)):
                raise ValueError("Un recurso no puede repetir cortes.")
            if visual.act.strip().casefold() in {
                "acto no identificado",
                "sin acto identificado",
            }:
                raise ValueError("Cada recurso requiere un acto narrativo identificado.")
            if visual.status != "Pendiente":
                raise ValueError("El plan no puede declarar recursos producidos o verificados.")
            if (
                visual.type == "Evidencia real" or visual.exact_fact
            ) and not visual.required_source:
                raise ValueError("La evidencia y los datos exactos requieren fuente.")
        return self

    def coverage(self, cut_ids):
        result = {cut_id: [] for cut_id in cut_ids}
        positions = {cut_id: index for index, cut_id in enumerate(cut_ids)}
        for visual in self.visuals:
            if len(visual.cut_ids) > 4:
                raise OutputRejected("visual_too_many_cuts", [visual.visual_id],
                                     "Un visual puede cubrir como máximo cuatro cortes.")
            for cut_id in visual.cut_ids:
                if cut_id not in result:
                    raise OutputRejected("visual_cut_unknown", [visual.visual_id, cut_id],
                                         f"El plan menciona un corte desconocido: {cut_id}.")
                result[cut_id].append(visual.visual_id)
            indexes = [positions[cut_id] for cut_id in visual.cut_ids]
            expected = list(range(indexes[0], indexes[0] + len(indexes)))
            if indexes != expected:
                raise OutputRejected("visual_cuts_not_consecutive", [visual.visual_id],
                                     "Los cortes de un visual deben ser consecutivos y ordenados.")
        missing = [cut_id for cut_id, visuals in result.items() if not visuals]
        if missing:
            raise OutputRejected("visual_coverage_incomplete", missing,
                                 "Cobertura visual incompleta: " + ", ".join(missing))
        overlaps = [cut_id for cut_id, visuals in result.items() if len(visuals) > 1]
        if overlaps:
            raise OutputRejected("visual_cuts_overlap", overlaps,
                                 "Cada corte debe consumir exactamente un visual: "
                                 + ", ".join(overlaps))
        return result

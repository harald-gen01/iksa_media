"""Diagnóstico opcional de producción, sin alterar solicitudes heredadas."""

from pydantic import model_serializer

from produccion.agents.contracts import InputArtifact
from produccion.domain.models import Record


class RevisableInput(Record):
    production_review: InputArtifact | None = None

    @model_serializer(mode="wrap")
    def preserve_legacy(self, handler):
        value = handler(self)
        for name in ("production_review", "previous_plan"):
            if name not in self.model_fields_set:
                value.pop(name, None)
        return value

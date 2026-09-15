"""Diagnóstico opcional de producción, sin alterar solicitudes heredadas."""

from pydantic import model_serializer

from produccion.agents.contracts import InputArtifact
from produccion.domain.models import Record


class RevisableInput(Record):
    production_review: InputArtifact | None = None

    @model_serializer(mode="wrap")
    def preserve_legacy(self, handler):
        value = handler(self)
        if "production_review" not in self.model_fields_set:
            value.pop("production_review", None)
        return value

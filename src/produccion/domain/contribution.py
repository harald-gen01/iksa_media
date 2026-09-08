"""Recibo de un archivo humano o externo ya colocado dentro del proyecto."""

from pydantic import HttpUrl, model_validator

from produccion.domain.models import Digest, Record, Text


class ContributionReceipt(Record):
    artifact_id: Text
    sha256: Digest
    origin: Text
    source_url: HttpUrl | None = None
    attribution: str | None = None
    registered_by: Text

    @model_validator(mode="after")
    def attribution_is_meaningful(self):
        if self.attribution is not None and not self.attribution.strip():
            raise ValueError("La atribución vacía debe omitirse o explicarse.")
        return self

"""Contratos de segmentación literal del guion aprobado."""

from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from produccion.domain.fingerprints import content_hash
from produccion.domain.models import Digest, Record, Text


class LiteralText(Record):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class ActBoundary(Record):
    start: int = Field(ge=0)
    act: Text


class CutterInput(LiteralText):
    source_id: Text
    source_version: int = Field(ge=1)
    source_sha256: Digest
    text: Text
    target_words: int = Field(default=48, ge=1, le=200)
    acts: list[ActBoundary] = Field(default_factory=list)

    @model_validator(mode="after")
    def source_matches(self):
        if content_hash(self.text) != self.source_sha256 or not self.text.strip():
            raise ValueError("El texto no coincide con el guion aprobado.")
        starts = [a.start for a in self.acts]
        if starts and (
            starts[0] != 0 or starts != sorted(set(starts)) or starts[-1] >= len(self.text)
        ):
            raise ValueError("Los actos deben comenzar en 0 y tener fronteras únicas ordenadas.")
        if any(not (self.text[s - 1].isspace() or self.text[s].isspace()) for s in starts[1:]):
            raise ValueError("Una frontera de acto no puede partir una palabra.")
        return self


class CutRecord(LiteralText):
    cut_id: str = Field(pattern=r"^corte_[0-9]{3}$")
    order: int = Field(ge=1, le=999)
    act: str | None
    text: Text
    words: int = Field(ge=1)
    sha256: Digest
    path: Text

    @model_validator(mode="after")
    def exact_cut(self):
        if (
            self.cut_id != f"corte_{self.order:03d}"
            or not self.path.endswith(f"{self.cut_id}.txt")
            or not self.path.startswith("03_cortes/")
            or self.words != len(self.text.split())
            or self.sha256 != content_hash(self.text)
        ):
            raise ValueError("Corte con orden, ruta, conteo o hash inválido.")
        return self


class CutManifest(Record):
    contract_version: Literal[2, 3] = 3
    source_id: Text
    source_version: int = Field(ge=1)
    source_sha256: Digest
    instruction_sha256: Digest
    input_sha256: Digest
    cuts: list[CutRecord] = Field(min_length=1, max_length=999)
    total_words: int = Field(ge=1)
    pending: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def reconstructs_script(self):
        if [c.order for c in self.cuts] != list(range(1, len(self.cuts) + 1)):
            raise ValueError("La secuencia de cortes no es continua.")
        if content_hash("".join(c.text for c in self.cuts)) != self.source_sha256:
            raise ValueError("Los cortes alteran el texto aprobado.")
        if sum(c.words for c in self.cuts) != self.total_words:
            raise ValueError("El conteo de palabras no coincide.")
        expected = [
            (
                f"03_cortes/{cut.cut_id}.txt"
                if self.contract_version == 2
                else f"03_cortes/v{self.source_version:03d}_{cut.cut_id}.txt"
            )
            for cut in self.cuts
        ]
        if [cut.path for cut in self.cuts] != expected:
            raise ValueError("Las rutas de cortes no corresponden a su versión de guion.")
        return self

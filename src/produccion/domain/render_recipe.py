"""Recetas declarativas acotadas; nunca código ejecutable aportado por un modelo."""

from typing import Literal

from pydantic import Field, model_validator

from produccion.domain.models import Record


class ChartPoint(Record):
    label: str = Field(min_length=1, max_length=36)
    value: float = Field(gt=0, allow_inf_nan=False)
    display: str = Field(min_length=1, max_length=24)
    source_excerpt: str = Field(min_length=1, max_length=400)


class RenderRecipe(Record):
    kind: Literal["card", "bars"]
    title: str = Field(min_length=1, max_length=90)
    body: str = Field(max_length=280)
    unit: str = Field(max_length=24)
    points: list[ChartPoint] = Field(max_length=2)

    @model_validator(mode="after")
    def chart_shape(self):
        if self.kind == "bars" and (len(self.points) != 2 or not self.unit):
            raise ValueError("Una comparación necesita dos valores con una unidad común.")
        if self.kind == "card" and self.points:
            raise ValueError("La placa literal no admite barras.")
        return self

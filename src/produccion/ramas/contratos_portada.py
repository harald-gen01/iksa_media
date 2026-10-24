"""Contratos del productor y del revisor de portadas de los shorts."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Record, Text


class Cover(Record):
    # Líneas de la frase en orden; la última se resalta en la portada.
    lines: list[Text] = Field(min_length=1)
    background_prompt: Text


class CoverReviewInput(Record):
    short_number: int = Field(ge=1)
    spoken_text: Text
    figures: list[Text] = Field(min_length=1)
    lines: list[Text] = Field(min_length=1)
    background_prompt: Text
    width: int = Field(ge=1)
    height: int = Field(ge=1)


class CoverReview(Record):
    verdict: Literal["APROBADO", "RECHAZADO"]
    # Qué se rehace al rechazar: la frase (productor) o el fondo (generador).
    target: Literal["frase", "fondo"] | None
    findings: list[Text]


class CoverInput(Record):
    """Un short ya aprobado: lo que dice y las cifras que muestra."""

    short_number: int = Field(ge=1)
    spoken_text: Text
    figures: list[Text] = Field(min_length=1)
    post_hook: Text
    max_lines: int = Field(ge=1)
    max_words: int = Field(ge=1)
    # En una corrección: la portada anterior y la revisión que rechazó su frase.
    previous: Cover | None = None
    review: CoverReview | None = None

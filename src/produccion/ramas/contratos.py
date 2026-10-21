"""Contratos del guionista y del revisor de shorts."""

from typing import Literal

from pydantic import Field

from produccion.domain.models import Digest, Record, Text


class SourceRef(Record):
    source_id: Text
    title: Text
    url: Text
    published_on: Text


class Evidence(Record):
    """Un hecho con respaldo: afirmación RESPALDADA del Claim Auditor o hecho del brief."""

    evidence_id: Text
    text: Text
    as_of: str | None
    sources: list[SourceRef] = Field(min_length=1)


class VisualOption(Record):
    visual_id: Text
    type: Text
    description: Text


class ShortBlock(Record):
    block: Text
    spoken_text: Text
    visual_ids: list[Text] = Field(min_length=1)


class ShortFigure(Record):
    block: Text
    display: Text
    evidence_id: Text
    excerpt: Text
    source_id: Text
    short_source: str = Field(min_length=1, max_length=60)
    long_source: Text


class Short(Record):
    blocks: list[ShortBlock] = Field(min_length=1)
    figures: list[ShortFigure] = Field(min_length=1)
    hook_visual_id: Text
    post_hook: Text
    post_curiosity: Text
    post_question: Text
    variable_hashtag: Text


class ShortsOutput(Record):
    shorts: list[Short] = Field(min_length=1, max_length=10)


class ReviewFinding(Record):
    block: Text
    problem: Text
    fix: Text


class ShortVerdict(Record):
    short_number: int = Field(ge=1)
    verdict: Literal["APROBADO", "RECHAZADO"]
    findings: list[ReviewFinding]


class ShortsReview(Record):
    shorts: list[ShortVerdict] = Field(min_length=1)


class ShortInput(Record):
    platform_id: Text
    rules: Text
    rules_sha256: Digest
    max_shorts: int = Field(ge=1)
    max_words: int = Field(ge=1)
    blocks: list[Text] = Field(min_length=1)
    fact_blocks: list[Text]
    optional_fact_blocks: list[Text]
    figure_blocks: list[Text]
    forbidden_phrases: list[Text]
    fixed_hashtags: list[Text]
    reference_date: Text
    channel_tone: Text
    topic: Text
    evidence: list[Evidence] = Field(min_length=1)
    visuals: list[VisualOption] = Field(min_length=1)
    # En una corrección: los shorts anteriores y la revisión que los rechazó.
    previous_shorts: ShortsOutput | None = None
    review: ShortsReview | None = None


class ShortsReviewInput(Record):
    rules: Text
    rules_sha256: Digest
    fact_blocks: list[Text]
    optional_fact_blocks: list[Text]
    figure_blocks: list[Text]
    reference_date: Text
    evidence: list[Evidence] = Field(min_length=1)
    shorts: ShortsOutput


class SceneReviewInput(Record):
    visual_id: Text
    description: Text
    prompt: Text
    width: int = Field(ge=1)
    height: int = Field(ge=1)


class SceneReview(Record):
    verdict: Literal["APROBADO", "RECHAZADO"]
    # Problema concreto y qué debe cambiar; vacío solo si se aprueba.
    findings: list[Text]

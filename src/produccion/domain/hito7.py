"""Contratos de Contenido Humano, Música y YouTube."""

from typing import Literal

from pydantic import Field, model_validator

from produccion.agents.contracts import InputArtifact
from produccion.domain.models import Record, Text
from produccion.domain.music_request import MusicCriteria
from produccion.domain.revisable_input import RevisableInput


class ProductionInput(RevisableInput):
    script: InputArtifact
    brief: InputArtifact
    cuts: InputArtifact


class PackagingInput(ProductionInput):
    visual_plan: InputArtifact | None
    visual_assets: InputArtifact | None


class MetadataInput(ProductionInput):
    packaging: InputArtifact


class HostSegment(Record):
    segment_id: str = Field(pattern=r"^(intro_001|camara_[0-9]{3}|outro_001)$")
    kind: Literal["intro", "camera", "outro"]
    linked_cut_ids: list[Text]
    spoken_text: Text
    estimated_seconds: int = Field(ge=5, le=20)
    tone: Text
    framing: Text
    gesture: Text
    environment: Text
    # La imagen que acompaña la voz del intro y del outro; las tomas a cámara no la llevan.
    image_prompt: Text | None = None

    @model_validator(mode="after")
    def placement(self):
        fixed = {"intro": "intro_001", "outro": "outro_001"}
        if self.kind in fixed and (self.segment_id != fixed[self.kind] or self.linked_cut_ids):
            raise ValueError("Intro y outro tienen ID propio y no pertenecen a cortes.")
        if (self.kind in fixed) != (self.image_prompt is not None):
            raise ValueError("Intro y outro llevan image_prompt; las tomas a cámara no.")
        if self.kind == "camera" and (
            not self.segment_id.startswith("camara_") or not self.linked_cut_ids
        ):
            raise ValueError("Una aparición a cámara requiere ID y cortes relacionados.")
        return self


class HostOutput(Record):
    intro: HostSegment
    camera_segments: list[HostSegment] = Field(max_length=12)
    outro: HostSegment
    first_cut_transition: Text
    last_cut_transition: Text

    @model_validator(mode="after")
    def ordered_segments(self):
        if self.intro.kind != "intro" or self.outro.kind != "outro":
            raise ValueError("La entrega necesita intro y outro en sus posiciones.")
        for number, segment in enumerate(self.camera_segments, 1):
            if segment.kind != "camera" or segment.segment_id != f"camara_{number:03d}":
                raise ValueError("Las apariciones deben ser camera y consecutivas desde 001.")
        return self


class MusicScene(Record):
    scene_id: str = Field(pattern=r"^escena_[0-9]{3}$")
    title: Text
    cut_ids: list[Text] = Field(min_length=1)
    narrative_purpose: Text
    intention: Text
    energy: Text
    tempo: Text
    instrumentation: list[Text] = Field(min_length=1)
    atmosphere: Text
    search_terms: list[Text] = Field(min_length=1)
    filters: list[Text] = Field(min_length=1)
    avoid: list[Text] = Field(min_length=1)
    transition_notes: Text
    relative_level: Text
    continues_under_host: bool
    lyria: MusicCriteria


class MusicOutput(Record):
    scenes: list[MusicScene] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered_scenes(self):
        expected = [f"escena_{i:03d}" for i in range(1, len(self.scenes) + 1)]
        if [scene.scene_id for scene in self.scenes] != expected:
            raise ValueError("Las escenas deben ser consecutivas desde escena_001.")
        return self


class PackagingOption(Record):
    title: str = Field(min_length=1, max_length=60)
    thumbnail_text: Text
    thumbnail_elements: list[Text] = Field(min_length=1, max_length=3)
    thumbnail_spec: Text
    complementarity: Text
    factual_defense: Text

    @model_validator(mode="after")
    def concise_thumbnail(self):
        if len(self.thumbnail_text.split()) > 4:
            raise ValueError("El texto de miniatura admite como máximo cuatro palabras.")
        title = " ".join(self.title.casefold().split())
        thumbnail = " ".join(self.thumbnail_text.casefold().split())
        if title in thumbnail or thumbnail in title:
            raise ValueError("Título y miniatura deben aportar información diferente.")
        return self


class PackagingOutput(Record):
    central_promise: Text
    primary: PackagingOption
    alternatives: list[PackagingOption] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def distinct_pairs(self):
        options = [self.primary, *self.alternatives]
        pairs = {(o.title.casefold(), o.thumbnail_text.casefold()) for o in options}
        if len(pairs) != len(options):
            raise ValueError("Título y miniatura deben formar pares únicos.")
        return self


class Chapter(Record):
    timestamp: Text
    title: Text


class MetadataOutput(Record):
    # Solo el texto de la descripción, contando espacios; los hashtags van aparte.
    description: str = Field(min_length=200, max_length=400)
    hashtags: list[Text] = Field(min_length=1, max_length=5)
    tags: list[Text] = Field(min_length=1, max_length=20)
    chapters: list[Chapter]
    upload_notes: list[Text]

    @model_validator(mode="after")
    def unique_terms(self):
        if any(not tag.startswith("#") for tag in self.hashtags):
            raise ValueError("Cada hashtag debe comenzar con #.")
        if len(set(self.hashtags)) != len(self.hashtags) or len(set(self.tags)) != len(self.tags):
            raise ValueError("Hashtags y etiquetas no deben repetirse.")
        return self

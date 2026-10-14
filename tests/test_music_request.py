"""Esquema de la solicitud a Lyria: valores cerrados, inglés y plantilla fija."""

import json

import pytest
from agents import AgentOutputSchema
from agents.exceptions import ModelBehaviorError
from pydantic import ValidationError

from produccion.domain.hito7 import MusicOutput
from produccion.domain.lyria_vocabulary import GENRES, MOODS
from produccion.domain.music_request import MusicRequest, invalid_fields
from produccion.orchestration.known_failures import KNOWN_FAILED

REQUEST = {
    "genre": ["Cinematic", "Orchestral Score"],
    "mood": ["Tense", "Ominous"],
    "intensity": "low",
    "instrumentation": ["low strings", "sparse piano"],
    "tempo": "slow, around 70 BPM",
    "style": "documentary underscore",
    "atmosphere": "cold and uncertain",
    "energy": "restrained, slowly building",
    "avoid": ["heroic brass"],
    "length_seconds": 105,
}


def rejected(**change):
    with pytest.raises(ValidationError) as error:
        MusicRequest.model_validate({**REQUEST, **change})
    return invalid_fields(error.value)


def test_prompt_follows_the_single_template():
    assert MusicRequest.model_validate(REQUEST).prompt().splitlines() == [
        "Genre: Cinematic, Orchestral Score",
        "Mood: Tense, Ominous (low intensity)",
        "Instrumentation: low strings, sparse piano",
        "Tempo: slow, around 70 BPM",
        "Style: documentary underscore",
        "Atmosphere: cold and uncertain",
        "Energy: restrained, slowly building",
        "Avoid: heroic brass",
        "Instrumental only: no vocals, no lyrics, no choir, no humming, no spoken words.",
        "Length: about 1:45.",
    ]
    quiet = MusicRequest.model_validate({**REQUEST, "avoid": []}).prompt()
    assert "Avoid" not in quiet


def test_only_values_from_the_official_guides():
    assert len(GENRES) == 66 and len(MOODS) == 23
    assert "Dramatic" not in MOODS and "Jazz" not in GENRES
    assert rejected(mood=["Dramatic"]) == ["mood"]
    assert rejected(genre=["cinematic"]) == ["genre"]
    assert rejected(intensity="moderate") == ["intensity"]


def test_counts_and_repetitions_are_limited():
    assert rejected(genre=[]) == ["genre"]
    assert rejected(genre=["Cinematic", "Ambient", "Classical"]) == ["genre"]
    assert rejected(mood=["Dark", "Tense", "Ominous", "Bright"]) == ["mood"]
    assert rejected(mood=["Dark", "Dark"]) == ["mood"]


def test_what_goes_to_lyria_is_written_in_english():
    assert rejected(atmosphere="Tensa y fría") == ["atmosphere"]
    assert rejected(instrumentation=["piano discreto", "cuerdas graves y señal"]) == [
        "instrumentation"
    ]
    assert rejected(style="¿documental?") == ["style"]


def test_every_field_is_required_and_the_track_is_instrumental():
    missing = {key: value for key, value in REQUEST.items() if key != "tempo"}
    with pytest.raises(ValidationError) as error:
        MusicRequest.model_validate(missing)
    assert invalid_fields(error.value) == ["tempo"]
    assert rejected(energy="") == ["energy"]
    assert rejected(instrumental=False) == ["instrumental"]
    assert rejected(length_seconds=20) == ["length_seconds"]
    assert rejected(length_seconds=200) == ["length_seconds"]
    assert rejected(avoid=None) == ["avoid"]
    assert rejected(lyrics="la la") == ["lyrics"]


def guide_with(**change):
    criteria = {k: v for k, v in REQUEST.items() if k != "length_seconds"}
    text = dict.fromkeys(
        (
            "title",
            "narrative_purpose",
            "intention",
            "energy",
            "tempo",
            "atmosphere",
            "transition_notes",
            "relative_level",
        ),
        "Texto",
    )
    lists = dict.fromkeys(("instrumentation", "search_terms", "filters", "avoid"), ["Texto"])
    scene = {
        **text,
        **lists,
        "scene_id": "escena_001",
        "cut_ids": ["corte_001"],
        "continues_under_host": False,
        "lyria": {**criteria, **change},
    }
    return json.dumps({"scenes": [scene]})


def test_the_music_producer_receives_the_lists_and_an_invalid_guide_is_rejected():
    schema = AgentOutputSchema(MusicOutput)
    lyria = schema.json_schema()["$defs"]["MusicCriteria"]["properties"]
    assert set(lyria["genre"]["items"]["enum"]) == set(GENRES)
    assert set(lyria["mood"]["items"]["enum"]) == set(MOODS)
    assert schema.validate_json(guide_with()).scenes[0].lyria.mood == ["Tense", "Ominous"]
    # El SDK lo reporta como ModelBehaviorError: se cobra y se vuelve a pedir.
    for change in ({"mood": ["Dramatic"]}, {"atmosphere": "sombría"}, {"genre": []}):
        with pytest.raises(ModelBehaviorError):
            schema.validate_json(guide_with(**change))
    assert "ModelBehaviorError" in KNOWN_FAILED

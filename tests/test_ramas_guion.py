"""Cada cifra del short se dice una sola vez; el hook puede adelantar la del dato 1."""

import pytest

from produccion.ramas.contratos import (
    Evidence,
    ShortInput,
    ShortsOutput,
    SourceRef,
    VisualOption,
)
from produccion.ramas.guion import ShortsRejected, check_shorts
from produccion.ramas.plataforma import load_platform


def test_hook_may_say_first_figure_but_never_twice():
    platform = load_platform("facebook")
    fmt = platform.format
    source = SourceRef(source_id="s1", title="A", url="https://a.example", published_on="2026")
    text = "La vivienda subió 10.0 por ciento; la residencial, 6.7 por ciento."
    data = ShortInput(
        platform_id="facebook",
        rules=platform.rules,
        rules_sha256=platform.sha256["reglas.md"],
        max_shorts=fmt.max_shorts,
        max_words=fmt.max_words,
        blocks=fmt.blocks,
        fact_blocks=fmt.fact_blocks,
        optional_fact_blocks=fmt.optional_fact_blocks,
        figure_blocks=fmt.figure_blocks,
        forbidden_phrases=fmt.forbidden_phrases,
        fixed_hashtags=["#Uno"],
        reference_date="2026-10-25",
        channel_tone="Claro",
        topic="Vivienda",
        evidence=[Evidence(evidence_id="e1", text=text, as_of="2026", sources=[source])],
        visuals=[VisualOption(visual_id="v1", type="Escena realista", description="Escena")],
    )
    spoken = {
        "hook": "La vivienda subió 10.0 por ciento en un año.",
        "dato_1": "Es la vivienda económica, en el primer semestre de 2026.",
        "dato_2": "La residencial subió 6.7 por ciento.",
        "por_que_importa": "La entrada se aleja.",
        "pregunta": "¿Te alcanza?",
    }
    figure = {"evidence_id": "e1", "source_id": "s1", "short_source": "F", "long_source": "F"}
    short = {
        "blocks": [{"block": b, "spoken_text": t, "visual_ids": ["v1"]} for b, t in spoken.items()],
        "figures": [
            {**figure, "block": "dato_1", "display": "10.0%", "excerpt": "10.0 por ciento"},
            {**figure, "block": "dato_2", "display": "6.7%", "excerpt": "6.7 por ciento"},
        ],
        "hook_visual_id": "v1",
        "post_hook": "Gancho.",
        "post_curiosity": "Curiosidad.",
        "post_question": "¿Tú qué crees? 👇",
        "variable_hashtag": "#Tema",
    }
    check_shorts(ShortsOutput.model_validate({"shorts": [short]}), data)
    short["blocks"][1]["spoken_text"] = "La económica subió 10.0 por ciento en 2026."
    with pytest.raises(ShortsRejected) as repeated:
        check_shorts(ShortsOutput.model_validate({"shorts": [short]}), data)
    assert [code for code, _ in repeated.value.failing] == ["short_figure_said_twice"]

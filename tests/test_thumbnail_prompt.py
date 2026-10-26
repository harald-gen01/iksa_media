from produccion.integrations.thumbnail_prompt import thumbnail_background_prompt


def test_prompt_always_forbids_people():
    # Aunque el empaque describa a una persona, la miniatura sale sin ella.
    option = {
        "thumbnail_elements": ["Trabajadora sorprendida", "Texto «RIVAL»"],
        "thumbnail_spec": "Mostrar a una trabajadora joven con expresión de sorpresa.",
    }
    prompt = thumbnail_background_prompt(option)
    assert "Sin personas, rostros, manos, siluetas ni figuras humanas" in prompt
    assert "si es una persona" not in prompt

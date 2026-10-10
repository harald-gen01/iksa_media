import pytest

from produccion.integrations.thumbnail_prompt import forbids_people, thumbnail_background_prompt


def option(spec):
    return {"thumbnail_elements": ["Cohete", "Texto «RIVAL»"], "thumbnail_spec": spec}


@pytest.mark.parametrize(
    "spec",
    [
        "Mantener tres elementos; no incorporar personas, rostros ni cifras.",
        "Fondo industrial oscuro y vacío, sin personas.",
        "Prohibir rostros, cuerpos, manos y siluetas.",
    ],
)
def test_prompt_states_the_ban_when_packaging_forbids_people(spec):
    prompt = thumbnail_background_prompt(option(spec))
    assert forbids_people(option(spec))
    assert "Sin personas, rostros" in prompt and "si es una persona" not in prompt


def test_prompt_keeps_the_expressive_face_otherwise():
    spec = "Mostrar a una trabajadora joven con expresión de sorpresa en la mitad derecha."
    prompt = thumbnail_background_prompt(option(spec))
    assert not forbids_people(option(spec))
    assert "si es una persona, mostrar su rostro de frente" in prompt
    assert "Sin personas" not in prompt

"""Visuales verticales: escenas generadas y revisadas, datos dibujados, sin pagar dos veces."""

import io
import json

from PIL import Image
from test_ramas import branch, one_short

from produccion.domain.states import WorkflowState
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.perfil import load_branch_profile
from produccion.ramas.visuales import build_frames


class Images:
    provider, model, size = "openai", "IMAGEN", "1152x2048"

    def __init__(self):
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        buffer = io.BytesIO()
        # Cada generación es una imagen distinta, como en el proveedor real.
        Image.new("RGB", (1152, 2048), (90, 60, len(self.prompts))).save(buffer, format="PNG")
        return buffer.getvalue()


class Reviewer:
    provider, model = "gemini", "REVISOR"

    def __init__(self, *verdicts):
        self.verdicts, self.calls = list(verdicts), []

    def run(self, agent_id, instructions, payload, output_type, note, images):
        self.calls.append((payload, len(images)))
        return self.verdicts.pop(0)


VISUALS = {
    "v1": {"type": "Escena realista", "description": "Persona", "recipe": None},
    "v2": {
        "type": "Visual explicativo",
        "description": "Barras",
        "recipe": {
            "kind": "bars",
            "title": "Dos inversiones",
            "body": "",
            "points": [
                {"display": "$329B", "label": "Empresa A", "value": 329},
                {"display": "$12B", "label": "Empresa B", "value": 12},
            ],
        },
    },
    "v3": {
        "type": "Visual explicativo",
        "description": "Tarjeta",
        "recipe": {"kind": "card", "title": "Lo que gastó B", "body": "Un texto breve."},
    },
}


def test_scenes_are_reviewed_and_frames_are_native_vertical(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    Image.new("RGB", (90, 160), (5, 20, 60)).save(tmp_path / "data_background", format="PNG")
    Image.new("RGB", (90, 160), (180, 90, 40)).save(tmp_path / "intro_card", format="PNG")
    project.stage = WorkflowState.READY_FOR_EDIT
    profile, sha = load_branch_profile(canal, platform, project.channel_id)
    state = store.open(project, platform, profile, sha, "real")
    short = one_short("40%", "40% del total")
    short["blocks"][1]["visual_ids"], short["blocks"][2]["visual_ids"] = ["v2"], ["v3"]
    state = save_shorts(store, state, ShortsOutput.model_validate({"shorts": [short]}))
    visuals = {key: {"visual_id": key, **value} for key, value in VISUALS.items()}
    visuals["v1"]["prompt"] = "Formato horizontal 16:9. Persona frente a su dinero."
    images = Images()
    rejected = {"verdict": "RECHAZADO", "findings": ["Aparece texto legible."]}
    reviewer = Reviewer(rejected, {"verdict": "APROBADO", "findings": []})
    document, state = build_frames(store, state, platform, visuals, images, reviewer)
    # La escena rechazada se vuelve a generar en vertical con lo que señaló Gemini.
    first = "Formato vertical 9:16. Persona frente a su dinero."
    fix = "\nLa imagen anterior se rechazó por esto; evítalo: Aparece texto legible."
    assert images.prompts == [first, first + fix]
    assert [images for _, images in reviewer.calls] == [1, 1]
    statuses = [(a.agent_id, a.status) for a in state.ledger.attempts]
    assert statuses == [
        ("image_generator", "consumed"),
        ("scene_reviewer", "received"),
        ("image_generator", "received"),
        ("scene_reviewer", "received"),
    ]
    assert (store.root(state) / "visuales/fallas/v1_1.json").is_file()
    # Una toma por bloque; el hook usa la escena y cada dato lleva su cifra.
    frames = document["shorts"][0]
    assert [(f["block"], f["visual_id"], f["figure"]) for f in frames] == [
        ("hook", "v1", None),
        ("dato_1", "v2", "$329B"),
        ("dato_2", "v3", "$12B"),
        ("por_que_importa", "v1", None),
        ("pregunta", "v1", None),
    ]
    for frame in frames:
        assert Image.open(store.root(state) / frame["path"]).size == (1080, 1920)
    assert document["intro"]["path"] == "cuadros/portada.png"
    saved = json.loads((store.root(state) / "cuadros/cuadros.json").read_text())
    assert saved == document
    # Repetir reutiliza los recibos sin generar ni revisar otra vez.
    silent, idle = Images(), Reviewer()
    state = store.load(project.root, "facebook")
    again, _ = build_frames(store, state, platform, visuals, silent, idle)
    assert again == document and silent.prompts == [] and idle.calls == []

"""Portadas: frase del productor, fondo generado y Gemini revisa la portada compuesta."""

import io

from PIL import Image
from test_ramas import branch, one_short

from produccion.domain.states import WorkflowState
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.perfil import load_branch_profile
from produccion.ramas.portadas import make_covers


class Producer:
    provider, model = "openai", "PORTADISTA"

    def __init__(self, *outputs):
        self.outputs, self.payloads = list(outputs), []

    def run(self, agent_id, instructions, payload, output_type, note):
        self.payloads.append(payload)
        return self.outputs.pop(0)


class Images:
    provider, model, size = "openai", "IMAGEN", "1152x2048"

    def __init__(self):
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        buffer = io.BytesIO()
        Image.new("RGB", (1152, 2048), (90, 20, len(self.prompts))).save(buffer, format="PNG")
        return buffer.getvalue()


class Reviewer:
    provider, model = "gemini", "REVISOR"

    def __init__(self, *verdicts):
        self.verdicts, self.calls = list(verdicts), []

    def run(self, agent_id, instructions, payload, output_type, note, images):
        self.calls.append(payload["lines"])
        return self.verdicts.pop(0)


def rejected(target):
    return {"verdict": "RECHAZADO", "target": target, "findings": ["Problema."]}


def test_cover_is_reviewed_corrected_and_never_paid_twice(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    project.stage = WorkflowState.READY_FOR_EDIT
    state = store.open(
        project, platform, *load_branch_profile(canal, platform, project.channel_id), "real"
    )
    short = ShortsOutput.model_validate({"shorts": [one_short("40%", "40%")]})
    state = save_shorts(store, state, short)
    first = {"lines": ["El efectivo", "también", "pierde"], "background_prompt": "Billetes."}
    second = {**first, "lines": ["¿Y si", "rebota", "sin ti?"]}
    producer, images = Producer(first, second), Images()
    approved = {"verdict": "APROBADO", "target": None, "findings": []}
    reviewer = Reviewer(rejected("fondo"), rejected("frase"), approved)
    document, state = make_covers(store, state, platform, (producer, images, reviewer))
    # El fondo rechazado se vuelve a generar; la frase rechazada vuelve al productor
    # con su portada anterior y la revisión, y conserva el fondo ya pagado.
    assert len(images.prompts) == 2 and images.prompts[0].startswith("Formato vertical 9:16.")
    assert producer.payloads[1]["previous"]["lines"] == first["lines"]
    assert producer.payloads[1]["review"]["target"] == "frase"
    assert reviewer.calls == [first["lines"], first["lines"], second["lines"]]
    assert len(list((store.root(state) / "portadas/fallas").iterdir())) == 2
    cover = document["covers"][0]
    assert cover["lines"] == second["lines"]
    image = Image.open(store.root(state) / cover["path"])
    assert (image.format, image.size) == ("JPEG", (1080, 1920))
    # Repetir reutiliza los recibos sin llamar a nadie.
    silent = (Producer(), Images(), Reviewer())
    again, _ = make_covers(store, store.load(project.root, "facebook"), platform, silent)
    assert again == document

"""Piezas del conductor: una imagen rechazada se rehace y reanudar no vuelve a pagar."""

import io

from music_helpers import allow
from PIL import Image
from production_helpers import production_flow

from produccion.agents.contracts import AgentResult
from produccion.domain.youtube_brand import HostVoiceSettings
from produccion.orchestration.host_pieces import commission_host_pieces

CHECKS = (
    "alignment",
    "legibility",
    "factual_fidelity",
    "context_preserved",
    "source_visible",
    "balanced_composition",
    "no_synthetic_evidence",
    "editorial_constraints",
)


class FakeVoice:
    name, model = "elevenlabs", "voz-prueba"
    voice = HostVoiceSettings(
        voice_id="voz",
        stability=0.5,
        similarity_boost=1.0,
        language_code="es",
        output_format="mp3_44100_192",
    )

    def __init__(self, audio):
        self.audio, self.texts = audio, []

    def synthesize(self, text):
        self.texts.append(text)
        return self.audio


class FakeImages:
    name, model = "openai", "imagen-prueba"

    def __init__(self):
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        data = io.BytesIO()
        Image.new("RGB", (16, 9), (40, 40, len(self.prompts))).save(data, "PNG")
        return data.getvalue()


class FakeReviewer:
    name = "gemini"

    def __init__(self, registry, verdicts):
        self.registry, self.verdicts, self.requests = registry, list(verdicts), []

    def model_for(self, agent_id):
        return "revisor-prueba"

    def run(self, request):
        self.requests.append(request)
        approved = self.verdicts.pop(0) == "APROBADO"
        output = {
            "verdict": "APROBADO" if approved else "CORREGIR",
            "rationale": "Revisión de prueba.",
            "issues": []
            if approved
            else [
                {
                    "problem": "Aparece un rostro",
                    "location": "Centro",
                    "correction_goal": "Sin personas",
                }
            ],
            "checks": {check: approved or check != "editorial_constraints" for check in CHECKS},
        }
        return AgentResult(
            request_id=request.request_id,
            agent_id=request.agent_id,
            executor="gemini",
            model=request.model,
            output=output,
        )


def test_rejected_image_is_redone_and_resuming_pays_nothing(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    runner.run(root, max_actions=100)
    allow(engine.store, root, 16)
    voice = FakeVoice(next(root.glob("04_audio/**/*.mp3")).read_bytes())
    images, reviewer = FakeImages(), FakeReviewer(engine.registry, ["CORREGIR"] + ["APROBADO"] * 2)
    state, pieces = commission_host_pieces(engine.store, voice, images, reviewer, root)
    assert list(pieces) == ["intro_001", "outro_001"]
    assert len(voice.texts) == 2 and len(images.prompts) == 3 and len(reviewer.requests) == 3
    for sound, picture in pieces.values():
        assert (root / sound.path).is_file() and (root / picture.path).is_file()
    assert pieces["intro_001"][1].path == "08_conductor/generado/intro_001.png"
    assert engine.store.verify(root)[1] == []
    _, again = commission_host_pieces(engine.store, voice, images, reviewer, root)
    assert again == pieces
    assert (len(voice.texts), len(images.prompts), len(reviewer.requests)) == (2, 3, 3)

"""La voz de la rama reintenta como YouTube y nunca paga dos veces el mismo bloque."""

import json
from types import SimpleNamespace

import pytest
from test_ramas import branch, one_short

from produccion.domain.states import WorkflowState
from produccion.ramas.consumo import BranchBlocked
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.guion_entrega import save_shorts
from produccion.ramas.locucion import voice_shorts
from produccion.ramas.perfil import load_branch_profile
from produccion.ramas.voz import BranchVoice


class Client:
    def __init__(self):
        self.calls = []
        self.text_to_speech = SimpleNamespace(convert=self.convert)

    def convert(self, **kwargs):
        self.calls.append(kwargs)
        return [b"mp3:", kwargs["text"].encode()]


class Inspector:
    policy = "audio-technical-v1"

    def __init__(self, broken=()):
        self.broken = set(broken)

    def inspect(self, path, text, *, simulated=False):
        issues = ["audio_excessive_silence"] if text in self.broken else []
        return {"passed": not issues, "issues": issues, "duration_seconds": 2.5}


def test_voice_retries_like_youtube_and_never_pays_twice(tmp_path):
    platform, canal, project, store = branch(tmp_path)
    project.stage = WorkflowState.READY_FOR_EDIT
    profile, sha = load_branch_profile(canal, platform, project.channel_id)
    state = store.open(project, platform, profile, sha, "real")
    shorts = ShortsOutput.model_validate({"shorts": [one_short("40%", "40% del total")]})
    state = save_shorts(store, state, shorts)
    texts = [block.spoken_text for block in shorts.shorts[0].blocks]
    client = Client()
    voice = BranchVoice("clave", "MODELO", profile.voice, client=client)
    # El hook falla el inspector tres veces: se reintenta y luego se detiene.
    with pytest.raises(BranchBlocked, match="AUDIO_QUALITY_LIMIT"):
        voice_shorts(store, state, voice, Inspector(broken=[texts[0]]))
    state = store.load(project.root, "facebook")
    assert [a.status for a in state.ledger.attempts] == ["consumed"] * 3
    assert len(list((store.root(state) / "voz/fallas").iterdir())) == 3
    # Solo los dos ajustes de la voz, el idioma, las cifras en palabras y el modelo del env.
    assert client.calls[0] == {
        "voice_id": "VOZ",
        "model_id": "MODELO",
        "text": texts[0],
        "language_code": "es",
        "apply_text_normalization": "on",
        "output_format": "mp3_44100_192",
        "voice_settings": {"stability": 0.5, "similarity_boost": 1.0},
        "request_options": {"max_retries": 0, "timeout_in_seconds": 180},
    }
    document, state = voice_shorts(store, state, voice, Inspector())
    assert len(client.calls) == 3 + 5
    assert [a.reserved for a in state.ledger.attempts] == [len(texts[0])] * 4 + [
        len(t) for t in texts[1:]
    ]
    saved = json.loads((store.root(state) / "voz/locucion.json").read_text())
    assert saved == document and list(saved["blocks"]) == [
        f"short_01_{b}" for b in platform.format.blocks
    ]
    assert saved["blocks"]["short_01_hook"]["duration_seconds"] == 2.5
    # Repetir reutiliza los recibos sin llamar a ElevenLabs.
    silent = BranchVoice("clave", "MODELO", profile.voice, client=SimpleNamespace())
    again, _ = voice_shorts(store, store.load(project.root, "facebook"), silent, Inspector())
    assert again == document

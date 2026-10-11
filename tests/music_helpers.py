"""Proyecto comercial entregado y un Lyria ficticio para las pruebas de música."""

from production_helpers import production_flow

from produccion.default_consumption import canonical_limits
from produccion.integrations.video_render import VideoRenderer
from produccion.orchestration.consumption_policy import register_policy
from produccion.orchestration.video_assembly import VideoAssembler
from produccion.storage.consumption_documents import load_ledger


class FakeLyria:
    name, model = "gemini", "lyria-prueba"

    def __init__(self, audio, failures=()):
        self.audio, self.failures, self.prompts = audio, list(failures), []

    def generate(self, prompt):
        self.prompts.append(prompt)
        if self.failures:
            raise self.failures.pop(0)
        return self.audio


def deliver(tmp_path):
    """Devuelve (almacén, renderer, raíz, manifiesto base, bytes de audio, corredor)."""
    engine, root, _, runner = production_flow(tmp_path)
    runner.run(root, max_actions=100)
    renderer = VideoRenderer()
    _, manifest = VideoAssembler(engine.store, renderer).assemble(root)
    voice = (root / manifest.segments[0].audio_path).read_bytes()
    return engine.store, renderer, root, manifest, voice, runner


def allow(store, root, tracks):
    limits = canonical_limits().model_dump(mode="json")
    register_policy(root, {**limits, "music_tracks": tracks}, "prueba", "Música", store=store)


def music(store, root):
    return [a for a in load_ledger(store.load(root)).attempts if a.resource == "music_tracks"]

"""Adaptadores del corredor, construidos solo cuando una acción los necesita."""

from produccion.config import Settings, system_root
from produccion.integrations.audio_quality import AudioInspector
from produccion.integrations.elevenlabs import ElevenLabsSynthesizer, SimulatedSynthesizer
from produccion.integrations.image_generation import OpenAIImages
from produccion.integrations.source_fetch import SourceFetcher


class ProductionServices:
    def __init__(self, settings=None, *, source=None, inspector=None, image_client=None):
        self.settings = settings
        self.source = source or SourceFetcher()
        self.inspector = inspector or AudioInspector()
        self.image_client = image_client

    def configuration(self):
        if self.settings is None:
            self.settings = Settings.load(system_root())
        return self.settings

    def synth(self, mode):
        return (
            SimulatedSynthesizer()
            if mode == "simulada"
            else ElevenLabsSynthesizer(self.configuration())
        )

    def images(self):
        return OpenAIImages(self.configuration(), client=self.image_client)

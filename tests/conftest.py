"""Proyectos completos de prueba; todos los transportes son locales."""

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.agents.registry import AgentRegistry
from produccion.config import system_root
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.integrations.elevenlabs import SimulatedSynthesizer
from produccion.orchestration.audio import AudioCoordinator
from produccion.orchestration.engine import WorkflowEngine


class FakeEditorial(SimulatedExecutor):
    def __init__(self, registry, text, real):
        super().__init__(registry)
        self.text = text
        # Etiqueta de transporte real para comprobar sus guards; jamás llama a OpenAI.
        if real:
            self.name, self.model = "openai", "test-model"

    def run(self, request):
        result = super().run(request)
        if request.agent_id == "writer":
            result.output = {"script": self.text}
        if request.agent_id == "research_producer":
            result.web_sources = ["https://example.invalid/demo"]
        return result


class FakeSpeech(SimulatedSynthesizer):
    def __init__(self, *, real=False, fail=()):
        super().__init__()
        self.name = "elevenlabs" if real else "simulated"
        self.fail = set(fail)
        self.calls = []

    def synthesize(self, item, idempotency_key):
        self.calls.append((item.cut_id, item.text, idempotency_key))
        if item.cut_id in self.fail:
            raise RuntimeError("SECRETO_DE_PRUEBA: no debe aparecer en registros")
        return super().synthesize(item, idempotency_key)


@pytest.fixture
def audio_project(tmp_path):
    counter = 0

    def create(*, real=False, text="Primera frase. Segunda frase. Tercera frase.", cut=True):
        nonlocal counter
        counter += 1
        registry = AgentRegistry(system_root())
        engine = WorkflowEngine(registry)
        profile = ChannelProfile(name="Pruebas locales")
        state = engine.store.create(
            ProjectState(
                title="Audio de prueba",
                root=tmp_path / f"video_{counter}",
                channel_id=profile.channel_id,
                channel_profile=profile,
            )
        )
        executor = FakeEditorial(registry, text, real)
        engine.run(
            state.root,
            "idea_producer",
            {
                "ideas": ["Prueba"],
                "audience_context": "Prueba local",
            },
            executor,
        )
        for checkpoint in ("brief", "guion"):
            state = engine.advance(state.root, executor)
            artifact = state.artifacts[engine.approval_target(state, checkpoint)]
            state = engine.record_approval(
                state.root,
                checkpoint,
                artifact.version,
                artifact.sha256,
                "Aprobación ficticia de prueba",
                state.revision,
            )
        coordinator = AudioCoordinator(registry)
        if cut:
            coordinator.cut(state.root, target_words=2)
        return coordinator, state.root, FakeSpeech(real=real)

    return create


@pytest.fixture
def visual_project(audio_project):
    def create(*, real=False):
        from produccion.orchestration.visual import VisualCoordinator

        audio, root, _ = audio_project(real=real)
        engine = WorkflowEngine(audio.registry)
        executor = FakeEditorial(audio.registry, "", real)
        engine.run(root, "visual_producer", None, executor)
        return VisualCoordinator(audio.registry), root, engine, executor

    return create


@pytest.fixture
def hito7_project(audio_project):
    def create(*, real=False, complete=True):
        audio, root, _ = audio_project(real=real)
        engine = WorkflowEngine(audio.registry)
        executor = FakeEditorial(audio.registry, "", real)
        if complete:
            for role in (
                "host_segments_writer",
                "music_producer",
                "packaging_producer",
                "metadata_producer",
            ):
                engine.run(root, role, None, executor)
        return audio.registry, root, engine, executor

    return create


@pytest.fixture
def hito8_project(audio_project):
    def create():
        audio, root, speech = audio_project()
        engine = WorkflowEngine(audio.registry)
        executor = FakeEditorial(audio.registry, "", False)
        audio.prepare(root, speech)
        audio.run(root, speech)
        engine.run(root, "visual_producer", None, executor)
        from produccion.orchestration.visual import VisualCoordinator

        VisualCoordinator(audio.registry).prepare(root)
        for role in (
            "host_segments_writer",
            "music_producer",
            "packaging_producer",
            "metadata_producer",
        ):
            engine.run(root, role, None, executor)
        return audio.registry, root, engine

    return create

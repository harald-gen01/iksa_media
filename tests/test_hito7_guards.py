"""Salidas inválidas no crean artefactos ni inventan trabajo humano."""

import pytest

from produccion.agents.executor import SimulatedExecutor
from produccion.orchestration.engine import WorkflowEngine


@pytest.mark.parametrize(
    ("role", "failure"),
    [
        ("host_segments_writer", "unknown_cut"),
        ("host_segments_writer", "intro_cut"),
        ("host_segments_writer", "camera_id"),
        ("music_producer", "missing_cut"),
        ("music_producer", "duplicate_cut"),
        ("music_producer", "scene_id"),
        ("packaging_producer", "same_phrase"),
        ("packaging_producer", "duplicate_pair"),
        ("metadata_producer", "invented_chapter"),
    ],
)
def test_invalid_output_preserves_project(hito7_project, role, failure):
    registry, root, engine, base = hito7_project(complete=False)
    if role == "metadata_producer":
        engine.run(root, "packaging_producer", None, base)

    class Invalid(SimulatedExecutor):
        def run(self, request):
            result = super().run(request)
            data = result.output
            if failure == "unknown_cut":
                data["camera_segments"][0]["linked_cut_ids"] = ["corte_999"]
            elif failure == "intro_cut":
                data["intro"]["linked_cut_ids"] = ["corte_001"]
            elif failure == "camera_id":
                data["camera_segments"][0]["segment_id"] = "camara_002"
            elif failure == "missing_cut":
                data["scenes"][-1]["cut_ids"].pop()
            elif failure == "duplicate_cut":
                data["scenes"][-1]["cut_ids"].append("corte_001")
            elif failure == "scene_id":
                data["scenes"][-1]["scene_id"] = "escena_003"
            elif failure == "same_phrase":
                data["primary"]["thumbnail_text"] = data["primary"]["title"]
            elif failure == "duplicate_pair":
                data["alternatives"][0] = data["primary"]
            else:
                data["chapters"] = [{"timestamp": "00:00", "title": "Inventado"}]
            return result

    before = (root / "project.json").read_bytes()
    with pytest.raises(ValueError, match="rechazada"):
        engine.run(root, role, None, Invalid(registry))
    assert (root / "project.json").read_bytes() == before
    state = engine.store.load(root)
    assert not any(artifact.producer == role for artifact in state.artifacts.values())


def test_hito7_requires_approved_script_and_cuts(audio_project):
    audio, root, _ = audio_project(cut=False)
    engine = WorkflowEngine(audio.registry)
    executor = SimulatedExecutor(audio.registry)
    for role in ("host_segments_writer", "music_producer", "packaging_producer"):
        with pytest.raises(ValueError, match="cortes crear"):
            engine.run(root, role, None, executor)
    with pytest.raises(ValueError, match="cortes crear"):
        engine.run(root, "metadata_producer", None, executor)
    audio.cut(root)
    with pytest.raises(ValueError, match="Falta una entrada"):
        engine.run(root, "metadata_producer", None, executor)


def test_hito7_repeat_is_byte_stable(hito7_project, monkeypatch):
    _, root, engine, executor = hito7_project()
    state = engine.store.load(root)
    before = (root / "project.json").read_bytes()
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No repetir modelo"))
    for role in (
        "host_segments_writer",
        "music_producer",
        "packaging_producer",
        "metadata_producer",
    ):
        assert engine.run(root, role, None, executor) == state
    assert (root / "project.json").read_bytes() == before


@pytest.mark.parametrize("project_real", [False, True])
def test_mixed_transport_fails_before_provider(hito7_project, project_real, monkeypatch):
    registry, root, engine, _ = hito7_project(real=project_real, complete=False)
    executor = SimulatedExecutor(registry)
    if not project_real:
        executor.name, executor.model = "openai", "test-model"
    monkeypatch.setattr(executor, "run", lambda _: pytest.fail("No llamar proveedor"))
    with pytest.raises(ValueError, match="mezclan"):
        engine.run(root, "host_segments_writer", None, executor)


def test_metadata_uses_exact_packaging_artifact(hito7_project):
    registry, root, engine, executor = hito7_project(complete=False)
    state = engine.run(root, "packaging_producer", None, executor)
    payload = engine.build_payload(state, "metadata_producer")
    assert payload["packaging"]["artifact_id"] == state.active_packaging_id
    path = root / state.artifacts[state.active_packaging_id].path
    original = path.read_bytes()
    path.write_bytes(b"alterado")
    with pytest.raises(ValueError, match="modificados"):
        engine.run(root, "metadata_producer", None, executor)
    path.write_bytes(original)

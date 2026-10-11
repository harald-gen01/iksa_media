import pytest
from pydantic import ValidationError

from produccion.agents.script_cutter import ScriptCutter
from produccion.domain.cuts import ActBoundary, CutManifest, CutterInput
from produccion.domain.fingerprints import content_hash
from produccion.domain.states import WorkflowState
from produccion.orchestration.engine import WorkflowEngine


@pytest.mark.parametrize(
    "text",
    [
        "  ¿Qué pasa?\r\nSubió 3.14 por ciento.\t¡Mira esto!  \n",
        "Uno dos tres cuatro cinco seis siete sin puntuación\n",
        "Primero.\n\nSegundo… «Tercero.»\n",
    ],
)
def test_cuts_preserve_every_byte_and_whole_sentences(text):
    source = CutterInput(
        source_id="approved",
        source_version=1,
        source_sha256=content_hash(text),
        text=text,
        target_words=2,
    )
    manifest = ScriptCutter().run(source, "a" * 64)
    restored = CutManifest.model_validate_json(manifest.model_dump_json())
    assert "".join(c.text for c in restored.cuts).encode() == text.encode()
    assert restored.total_words == len(text.split())
    assert all(c.act is None for c in restored.cuts)
    if "sin puntuación" in text:
        assert len(restored.cuts) == 1  # No romper una frase por cumplir la cuota.


def test_acts_are_metadata_not_spoken_headers():
    source = CutterInput(
        source_id="approved",
        source_version=1,
        source_sha256=content_hash("Uno. Dos.\n"),
        text="Uno. Dos.\n",
        acts=[ActBoundary(start=0, act="A"), ActBoundary(start=5, act="B")],
    )
    output = ScriptCutter().run(source, "a" * 64)
    assert [c.act for c in output.cuts] == ["A", "B"]
    assert [c.text for c in output.cuts] == ["Uno. ", "Dos.\n"]
    with pytest.raises(ValidationError):
        CutterInput.model_validate({**source.model_dump(), "acts": [{"start": 2, "act": "A"}]})


def test_cuts_transaction_reuse_and_no_replacement(audio_project):
    coordinator, root, _ = audio_project()
    state = coordinator.store.load(root)
    texts = [root / f"03_cortes/{key}.txt" for key in state.cut_ids]
    assert (
        b"".join(p.read_bytes() for p in texts)
        == (root / "02_guion/aprobado/guion_v001.txt").read_bytes()
    )
    assert coordinator.cut(root, target_words=2) == state
    assert coordinator.store.verify(root)[1] == []
    with pytest.raises(ValueError, match="fronteras"):
        coordinator.cut(root, target_words=48)
    texts[0].write_text("Texto cambiado")
    with pytest.raises(ValueError, match="modificados"):
        coordinator.cut(root, target_words=2)


def test_general_orchestrator_delegates_without_synthesizing(audio_project):
    coordinator, root, synth = audio_project(cut=False)
    engine = WorkflowEngine(coordinator.registry)
    state = engine.advance(root, None)  # No requiere un ejecutor LLM para cortar.
    assert state.stage == WorkflowState.PRODUCTION and state.active_cuts_id
    assert len(state.approvals) == 2 and synth.calls == []
    actions = [action.agent_id for action in engine.next_actions(state)]
    assert actions[:2] == ["audio_producer", "visual_producer"]
    assert engine.advance(root, None) == state


def test_cut_manifest_rejects_changed_or_reordered_text(audio_project):
    coordinator, root, _ = audio_project()
    manifest = coordinator.inputs.cuts(coordinator.store.load(root)).model_dump()
    manifest["cuts"].reverse()
    with pytest.raises(ValidationError):
        CutManifest.model_validate(manifest)


def cut_texts(text, target=47):
    source = CutterInput(
        source_id="approved", source_version=1, source_sha256=content_hash(text),
        text=text, target_words=target,
    )
    return [c.text.strip() for c in ScriptCutter().run(source, "a" * 64).cuts]


def test_a_cut_never_joins_two_sentences_with_figures():
    text = (
        "La empresa tiene recursos. Declaró 3 mil 700 millones de liquidez. "
        "También reportó mil 300 millones contratados. Ninguna cifra es un negocio. "
        "Cubre al 40 por ciento. Y es el reloj.\n"
    )
    assert cut_texts(text) == [
        "La empresa tiene recursos. Declaró 3 mil 700 millones de liquidez.",
        "También reportó mil 300 millones contratados. Ninguna cifra es un negocio.",
        "Cubre al 40 por ciento. Y es el reloj.",
    ]
    assert "".join(c + " " for c in cut_texts(text)).split() == text.split()


def test_sentences_without_figures_still_follow_only_the_word_reference():
    text = "Uno dos tres. Cuatro cinco seis. Siete ocho nueve. Diez once doce.\n"
    assert cut_texts(text) == [text.strip()]
    assert len(cut_texts(text, target=6)) == 2
    long_sentence = "Declaró " + "mucho " * 60 + "dinero en 2026.\n"
    assert cut_texts(long_sentence) == [long_sentence.strip()]

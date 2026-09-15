"""Recorrido real multiproveedor con especialistas falsos; ninguna API consumida."""

from autonomous_helpers import real_editorial
from test_asset_budget import Images
from test_production_audio import RejectInspector
from test_profile_revision import revise

from produccion.domain.audio import VoiceConfig
from produccion.integrations.elevenlabs import SimulatedSynthesizer
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.production_services import ProductionServices
from produccion.orchestration.production_targets import review_targets
from produccion.storage.audio_store import AudioStore
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.production_reviews import current_review


def test_metered_production_finishes_and_reuses_every_delivery(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch, image_model="test-image")
    synth = SimulatedSynthesizer(VoiceConfig(voice_id="test-voice", model_id="test-audio"))
    synth.name = "elevenlabs"
    images = Images()
    services = ProductionServices(inspector=RejectInspector(0))
    services.synth = lambda _: synth
    services.images = lambda: images
    runner = AutomationRunner(engine, lambda _: router, services)
    state = runner.run(root, execution="real", max_actions=100)
    assert state.automation.status == "complete"
    assert all(
        current_review(state, t).verdict == "APROBADO" for t in review_targets(state).values()
    )
    assert all(
        r.executor == "gemini" for r in router.requests if r.agent_id == "production_reviewer"
    )
    assert all(r.executor == "openai" for r in router.requests if r.agent_id == "writer")
    assert load_ledger(state).spent("images") == images.calls == 1
    assert load_ledger(state).spent("elevenlabs_characters") > 0
    assert not AudioStore(engine.store).load(state).approvals
    assert [a.checkpoint for a in state.approvals] == ["brief"]
    calls, ledger = len(router.requests), load_ledger(state)
    state = runner.run(root, execution="real", max_actions=100)
    assert load_ledger(state) == ledger and len(router.requests) == calls
    assert engine.store.verify(root)[1] == []
    previous_delivery = state.active_delivery_id
    previous_inventory = (root / "READY_FOR_EDIT/inventario.json").read_bytes()
    state, router.profile = revise(engine, state, "production_reviewer")
    assert not state.production_reviews
    state = runner.run(root, execution="real", max_actions=100)
    assert state.automation.status == "complete"
    assert state.production_reviews and len(router.requests) > calls
    archived = root / "10_manifiestos/entregas_anteriores" / previous_delivery
    assert (archived / "inventario.json").read_bytes() == previous_inventory
    assert engine.store.verify(root)[1] == []

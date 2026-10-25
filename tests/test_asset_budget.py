"""Reservas binarias: recuperación, cuota y resultados inciertos sin red."""
from types import SimpleNamespace

import pytest
from consumption_helpers import policy
from production_helpers import production_flow

from produccion.config import OPENAI_MODEL_FIELDS, Settings
from produccion.domain.automation import AutomationFailure
from produccion.domain.execution_profile import build_profile
from produccion.domain.models import ChannelProfile, ProjectState
from produccion.integrations.production_render import card
from produccion.integrations.renderer_versions import renderer_identity
from produccion.orchestration.asset_jobs import AssetJobs
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.execution_profiles import ensure_profile


class Images:
    model = "test-image"
    calls = 0
    fail = False

    def generate(self, prompt):
        self.calls += 1
        if self.fail:
            raise RuntimeError("SECRET_PROVIDER_RESPONSE")
        return card("Prueba local")


def setup_job(tmp_path):
    engine, _, _, _ = production_flow(tmp_path)
    channel = ChannelProfile(name="Prueba de imagen")
    state = engine.store.create(
        ProjectState(
            title="Prueba",
            root=tmp_path / "real",
            workflow_mode="comercial_automatico",
            channel_id=channel.channel_id,
            channel_profile=channel,
        )
    )
    settings = Settings(
        openai_model_image_generator="test-image",
        role_models={
            r: dict(
                provider="gemini" if r in ("validator", "claim_auditor") else "openai", model="test"
            )
            for r in OPENAI_MODEL_FIELDS
        },
        production_review_model="test",
    )
    ensure_profile(state, build_profile(state, engine.registry, settings), engine.store)
    state = policy(state.root)
    images = Images()
    jobs = AssetJobs(engine.store, SimpleNamespace(images=lambda: images))
    spec = dict(route="narrative_generation", target_id="visual_001", prompt="Escena sin datos")
    return engine, state, images, jobs, spec


def test_binary_response_recovery_never_repeats_generation(tmp_path, monkeypatch):
    engine, state, images, jobs, spec = setup_job(tmp_path)
    register = jobs.responses.register

    def crash(*args):
        raise RuntimeError("Interrupción local después de recibir bytes")

    monkeypatch.setattr(jobs.responses, "register", crash)
    with pytest.raises(RuntimeError):
        jobs.run(state, spec, "real")
    monkeypatch.setattr(jobs.responses, "register", register)
    state, key, response = jobs.run(engine.store.load(state.root), spec, "real")
    assert images.calls == 1 and load_ledger(state).spent("images") == 1
    assert load_ledger(state).attempts[-1].status == "received"
    again, _, _ = jobs.run(state, spec, "real")
    assert again == state and images.calls == 1
    assert engine.store.verify(state.root)[1] == []


def test_image_quota_blocks_before_generation(tmp_path):
    _, state, images, jobs, spec = setup_job(tmp_path)
    state = policy(state.root, images=0)
    with pytest.raises(AutomationFailure) as error:
        jobs.run(state, spec, "real")
    assert error.value.block.code == "BUDGET_EXHAUSTED" and images.calls == 0


def test_uncertain_image_blocks_even_explicit_retry(tmp_path):
    engine, state, images, jobs, spec = setup_job(tmp_path)
    images.fail = True
    with pytest.raises(AutomationFailure) as first_error:
        jobs.run(state, spec, "real")
    assert first_error.value.block.attempt_id
    assert "RuntimeError" in str(first_error.value)
    assert "SECRET" not in str(first_error.value)
    for _ in range(2):
        with pytest.raises(AutomationFailure) as error:
            jobs.run(engine.store.load(state.root), spec, "real", retry=True)
        assert error.value.block.code == "UNKNOWN_EXTERNAL_RESULT"
        assert "SECRET" not in str(error.value)
    assert images.calls == 1


def test_http_4xx_releases_image_reservation_with_evidence(tmp_path):
    _, state, images, jobs, spec = setup_job(tmp_path)
    RejectedRequest = type("RejectedRequest", (RuntimeError,), {"status_code": 400})
    images.generate = lambda prompt: (_ for _ in ()).throw(RejectedRequest("SECRET"))
    with pytest.raises(AutomationFailure) as error:
        jobs.run(state, spec, "real")
    attempt = load_ledger(jobs.store.load(state.root)).attempts[-1]
    assert error.value.block.code == "OUTPUT_REJECTED"
    assert attempt.status == "not_sent"
    assert attempt.resolved_by == "visual_asset_producer"
    assert "SECRET" not in str(error.value)


def test_only_local_renderers_have_cache_identity():
    assert renderer_identity("source_only") == {"renderer_version": "pdf-evidence-crop-v5"}
    assert renderer_identity("deterministic_render") == {
        "renderer_version": "declarative-render-v3"
    }
    assert renderer_identity("deterministic_render", "bars") == {
        "renderer_version": "declarative-bars-v4"
    }
    assert renderer_identity("narrative_generation") == {}


def test_thumbnail_recomposition_reuses_paid_original(tmp_path):
    engine, state, images, jobs, _ = setup_job(tmp_path)
    initial = {
        "route": "thumbnail",
        "target_id": "miniatura_youtube_v001",
        "copy": "EL COSTO REGRESA",
        "prompt": "Familia adulta y cartera vacía; sin texto.",
        "thumbnail_elements": ["familia adulta", "silueta institucional"],
    }
    state, key, response = jobs.run(state, initial, "real")
    receipt = f"asset_{key}_recibo"
    corrected = {
        **initial,
        "route": "thumbnail_recomposition",
        "round": 1,
        "source_receipt": receipt,
    }
    state, _, result = jobs.run(state, corrected, "real")

    assert images.calls == 1
    assert load_ledger(state).spent("images") == 1
    assert result["source_sha256"] == response["source_sha256"]
    assert result["details"]["source_receipt"] == receipt
    assert result["output_sha256"] != response["output_sha256"]

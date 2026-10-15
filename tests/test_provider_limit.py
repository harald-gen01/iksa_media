"""Un 429 del proveedor se cobra, detiene el flujo con un aviso claro y se retoma al reanudar."""

from autonomous_helpers import real_editorial
from music_helpers import FakeLyria, allow, deliver, music
from test_known_failures import failing

from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.known_failures import known_failure, provider_limit
from produccion.orchestration.music_coordination import commission_tracks
from produccion.storage.consumption_documents import load_ledger


class Limited(ValueError):
    def __init__(self, diagnostic):
        super().__init__("PRIVATE_REMOTE_BODY")
        self.diagnostic = diagnostic


def test_a_429_from_any_provider_is_recognized():
    assert provider_limit(Limited("gemini_http_429"))
    assert provider_limit(Limited("RateLimitError;http=429;code=insufficient_quota"))
    assert provider_limit(Limited("gemini_http_503")) is None
    assert provider_limit(Limited("RateLimitError;http=4290")) is None
    assert known_failure(Limited("gemini_http_429")) is None


def test_a_429_is_charged_blocks_and_resumes_without_manual_resolution(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 1)
    executor_run = executor.run

    def run(request):
        try:
            return executor_run(request)
        except ValueError:
            raise Limited("RateLimitError;http=429;code=insufficient_quota") from None

    executor.run = run
    runner = AutomationRunner(engine, lambda _: executor)
    state = runner.run(root, execution="real", max_actions=1)
    block = state.automation.block
    assert block.code == "PROVIDER_LIMIT" and "http=429" in block.diagnostic
    writer = [a for a in load_ledger(state).attempts if a.agent_id == "writer"]
    assert [a.status for a in writer] == ["consumed"] and len(calls) == 1
    assert "PRIVATE" not in state.model_dump_json()
    # Sin resolver nada a mano: reanudar vuelve a pedir y el cargo previo se conserva.
    state = runner.run(root, execution="real", max_actions=1)
    writer = [a for a in load_ledger(state).attempts if a.agent_id == "writer"]
    assert state.stage == "VALIDATING" and len(calls) == 2
    assert [a.status for a in writer] == ["consumed", "received"]


def test_a_429_from_lyria_stops_the_remaining_scenes(tmp_path):
    store, renderer, root, manifest, voice, _ = deliver(tmp_path)
    allow(store, root, 16)
    lyria = FakeLyria(voice, [Limited("gemini_http_429")])
    missing = commission_tracks(store, lyria, renderer, root)[2]
    assert set(missing.values()) == {"PROVIDER_LIMIT"}
    assert set(missing) == {s.scene_id for s in manifest.scenes} and len(lyria.prompts) == 1
    assert [a.status for a in music(store, root)] == ["consumed"]
    # Al volver a encargar, se piden las escenas que faltan.
    assert commission_tracks(store, FakeLyria(voice), renderer, root)[2] == {}

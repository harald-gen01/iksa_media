"""El reintento de un mismo trabajo le dice al especialista por qué se rechazó su salida."""

import json

from autonomous_helpers import real_editorial
from test_known_failures import Failed, failing

from produccion.agents.retry_note import with_rejection
from produccion.orchestration.automation import AutomationRunner
from produccion.orchestration.known_failures import rejection_note
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.consumption_receipts import work_key


class Rejected(ValueError):
    diagnostic_code = "claim_excerpt_not_literal"


class ServerDown(ValueError):
    diagnostic = "gemini_http_503"


def test_only_rejections_of_the_output_produce_a_note():
    assert rejection_note(Failed("PRIVATE_REMOTE_BODY")) == "output_schema_invalid"
    assert rejection_note(Rejected("PRIVATE_REMOTE_BODY")) == "claim_excerpt_not_literal"
    assert rejection_note(ServerDown("PRIVATE_REMOTE_BODY")) is None
    assert rejection_note(TimeoutError()) is None


def test_the_retry_carries_the_note_within_the_same_work(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 1)
    state = AutomationRunner(engine, lambda _: executor).run(root, execution="real", max_actions=1)
    first, second = calls
    assert first.retry_note is None and second.retry_note == "output_schema_invalid"
    assert work_key(first) == work_key(second)
    attempts = [a for a in load_ledger(state).attempts if a.agent_id == "writer"]
    assert [a.status for a in attempts] == ["consumed", "received"]
    # El recibo conserva la solicitud enviada, con su nota y sin texto del proveedor.
    receipt = artifact_document(state, attempts[-1].receipt_id)
    assert receipt["request"]["retry_note"] == "output_schema_invalid"
    assert "PRIVATE" not in json.dumps(receipt)


def test_a_request_without_note_keeps_its_previous_serialization(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 0)
    AutomationRunner(engine, lambda _: executor).run(root, execution="real", max_actions=1)
    assert "retry_note" not in calls[0].model_dump(mode="json")


def test_the_message_gains_previous_rejection_only_with_a_note(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 1)
    AutomationRunner(engine, lambda _: executor).run(root, execution="real", max_actions=1)
    message = json.dumps({"input": {"x": 1}})
    assert with_rejection(message, calls[0]) == message
    noted = json.loads(with_rejection(message, calls[1]))
    assert noted["input"] == {"x": 1}
    assert noted["previous_rejection"]["code"] == "output_schema_invalid"
    parts = with_rejection(["fuente"], calls[1])
    assert parts[0] == "fuente" and "output_schema_invalid" in parts[1].text

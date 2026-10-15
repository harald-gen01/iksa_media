"""El reintento de un mismo trabajo le dice al especialista por qué se rechazó su salida."""

import json

from autonomous_helpers import real_editorial
from test_known_failures import failing

from produccion.agents.retry_note import with_rejection
from produccion.orchestration.automation import AutomationRunner
from produccion.storage.authorization import artifact_document
from produccion.storage.consumption_documents import load_ledger
from produccion.storage.consumption_receipts import work_key


def test_the_retry_carries_the_note_within_the_same_work(tmp_path, monkeypatch):
    engine, root, router = real_editorial(tmp_path, monkeypatch)
    executor = router.for_role(engine.store.load(root), "writer")
    calls = failing(executor, 1)
    state = AutomationRunner(engine, lambda _: executor).run(root, execution="real", max_actions=1)
    first, second = calls
    # Sin nota, la solicitud se serializa igual que antes: recibos viejos intactos.
    assert "retry_note" not in first.model_dump(mode="json")
    assert second.retry_note == "output_schema_invalid"
    assert work_key(first) == work_key(second)
    attempts = [a for a in load_ledger(state).attempts if a.agent_id == "writer"]
    assert [a.status for a in attempts] == ["consumed", "received"]
    receipt = artifact_document(state, attempts[-1].receipt_id)
    assert receipt["request"]["retry_note"] == "output_schema_invalid"
    assert "PRIVATE" not in json.dumps(receipt)
    # El mensaje al modelo gana previous_rejection solo cuando hay nota.
    message = json.dumps({"input": {"x": 1}})
    assert with_rejection(message, first) == message
    noted = json.loads(with_rejection(message, second))
    assert noted["input"] == {"x": 1}
    assert noted["previous_rejection"]["code"] == "output_schema_invalid"
    assert "output_schema_invalid" in with_rejection(["fuente"], second)[1].text

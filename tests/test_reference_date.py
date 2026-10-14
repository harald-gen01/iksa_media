"""La fecha de referencia del proyecto es la local, no la universal."""

from datetime import datetime, timezone
from types import SimpleNamespace

from produccion.orchestration.departments import reference_date


def test_reference_date_uses_the_local_calendar_day():
    created = datetime(2026, 10, 14, 1, 18, tzinfo=timezone.utc)
    state = SimpleNamespace(created_at=created)
    assert reference_date(state) == created.astimezone().date().isoformat()
    noon = datetime(2026, 10, 14, 18, 0, tzinfo=timezone.utc)
    assert reference_date(SimpleNamespace(created_at=noon)) == noon.astimezone().date().isoformat()

import json

from produccion.domain.automation import AutomationFailure
from produccion.integrations.fetch_identity import AGENT, user_agent
from produccion.orchestration.research_feedback import canonical


def test_only_the_sec_receives_the_contact(tmp_path):
    config = tmp_path / ".produccion.json"
    assert user_agent("www.sec.gov", config) == AGENT
    config.write_text(json.dumps({"contact_email": "contacto@example.org"}))
    assert user_agent("www.sec.gov", config) == f"{AGENT} contacto@example.org"
    for host in ("example.org", "sec.gov.example.org", "notsec.gov"):
        assert user_agent(host, config) == AGENT


def test_canonical_ignores_percent_encoding_and_trailing_slash():
    plain = "https://example.org/docs/Prospectus (Approved) - June 5, 2026.pdf"
    encoded = "https://example.org/docs/Prospectus%20%28Approved%29%20-%20June%205%2C%202026.pdf"
    mixed = "https://example.org/docs/Prospectus%20(Approved)%20-%20June%205,%202026.pdf"
    assert canonical(plain) == canonical(encoded) == canonical(mixed)
    assert canonical("https://example.org/a/") == canonical("https://example.org/a")
    assert canonical("https://example.org/a") != canonical("https://example.org/b")


def test_failure_keeps_safe_diagnostic():
    failure = AutomationFailure("UNKNOWN_EXTERNAL_RESULT", "m", diagnostic="APITimeoutError")
    assert failure.block.diagnostic == "APITimeoutError"
    assert AutomationFailure("X", "m").block.diagnostic is None

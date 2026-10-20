"""Migración por rol, aislamiento de secretos y diagnóstico sin valores."""

import pytest

from produccion.config import Settings
from produccion.doctor import diagnose


def test_neutral_selection_and_legacy_fallback(tmp_path):
    (tmp_path / ".env_modelos").write_text(
        "PROVIDER_VALIDATOR=gemini\nMODEL_VALIDATOR=review-model\n"
        "OPENAI_MODEL_WRITER=author-model\nOPENAI_MODEL_VALIDATOR=old-model\n"
    )
    settings = Settings.load(tmp_path, {})
    assert settings.provider_for("validator") == "gemini"
    assert settings.model_for("validator") == "review-model"
    assert settings.provider_for("writer") == "openai"
    assert settings.model_for("writer") == "author-model"
    # El entorno no sustituye a .env_modelos.
    assert Settings.load(tmp_path, {"MODEL_VALIDATOR": "otro"}).model_for("validator") == "review-model"


@pytest.mark.parametrize(
    "data",
    [
        "PROVIDER_VALIDATOR=gemini",
        "MODEL_VALIDATOR=test",
        "PROVIDER_VALIDATOR=secret-unknown\nMODEL_VALIDATOR=test",
    ],
)
def test_incomplete_or_unknown_provider_has_safe_error(tmp_path, data):
    (tmp_path / ".env_modelos").write_text(data)
    with pytest.raises(ValueError) as error:
        Settings.load(tmp_path, {})
    assert "secret-unknown" not in str(error.value)


def test_secret_only_in_env_and_explicit_empty_wins(tmp_path):
    (tmp_path / ".env_modelos").write_text("GEMINI_API_KEY=wrong-file")
    assert Settings.load(tmp_path, {}).gemini_api_key is None
    (tmp_path / ".env").write_text("GEMINI_API_KEY=private-secret")
    assert "private-secret" not in repr(Settings.load(tmp_path, {}))
    assert Settings.load(tmp_path, {"GEMINI_API_KEY": ""}).gemini_api_key is None


def test_doctor_reports_selected_gemini_without_values(tmp_path, monkeypatch):
    settings = Settings(role_models={"validator": {"provider": "gemini", "model": "private-model"}})
    monkeypatch.setattr(Settings, "load", lambda _: settings)
    checks = diagnose(tmp_path)
    gemini = next(check for check in checks if check.name == "Gemini")
    assert "GEMINI_API_KEY" in gemini.detail
    assert "private-model" not in repr(checks)

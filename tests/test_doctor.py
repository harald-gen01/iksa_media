import pytest
from typer.testing import CliRunner

from produccion import cli, doctor
from produccion.config import Settings


@pytest.fixture
def local_system(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").touch()
    (tmp_path / "AGENTS.md").touch()
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "pyvenv.cfg").touch()
    ffmpeg = tmp_path / ".venv" / "ffmpeg-test"
    ffmpeg.touch()
    monkeypatch.setattr(cli, "system_root", lambda: tmp_path)
    monkeypatch.setattr(doctor.sys, "prefix", str(tmp_path / ".venv"))
    monkeypatch.setattr(doctor, "get_ffmpeg_exe", lambda: str(ffmpeg))
    monkeypatch.setattr(doctor, "get_ffmpeg_version", lambda: "test")
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
    return tmp_path


def test_doctor_without_credentials(local_system):
    result = CliRunner().invoke(cli.app, ["doctor"])
    assert result.exit_code == 0, result.output
    assert result.output.count("opcional no configurado") == 2
    assert not list(local_system.glob(".doctor-*"))


def test_doctor_does_not_expose_configuration(local_system):
    model_fields = {
        "openai_model_idea_producer",
        "openai_model_research_producer",
        "openai_model_writer",
        "openai_model_validator",
        "openai_model_claim_auditor",
        "openai_model_visual_producer",
        "openai_model_host_segments_writer",
        "openai_model_music_producer",
        "openai_model_packaging_producer",
        "openai_model_metadata_producer",
        "openai_model_image_generator",
        "elevenlabs_model_id",
    }
    (local_system / ".env").write_text(
        "\n".join(
            f"{field.upper()}=private-{field}"
            for field in Settings.model_fields
            if field not in model_fields
        )
    )
    (local_system / ".env_modelos").write_text(
        "\n".join(f"{field.upper()}=private-{field}" for field in model_fields)
    )
    result = CliRunner().invoke(cli.app, ["doctor"])
    assert result.exit_code == 0
    assert "private-" not in result.output
    assert result.output.count("conexión no verificada") == 2


def test_environment_overrides_only_system_dotenv(local_system, monkeypatch, tmp_path):
    (local_system / ".env").write_text(
        "OPENAI_API_KEY=file-secret\nOPENAI_MODEL_IDEA_PRODUCER=wrong-file"
    )
    (local_system / ".env_modelos").write_text("OPENAI_MODEL_IDEA_PRODUCER=file-model")
    elsewhere = tmp_path / "video"
    elsewhere.mkdir()
    (elsewhere / ".env_modelos").write_text("OPENAI_MODEL_IDEA_PRODUCER=unrelated-model")
    monkeypatch.chdir(elsewhere)
    settings = Settings.load(local_system, {"OPENAI_API_KEY": "environment-secret"})
    assert settings.openai_api_key.get_secret_value() == "environment-secret"
    assert settings.model_for("idea_producer") == "file-model"
    assert "environment-secret" not in repr(settings)


@pytest.mark.parametrize(
    "failure", ["python", "venv", "ffmpeg", "write", "dotenv", "dotenv_models"]
)
def test_doctor_reports_local_failures(local_system, monkeypatch, failure):
    if failure == "python":
        monkeypatch.setattr(doctor.sys, "version_info", (3, 12, 0))
    elif failure == "venv":
        monkeypatch.setattr(doctor.sys, "prefix", doctor.sys.base_prefix)
    elif failure == "ffmpeg":
        monkeypatch.setattr(doctor, "get_ffmpeg_exe", lambda: "/bin/false")
    elif failure == "write":

        def denied(**kwargs):
            raise PermissionError("sensitive-value")

        monkeypatch.setattr(doctor, "TemporaryFile", denied)
    elif failure == "dotenv":
        (local_system / ".env").write_bytes(b"\xff")
    else:
        (local_system / ".env_modelos").write_bytes(b"\xff")
    result = CliRunner().invoke(cli.app, ["doctor"])
    assert result.exit_code == 1
    assert "error |" in result.output
    assert "sensitive-value" not in result.output


def test_cli_help():
    result = CliRunner().invoke(cli.app, ["--help"])
    assert result.exit_code == 0
    assert "doctor" in result.output

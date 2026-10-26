"""Política canónica única y registro automático sin proveedores."""

import pytest
from typer.testing import CliRunner

from produccion.cli import app
from produccion.default_consumption import canonical_limits
from produccion.domain.models import ChannelProfile
from produccion.storage.channel_store import ChannelStore
from produccion.storage.consumption_documents import load_policy
from produccion.storage.project_store import ProjectStore

EXPECTED = {
    "providers": ["openai", "gemini", "elevenlabs"],
    "openai_calls": 100,
    "gemini_calls": 150,
    "elevenlabs_characters": 20000,
    "images": 50,
    "music_tracks": 16,
    "max_attempts_per_work": 10,
    "max_resource_revisions": 6,
    "provider_terms_accepted": True,
}


def test_canonical_policy_matches_approved_limits():
    assert canonical_limits().model_dump(mode="json") == EXPECTED


def test_canonical_policy_requires_unique_marked_json(tmp_path):
    docs = tmp_path / "arquitectura"
    docs.mkdir()
    path = docs / "consumo_automatico.md"
    path.write_text("Sin política", encoding="utf-8")
    with pytest.raises(ValueError, match="marcadores únicos"):
        canonical_limits(tmp_path)

    path.write_text(
        "<!-- CONSUMPTION_POLICY_CANONICAL_START -->\n```json\nno-json\n```\n"
        "<!-- CONSUMPTION_POLICY_CANONICAL_END -->\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="JSON válido"):
        canonical_limits(tmp_path)


def test_commercial_project_cli_registers_policy_once(tmp_path):
    channel = tmp_path / "canal.json"
    ChannelStore().create(channel, ChannelProfile(name="Canal de prueba"))
    root = tmp_path / "video"
    args = [
        "proyecto", "crear", "--ruta", str(root), "--titulo", "Video",
        "--perfil", str(channel), "--modo", "comercial_automatico",
    ]
    runner = CliRunner()
    assert runner.invoke(app, args).exit_code == 0
    state = ProjectStore().load(root)
    assert load_policy(state).limits.model_dump(mode="json") == EXPECTED
    revision = state.revision
    assert runner.invoke(app, args).exit_code == 0
    assert ProjectStore().load(root).revision == revision


def test_supervised_project_does_not_register_policy(tmp_path):
    channel = tmp_path / "canal.json"
    ChannelStore().create(channel, ChannelProfile(name="Canal de prueba"))
    root = tmp_path / "video"
    result = CliRunner().invoke(
        app,
        [
            "proyecto", "crear", "--ruta", str(root), "--titulo", "Video",
            "--perfil", str(channel),
        ],
    )
    assert result.exit_code == 0
    assert load_policy(ProjectStore().load(root)) is None

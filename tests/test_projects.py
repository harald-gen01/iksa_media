import json
import subprocess
import sys

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from produccion.cli import app
from produccion.domain.layout import DIRECTORIES
from produccion.domain.models import ApprovalRecord, ArtifactRecord, ChannelProfile, ProjectState
from produccion.domain.states import WorkflowState
from produccion.storage import files
from produccion.storage.channel_store import ChannelStore
from produccion.storage.event_log import EventLog
from produccion.storage.files import file_lock
from produccion.storage.project_store import EVENTS, JOURNAL, LOCK, ProjectStore


@pytest.fixture
def state(tmp_path):
    profile = ChannelProfile(name="Canal de prueba")
    return ProjectState(
        title="Video de prueba",
        root=tmp_path / "video",
        channel_id=profile.channel_id,
        channel_profile=profile,
    )


def test_create_layout_repeat_and_read_only(state):
    store = ProjectStore()
    created = store.create(state)
    root = created.root
    for directory in DIRECTORIES:
        assert (root / directory).is_dir()
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}
    repeated = state.model_copy(update={"title": "No debe reemplazar"})
    assert store.create(repeated) == created
    assert store.load(root) == created
    assert store.verify(root) == (created, [])
    after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}
    assert before == after
    assert len(EventLog(root / EVENTS).read()) == 1


def test_read_in_new_process(state):
    ProjectStore().create(state)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "produccion",
            "proyecto",
            "estado",
            "--ruta",
            str(state.root),
            "--json",
        ],
        capture_output=True,
        text=True,
        cwd="/tmp",
        check=True,
    )
    data = json.loads(result.stdout)
    assert data["project_id"] == str(state.project_id)
    assert data["stage"] == "IDEA"


def test_relative_root_and_missing_profile_do_not_create(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["proyecto", "crear", "--ruta", "relative", "--titulo", "Demo"])
    assert result.exit_code == 1
    assert not (tmp_path / "relative").exists()
    result = runner.invoke(
        app,
        [
            "proyecto",
            "crear",
            "--ruta",
            str(tmp_path / "missing"),
            "--titulo",
            "Demo",
        ],
    )
    assert result.exit_code == 1
    assert "--perfil" in result.output
    assert not (tmp_path / "missing").exists()


def test_existing_nonempty_requires_option_and_keeps_contents(state):
    state.root.mkdir()
    original = state.root / "apuntes.txt"
    original.write_text("Conservar")
    store = ProjectStore()
    with pytest.raises(ValueError, match="no vacía"):
        store.create(state)
    assert not (state.root / "project.json").exists()
    store.create(state, allow_nonempty=True)
    assert original.read_text() == "Conservar"


@pytest.mark.parametrize("relative", ["04_audio", "10_manifiestos", "project.json"])
def test_symlink_cannot_escape_project(state, tmp_path, relative):
    state.root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (state.root / relative).symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="simbólico"):
        ProjectStore().create(state, allow_nonempty=True)
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize(
    "path", ["../escape.txt", "/tmp/escape.txt", "04_audio/../x", "project.json"]
)
def test_artifact_path_restrictions(path):
    with pytest.raises(ValidationError):
        ArtifactRecord(path=path, kind="audio", producer="audio_producer")


def test_schema_and_channel_mismatch(state):
    data = state.model_dump()
    with pytest.raises(ValidationError):
        ProjectState.model_validate({**data, "schema_version": 99})
    with pytest.raises(ValidationError):
        ProjectState.model_validate({**data, "channel_id": ChannelProfile(name="Otro").channel_id})
    with pytest.raises(ValidationError):
        ProjectState.model_validate({**data, "validator_round": 4})


def test_save_revision_noop_and_stale_writer(state):
    store = ProjectStore()
    store.create(state)
    assert store.save(state, expected_revision=0).revision == 0
    changed = state.model_copy(update={"stage": WorkflowState.RESEARCH})
    saved = store.save(changed, expected_revision=0)
    assert saved.revision == 1
    with pytest.raises(ValueError, match="revisión"):
        store.save(state, expected_revision=0)
    assert store.load(state.root) == saved
    assert len(EventLog(state.root / EVENTS).read()) == 2


def test_manifest_tampering_detected(state):
    store = ProjectStore()
    store.create(state)
    manifest = state.root / "project.json"
    data = json.loads(manifest.read_text())
    data["title"] = "Edición manual"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="modificado"):
        store.load(state.root)


def test_missing_changed_and_pending_artifacts(state):
    store = ProjectStore()
    store.create(state)
    path = state.root / "01_investigacion/brief_v1.md"
    path.write_text("Evidencia")
    state.artifacts["brief_v1"] = ArtifactRecord(
        path="01_investigacion/brief_v1.md",
        kind="brief",
        producer="research_producer",
        status="produced",
        sha256=store.file_digest(path),
    )
    state.artifacts["audio_v1"] = ArtifactRecord(
        path="04_audio/corte_001.mp3",
        kind="audio",
        producer="audio_producer",
    )
    store.save(state, 0)
    assert store.verify(state.root)[1] == []
    path.write_text("Cambiado")
    assert "modificado" in store.verify(state.root)[1][0]
    path.unlink()
    result = CliRunner().invoke(app, ["proyecto", "verificar", "--ruta", str(state.root)])
    assert result.exit_code == 1
    assert "Falta archivo: 01_investigacion/brief_v1.md" in result.output
    assert "1 artefactos pendientes" in result.output


def test_atomic_failure_preserves_old_bytes(tmp_path, monkeypatch):
    target = tmp_path / "state.json"
    target.write_bytes(b"old")

    def fail(*args):
        raise OSError("simulated interruption")

    monkeypatch.setattr(files.os, "replace", fail)
    with pytest.raises(OSError):
        files.atomic_write(target, b"new")
    assert target.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize(
    "phase", ["before_manifest", "after_manifest", "after_event", "partial_event"]
)
def test_interrupted_transaction_recovers_once(state, monkeypatch, phase):
    store = ProjectStore()
    store.create(state)
    candidate = state.model_copy(update={"stage": WorkflowState.RESEARCH})
    original_commit = store._commit
    original_append = EventLog.append

    def interrupt_commit(*args):
        raise OSError("interrupted")

    def interrupt_append(log, event):
        if phase == "after_event":
            original_append(log, event)
        if phase == "partial_event":
            with log.path.open("ab") as stream:
                stream.write(event.model_dump_json().encode()[:30])
        raise OSError("interrupted")

    if phase == "before_manifest":
        monkeypatch.setattr(store, "_commit", interrupt_commit)
    else:
        monkeypatch.setattr(EventLog, "append", interrupt_append)
    with pytest.raises(OSError):
        store.save(candidate, 0)
    assert (state.root / JOURNAL).exists()
    with pytest.raises(ValueError, match="interrumpida"):
        store.load(state.root)
    monkeypatch.setattr(store, "_commit", original_commit)
    monkeypatch.setattr(EventLog, "append", original_append)
    recovered = store.recover(state.root)
    assert recovered.revision == 1
    assert recovered.stage == WorkflowState.RESEARCH
    assert store.recover(state.root) == recovered
    assert len(EventLog(state.root / EVENTS).read()) == 2


def test_interrupted_creation_recovers(state, monkeypatch):
    store = ProjectStore()
    original = store._commit

    def fail(*args):
        raise OSError("interruption")

    monkeypatch.setattr(store, "_commit", fail)
    with pytest.raises(OSError):
        store.create(state)
    monkeypatch.setattr(store, "_commit", original)
    assert store.recover(state.root).project_id == state.project_id
    assert store.verify(state.root)[1] == []


def test_concurrent_process_cannot_write(state):
    ProjectStore().create(state)
    with file_lock(state.root / LOCK):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "produccion",
                "proyecto",
                "recuperar",
                "--ruta",
                str(state.root),
            ],
            capture_output=True,
            text=True,
            cwd="/tmp",
        )
    assert result.returncode == 1
    assert "Otro proceso" in result.stderr


def test_channels_renamed_and_snapshots_preserved(tmp_path):
    channels = ChannelStore()
    store = ProjectStore()
    path = tmp_path / "perfil.json"
    profile = channels.create(path, ChannelProfile(name="Nombre original"))
    first = store.create(
        ProjectState(
            title="Primero",
            root=tmp_path / "first",
            channel_id=profile.channel_id,
            channel_profile=profile,
        )
    )
    before = (first.root / "project.json").read_bytes()
    renamed = channels.rename(path, "Nombre nuevo")
    assert renamed.channel_id == profile.channel_id
    assert renamed.version == 2
    assert channels.rename(path, "Nombre nuevo") == renamed
    assert (first.root / "project.json").read_bytes() == before
    assert store.load(first.root).channel_profile.name == "Nombre original"
    second_profile = ChannelProfile(name="Otro canal")
    second = store.create(
        ProjectState(
            title="Segundo",
            root=tmp_path / "second",
            channel_id=second_profile.channel_id,
            channel_profile=second_profile,
        )
    )
    assert first.channel_id != second.channel_id
    with pytest.raises(ValueError, match="perfil"):
        store.save(first.model_copy(update={"channel_profile": renamed}), 0)


def test_cli_channel_project_flow(tmp_path):
    runner = CliRunner()
    profile = tmp_path / "perfil.json"
    result = runner.invoke(
        app,
        [
            "canal",
            "crear",
            "--archivo",
            str(profile),
            "--nombre",
            "Canal demo",
            "--regla",
            "No inventar",
            "--tono",
            "Conversacional",
        ],
    )
    assert result.exit_code == 0, result.output
    result = runner.invoke(
        app,
        [
            "proyecto",
            "crear",
            "--ruta",
            str(tmp_path / "video"),
            "--titulo",
            "Demo",
            "--perfil",
            str(profile),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Etapa: IDEA" in result.output
    result = runner.invoke(
        app,
        [
            "canal",
            "renombrar",
            "--archivo",
            str(profile),
            "--nombre",
            "Nuevo",
        ],
    )
    assert result.exit_code == 0, result.output


def test_approved_artifact_and_approval_cannot_be_replaced(state):
    store = ProjectStore()
    store.create(state)
    artifact_path = state.root / "01_investigacion/brief_v1.md"
    artifact_path.write_text("Brief aprobado")
    sha = store.file_digest(artifact_path)
    state.artifacts["brief_v1"] = ArtifactRecord(
        path="01_investigacion/brief_v1.md",
        kind="brief",
        producer="research_producer",
        status="approved",
        sha256=sha,
    )
    state.approvals.append(
        ApprovalRecord(
            checkpoint="brief",
            artifact_id="brief_v1",
            version=1,
            sha256=sha,
            approved_by="usuario",
        )
    )
    saved = store.save(state, 0)
    replacement = saved.model_copy(deep=True)
    replacement.artifacts["brief_v1"].producer = "otro"
    with pytest.raises(ValueError, match="aprobado"):
        store.save(replacement, 1)
    replacement = saved.model_copy(update={"approvals": []})
    with pytest.raises(ValueError, match="aprobaciones"):
        store.save(replacement, 1)


def test_stage_graph_and_checkpoint_are_enforced(state):
    store = ProjectStore()
    store.create(state)
    with pytest.raises(ValueError, match="Transición"):
        store.save(state.model_copy(update={"stage": WorkflowState.PRODUCTION}), 0)
    state.stage = WorkflowState.RESEARCH
    state = store.save(state, 0)
    state.stage = WorkflowState.AWAITING_BRIEF_APPROVAL
    state = store.save(state, 1)
    state.stage = WorkflowState.WRITING
    with pytest.raises(ValueError, match="aprobación"):
        store.save(state, 2)


def test_recovery_refuses_unrelated_event_tail(state, monkeypatch):
    store = ProjectStore()
    store.create(state)
    original = EventLog.append

    def fail(*args):
        raise OSError("interrupted")

    monkeypatch.setattr(EventLog, "append", fail)
    with pytest.raises(OSError):
        store.save(state.model_copy(update={"title": "Nuevo"}), 0)
    monkeypatch.setattr(EventLog, "append", original)
    with (state.root / EVENTS).open("ab") as stream:
        stream.write(b"unexpected contents")
    before = (state.root / EVENTS).read_bytes()
    with pytest.raises(ValueError, match="desconocida"):
        store.recover(state.root)
    assert (state.root / EVENTS).read_bytes() == before

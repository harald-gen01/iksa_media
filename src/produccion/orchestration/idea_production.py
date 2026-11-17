"""Producir un video desde una idea: crear el proyecto y correr hasta terminar o bloquear."""

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import Field

from produccion.agents.contracts import IdeaInput
from produccion.config import system_root
from produccion.default_consumption import ensure_canonical_policy
from produccion.domain.models import ArtifactRecord, MusicMode, ProjectState, Record, Text
from produccion.domain.workflow_mode import WorkflowMode
from produccion.orchestration.departments import USER_IDEA
from produccion.orchestration.music_library import library_root
from produccion.storage.channel_store import ChannelStore
from produccion.storage.files import atomic_write
from produccion.storage.project_store import digest

CONFIG = ".produccion.json"
RUNS = 10


class ProductionDefaults(Record):
    """Configuración inicial reusable; no contiene secretos."""

    projects_root: Path
    channel_profile: Path
    audience_context: Text
    execution: Literal["real", "simulada"] = "real"
    max_actions: int = Field(default=1000, ge=1, le=1000)
    contact_email: str | None = Field(default=None, pattern=r"^[^@\s]+@[^@\s]+$")
    music: MusicMode = "ninguna"
    audio_library: Path | None = None


def load_defaults(path=None):
    path = Path(path or system_root() / CONFIG)
    if not path.exists():
        raise ValueError("Falta la configuración inicial; ejecuta primero «produccion configurar».")
    return ProductionDefaults.model_validate_json(path.read_bytes())


def save_defaults(defaults, path=None):
    root = defaults.projects_root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError("La carpeta de proyectos no existe.")
    if root == system_root() or system_root() in root.parents:
        raise ValueError("Los proyectos de video no pueden vivir dentro del repositorio del motor.")
    if defaults.audio_library is not None:
        library_root(defaults.audio_library)
    ChannelStore().load(defaults.channel_profile)
    atomic_write(Path(path or system_root() / CONFIG), defaults.model_dump_json(indent=2).encode())
    return defaults


def slug(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()
    return "-".join(re.findall(r"[a-z0-9]+", plain)[:6])[:48] or "video"


def read_idea(text=None, file=None, context=None):
    """Acepta texto libre o un archivo; un JSON con `ideas` se usa tal como viene."""
    if (text is None) == (file is None):
        raise ValueError("Indica la idea con --idea o con --archivo, no ambas.")
    if file is not None:
        text = Path(file).read_text(encoding="utf-8").strip()
        try:
            document = json.loads(text)
        except ValueError:
            document = None
        if isinstance(document, dict) and "ideas" in document:
            return IdeaInput.model_validate({"audience_context": context, **document})
    return IdeaInput(ideas=[text], audience_context=context)


def reserve_folder(defaults, title, now=None):
    """Crea una carpeta nueva y exclusiva dentro de la raíz autorizada."""
    root = defaults.projects_root.expanduser().resolve()
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    folder = root / f"{stamp}-{slug(title)}"
    if folder.parent != root:
        raise ValueError("La carpeta del video debe quedar dentro de la raíz de proyectos.")
    try:
        folder.mkdir()
    except FileExistsError:
        raise ValueError("Ya existe una carpeta con ese nombre; vuelve a intentar.") from None
    return folder


def start_project(engine, defaults, idea, title, *, pin_profile, now=None, music=None):
    """Deja el proyecto listo para el corredor: manifiesto, política, idea y perfil.

    La música elegida para el video queda en el proyecto para usarse al reanudar.
    """
    folder = reserve_folder(defaults, title, now)
    channel = ChannelStore().load(defaults.channel_profile)
    state = engine.store.create(
        ProjectState(
            title=title,
            root=folder,
            channel_id=channel.channel_id,
            channel_profile=channel,
            workflow_mode=WorkflowMode.COMMERCIAL,
            music_mode=music or defaults.music,
        )
    )
    ensure_canonical_policy(state.root, store=engine.store)
    (state.root / "idea").mkdir(exist_ok=True)
    payload = idea.model_dump(mode="json")
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    # Se registra con hash para que el investigador reciba el documento sin cambios.
    state = engine.store.load(state.root)
    state.artifacts[USER_IDEA] = ArtifactRecord(
        path="idea/idea.json", kind="user_idea", status="produced",
        sha256=digest(content.encode()), producer="usuario",
    )
    engine.store.save(state, state.revision, generated_files={"idea/idea.json": content})
    if pin_profile:
        pin_profile(engine.store.load(state.root))
    return state.root, payload


def run_until_done(runner, root, execution, max_actions, payload=None):
    """Repite el corredor mientras solo se haya agotado el límite de acciones."""
    state = None
    for _ in range(RUNS):
        state = runner.run(
            root, execution=execution, max_actions=max_actions, initial_input=payload
        )
        payload = None
        if state.automation.status != "idle" or state.automation.reason != "ACTION_LIMIT":
            break
    return state


def pending_idea(state):
    """Entrada guardada de un proyecto que aún no ejecutó Idea Producer."""
    path = state.root / "idea" / "idea.json"
    if state.stage.value != "IDEA" or not path.exists():
        return None
    return IdeaInput.model_validate_json(path.read_bytes()).model_dump(mode="json")

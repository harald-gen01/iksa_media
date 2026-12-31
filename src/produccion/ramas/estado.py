"""Manifiesto propio de una rama dentro del video; nunca escribe en project.json."""

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field

from produccion.domain.consumption import ConsumptionLedger, ConsumptionPolicy
from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import absolute_root, contained_path
from produccion.domain.models import Digest, Record, Text, utc_now
from produccion.domain.states import WorkflowState
from produccion.ramas.perfil import BranchProfile
from produccion.ramas.plataforma import Platform
from produccion.storage.files import atomic_write, file_lock

MANIFEST = "rama.json"
LOCK = ".rama.lock"
DELIVERED = {
    WorkflowState.READY_FOR_EDIT,
    WorkflowState.EDITING_BY_USER,
    WorkflowState.READY_TO_PUBLISH,
    WorkflowState.PUBLISHED_BY_USER,
}


class BranchArtifact(Record):
    path: Text
    kind: Text
    sha256: Digest


class BranchState(Record):
    schema_version: Literal[1] = 1
    platform_id: Text
    video_root: Text
    project_id: UUID
    channel_id: UUID
    execution: Literal["real", "simulada"]
    # Reglas, formato, límites y perfil vigentes, cada uno con su hash.
    platform_sha256: dict[str, Digest]
    profile: BranchProfile
    profile_sha256: Digest
    policies: list[ConsumptionPolicy] = Field(min_length=1)
    ledger: ConsumptionLedger
    artifacts: dict[str, BranchArtifact] = Field(default_factory=dict)
    youtube_url: Text | None = None  # Video completo que el post enlaza.
    revision: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)


def branch_root(video_root: Path, platform_id: str) -> Path:
    return absolute_root(video_root) / "ramas" / platform_id


def platform_policy(project_id, platform: Platform, previous=None) -> ConsumptionPolicy:
    # Igual que YouTube registra la política canónica al crear el video.
    return ConsumptionPolicy(
        project_id=project_id,
        version=previous.version + 1 if previous else 1,
        previous_id=f"politica_v{previous.version:03d}" if previous else None,
        previous_sha256=fingerprint(previous) if previous else None,
        limits=platform.limits,
        registered_by="configuracion_automatica",
        reason=f"Límites de ramas/{platform.platform_id}/limites.json "
        f"({platform.sha256['limites.json'][:12]})",
    )


class BranchStore:
    def load(self, video_root: Path, platform_id: str) -> BranchState:
        path = branch_root(video_root, platform_id) / MANIFEST
        if not path.is_file():
            raise ValueError(f"La rama {platform_id} todavía no existe en este video.")
        return BranchState.model_validate_json(path.read_bytes())

    def open(self, project, platform: Platform, profile, profile_sha256, execution):
        """Crea o reanuda la rama con la plataforma y el perfil vigentes."""
        if project.stage not in DELIVERED:
            raise ValueError(
                "La rama YouTube del video no está en READY_FOR_EDIT; la rama no arranca."
            )
        root = branch_root(Path(project.root), platform.platform_id)
        root.mkdir(parents=True, exist_ok=True)
        with file_lock(root / LOCK):
            path = root / MANIFEST
            if path.is_file():
                state = BranchState.model_validate_json(path.read_bytes())
                if (state.project_id, state.channel_id) != (project.project_id, project.channel_id):
                    raise ValueError("La rama pertenece a otro video o canal.")
                if state.execution != execution:
                    raise ValueError("No se mezcla ejecución simulada y real en una misma rama.")
                current = (platform.sha256, profile_sha256)
                if (state.platform_sha256, state.profile_sha256) == current:
                    return state
                # El perfil vigente queda con su hash; los recibos anteriores no cambian.
                state.profile, state.profile_sha256 = profile, profile_sha256
                state.platform_sha256 = platform.sha256
                previous = state.policies[-1]
                if previous.limits != platform.limits:
                    state.policies.append(platform_policy(project.project_id, platform, previous))
                state.revision += 1
            else:
                state = BranchState(
                    platform_id=platform.platform_id,
                    video_root=str(absolute_root(Path(project.root))),
                    project_id=project.project_id,
                    channel_id=project.channel_id,
                    execution=execution,
                    platform_sha256=platform.sha256,
                    profile=profile,
                    profile_sha256=profile_sha256,
                    policies=[platform_policy(project.project_id, platform)],
                    ledger=ConsumptionLedger(project_id=project.project_id),
                )
            atomic_write(path, state.model_dump_json(indent=2).encode() + b"\n")
            return state

    def root(self, state: BranchState) -> Path:
        return branch_root(Path(state.video_root), state.platform_id)

    def save(self, state: BranchState) -> BranchState:
        root = self.root(state)
        with file_lock(root / LOCK):
            current = BranchState.model_validate_json((root / MANIFEST).read_bytes())
            if current.revision != state.revision:
                raise ValueError("Otro proceso cambió la rama; vuelve a ejecutar el comando.")
            state.revision += 1
            atomic_write(root / MANIFEST, state.model_dump_json(indent=2).encode() + b"\n")
        return state

    def write(self, state, key, relative, kind, data: bytes) -> BranchState:
        """Escribe un archivo dentro de la rama y lo registra con su hash."""
        path = contained_path(self.root(state), relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(path, data)
        digest = hashlib.sha256(data).hexdigest()
        state.artifacts[key] = BranchArtifact(path=relative, kind=kind, sha256=digest)
        return self.save(state)

    def read(self, state, key) -> bytes:
        artifact = state.artifacts[key]
        data = contained_path(self.root(state), artifact.path).read_bytes()
        if hashlib.sha256(data).hexdigest() != artifact.sha256:
            raise ValueError(f"{artifact.path} cambió después de registrarse.")
        return data

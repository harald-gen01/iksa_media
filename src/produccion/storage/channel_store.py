from pathlib import Path

from produccion.domain.layout import absolute_root
from produccion.domain.models import ChannelProfile
from produccion.storage.files import atomic_write, file_lock


class ChannelStore:
    def load(self, path: Path) -> ChannelProfile:
        path = absolute_root(path)
        return ChannelProfile.model_validate_json(path.read_bytes())

    def create(self, path: Path, profile: ChannelProfile) -> ChannelProfile:
        path = absolute_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with file_lock(path.with_name(f".{path.name}.lock")):
            if path.exists():
                raise ValueError("El perfil ya existe; usa canal renombrar para cambiar su nombre.")
            atomic_write(path, profile.model_dump_json(indent=2).encode() + b"\n")
        return profile

    def rename(self, path: Path, name: str) -> ChannelProfile:
        path = absolute_root(path)
        with file_lock(path.with_name(f".{path.name}.lock")):
            profile = self.load(path)
            if profile.name == name.strip():
                return profile
            updated = ChannelProfile.model_validate(
                {
                    **profile.model_dump(),
                    "name": name,
                    "version": profile.version + 1,
                }
            )
            atomic_write(path, updated.model_dump_json(indent=2).encode() + b"\n")
            return updated

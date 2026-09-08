import os
from pathlib import Path

from produccion.domain.models import ProjectEvent
from produccion.storage.files import sync_directory


class EventLog:
    """El llamador debe mantener el bloqueo exclusivo del proyecto al agregar."""

    def __init__(self, path: Path):
        self.path = path

    def read(self) -> list[ProjectEvent]:
        if not self.path.exists():
            return []
        data = self.path.read_bytes()
        if data and not data.endswith(b"\n"):
            raise ValueError("Bitácora incompleta; ejecutar proyecto recuperar.")
        events = [ProjectEvent.model_validate_json(line) for line in data.splitlines()]
        if len({e.event_id for e in events}) != len(events):
            raise ValueError("La bitácora contiene IDs duplicados.")
        return events

    def append(self, event: ProjectEvent) -> None:
        encoded = event.model_dump_json().encode() + b"\n"
        data = self.path.read_bytes() if self.path.exists() else b""
        complete_end = data.rfind(b"\n") + 1
        tail = data[complete_end:]
        # Solo reparar el prefijo verificable de la transacción pendiente.
        if tail and not encoded.startswith(tail):
            raise ValueError("Cola de bitácora desconocida; se requiere revisión manual.")
        events = [
            ProjectEvent.model_validate_json(line) for line in data[:complete_end].splitlines()
        ]
        for previous in events:
            if previous.event_id == event.event_id:
                if previous != event or tail:
                    raise ValueError("Conflicto en el evento existente.")
                return
        if event.revision != len(events):
            raise ValueError("Secuencia de revisiones inválida en la bitácora.")
        with self.path.open("r+b" if self.path.exists() else "w+b") as stream:
            stream.seek(complete_end)
            stream.truncate()
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        sync_directory(self.path.parent)

"""Una síntesis real aislada con recuperación mediante las herramientas del motor."""

import json
from types import SimpleNamespace
from uuid import uuid4

from produccion.domain.audio import (
    AudioBatch,
    AudioItem,
    AudioManifest,
    AudioRecord,
    ConsumptionApproval,
)
from produccion.domain.fingerprints import content_hash, fingerprint
from produccion.domain.layout import absolute_root, contained_path
from produccion.storage.audio_attempts import AudioAttempts
from produccion.storage.files import atomic_write, file_lock

MANIFEST = "10_manifiestos/prueba_adaptador.json"


def save_probe(path, data, manifest):
    data["manifest"] = manifest.model_dump(mode="json")
    atomic_write(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def run_probe(source, destination, synth, instructions_hash, actor, confirm, *, interrupt=False):
    """La confirmación recibe un preflight. Repetir solo recupera; nunca reintenta."""
    source = absolute_root(source)
    if destination.is_symlink():
        raise ValueError("La salida no puede ser un enlace simbólico.")
    root = absolute_root(destination)
    text = source.read_bytes().decode("utf-8")
    if not text.strip() or len(text) > 500:
        raise ValueError("La prueba admite un TXT no vacío de hasta 500 caracteres.")
    if synth.name != "elevenlabs":
        raise ValueError("Esta prueba requiere el adaptador ElevenLabs.")
    root.mkdir(parents=True, exist_ok=True)
    with file_lock(contained_path(root, ".prueba.lock")):
        path = contained_path(root, MANIFEST)
        if path.exists():
            data = json.loads(path.read_bytes())
            manifest = AudioManifest.model_validate(data["manifest"])
            if (
                len(manifest.batch.items) != 1
                or manifest.batch.backend != "elevenlabs"
                or data["source"] != str(source)
                or data["source_sha256"] != content_hash(text)
                or manifest.batch.items[0].text != text
                or manifest.batch.voice != synth.voice
                or manifest.batch.instruction_sha256 != instructions_hash
            ):
                raise ValueError("La entrada o configuración cambió; conserva la prueba anterior.")
        else:
            if any(p.name != ".prueba.lock" for p in root.iterdir()):
                raise ValueError(
                    "La carpeta de prueba debe estar vacía; se conservan sus archivos."
                )
            batch = AudioBatch(
                project_id=uuid4(),
                cuts_id="PRUEBA_TECNICA_UN_CORTE",
                cuts_sha256=content_hash(text),
                instruction_sha256=instructions_hash,
                backend="elevenlabs",
                voice=synth.voice,
                items=[
                    AudioItem(
                        cut_id="corte_001",
                        text=text,
                        text_sha256=content_hash(text),
                        path="04_audio/corte_001.mp3",
                    )
                ],
            )
            manifest = AudioManifest(batch=batch, records={"corte_001": AudioRecord()})
            data = {
                "purpose": "PRUEBA_TECNICA; no es un proyecto editorial",
                "source": str(source),
                "source_sha256": content_hash(text),
            }
        state = SimpleNamespace(root=root)  # Contexto de archivos, no ProjectState ficticio.
        attempts = AudioAttempts()
        item = manifest.batch.items[0]
        attempt = attempts.load(state, manifest, item)
        record = manifest.records[item.cut_id]
        if record.attempts and not any(
            a.attempts.get(manifest.batch.item_key(item)) == record.attempts
            and a.characters == len(text)
            for a in manifest.approvals
        ):
            raise ValueError("Falta la autorización del intento registrado.")
        if record.status == "complete":
            if attempt is None or attempt.status != "result_ready":
                raise ValueError("Falta el intento verificable del audio terminado.")
            result = attempts.response(state, manifest, item, attempt)
            if record.sha256 != attempt.sha256:
                raise ValueError("El hash del manifiesto no coincide con la respuesta.")
            return "conservado", result
        if attempt and attempt.status == "result_ready":
            attempts.publish(state, manifest, item, attempt)
            save_probe(path, data, manifest)
            return "recuperado sin llamada", contained_path(root, item.path)
        if record.attempts or attempt:
            raise ValueError("UNKNOWN_EXTERNAL_RESULT: no se repetirá la llamada automáticamente.")
        if contained_path(root, item.path).exists():
            raise ValueError("Destino ocupado; no se sobrescribe ni se consume.")
        view = synth.preflight(manifest.batch)
        if view.blockers:
            raise ValueError(" ".join(view.blockers))
        if not confirm(view):
            return "cancelado sin llamada", None
        if source.read_bytes().decode("utf-8") != text:
            raise ValueError("El TXT cambió durante la confirmación.")
        for directory in ("04_audio", "10_manifiestos", "10_manifiestos/sintesis"):
            contained_path(root, directory).mkdir(exist_ok=True)
        key = manifest.batch.item_key(item)
        manifest.approvals.append(
            ConsumptionApproval(
                batch_sha256=fingerprint(manifest.batch),
                attempts={key: 1},
                characters=view.total_characters,
                approved_by=actor,
            )
        )
        data["preflight_sha256"] = fingerprint(view)
        record.attempts = 1
        record.status = "UNKNOWN_EXTERNAL_RESULT"
        save_probe(path, data, manifest)
        attempt = attempts.start(state, manifest, item)
        audio = synth.synthesize(item, key)
        attempts.received(state, manifest, item, attempt, audio)
        if interrupt:
            return "respuesta guardada; interrupción de prueba antes de publicar", None
        attempts.publish(state, manifest, item, attempt)
        save_probe(path, data, manifest)
        return "generado", contained_path(root, item.path)

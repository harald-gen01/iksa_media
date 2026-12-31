"""Locución de los shorts vigentes: un MP3 por bloque, revisado igual que en YouTube.

Un MP3 que no pasa el inspector técnico se vuelve a pedir; al acumular
`max_resource_revisions` fallos el bloque se detiene para revisión humana.
"""

import hashlib
import json

from produccion.domain.layout import contained_path
from produccion.domain.output_rejection import OutputRejected
from produccion.integrations.audio_quality import AudioInspector
from produccion.ramas.consumo import BranchBlocked, metered, work_key
from produccion.ramas.contratos import ShortsOutput
from produccion.ramas.guion_entrega import KIND

KEY = "locucion"


def current_shorts(store, state):
    versions = sorted(k for k, a in state.artifacts.items() if a.kind == KIND)
    if not versions:
        raise ValueError("La rama no tiene shorts aprobados; corre primero el guionista.")
    return versions[-1], ShortsOutput.model_validate_json(store.read(state, versions[-1]))


def voice_block(store, state, voice, inspector, name, text):
    """Reserva, genera y revisa un bloque; un recibo vigente nunca se vuelve a pagar."""
    settings = voice.voice.model_dump(mode="json")
    work = work_key("voice", voice.model, "", {"voice": settings, "text": text})
    path, failed = f"voz/{name}.mp3", f"falla_{work[:16]}_"
    limit = state.policies[-1].limits.max_resource_revisions

    def call(note):
        store.write(state, name, path, "short_voice", voice.synthesize(text))
        return {"path": path, "sha256": state.artifacts[name].sha256, "characters": len(text)}

    def check(raw):
        file = contained_path(store.root(state), raw["path"])
        if hashlib.sha256(file.read_bytes()).hexdigest() != raw["sha256"]:
            raise ValueError(f"{raw['path']} cambió después de registrarse.")
        report = inspector.inspect(file, text, simulated=state.execution == "simulada")
        if report["passed"]:
            return {**raw, "duration_seconds": report["duration_seconds"], "inspection": report}
        # Cada fallo queda con su reporte; el conteo sobrevive entre corridas.
        count = sum(key.startswith(failed) for key in state.artifacts) + 1
        data = json.dumps({**raw, "text": text, "inspection": report}, ensure_ascii=False)
        relative = f"voz/fallas/{name}_{count}.json"
        store.write(state, f"{failed}{count}", relative, "voice_failure", data.encode() + b"\n")
        if count >= limit:
            issues = ", ".join(report["issues"])
            raise BranchBlocked("AUDIO_QUALITY_LIMIT", f"{name} acumuló {count} fallos: {issues}.")
        raise OutputRejected("audio_quality_failed", report["issues"])

    return metered(
        store,
        state,
        agent_id="voice",
        provider=voice.provider,
        resource="elevenlabs_characters",
        amount=len(text),
        work=work,
        call=call,
        check=check,
    )


def voice_shorts(store, state, voice, inspector=None):
    """Locuta cada bloque de los shorts vigentes y deja `voz/locucion.json` para el armado."""
    inspector = inspector or AudioInspector()
    shorts_id, shorts = current_shorts(store, state)
    blocks = {}
    for n, short in enumerate(shorts.shorts, 1):
        for block in short.blocks:
            name = f"short_{n:02d}_{block.block}"
            blocks[name], state = voice_block(
                store, state, voice, inspector, name, block.spoken_text
            )
    document = {
        "shorts_id": shorts_id,
        "shorts_sha256": state.artifacts[shorts_id].sha256,
        "model": voice.model,
        "voice": voice.voice.model_dump(mode="json"),
        "inspector_policy": inspector.policy,
        "blocks": blocks,
    }
    data = json.dumps(document, ensure_ascii=False, indent=2).encode() + b"\n"
    if KEY in state.artifacts and store.read(state, KEY) == data:
        return document, state
    return document, store.write(state, KEY, "voz/locucion.json", "voice_manifest", data)

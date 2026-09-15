"""Verificar audios recibidos y habilitar reintento solo tras fallo técnico cierto."""

import json

from produccion.domain.automation import AutomationFailure
from produccion.domain.layout import contained_path
from produccion.domain.production_keys import audio_artifact_id
from produccion.integrations.audio_quality import AudioInspector
from produccion.storage.audio_store import AudioStore
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock
from produccion.storage.production_files import add_text


class AudioQualityCoordinator:
    def __init__(self, store, inspector=None):
        self.store, self.inspector = store, inspector or AudioInspector()

    def current(self, state):
        if not state.active_audio_quality_id:
            return None
        report = artifact_document(state, state.active_audio_quality_id)
        return report if report["audio_manifest_id"] == state.active_audio_id else None

    def check(self, root):
        with file_lock(contained_path(root, ".execution.lock")):
            state = self.store.load(root)
            audio = AudioStore(self.store)
            manifest = audio.load(state)
            if self.current(state):
                return state
            results = {}
            for item in manifest.batch.items:
                record = manifest.records[item.cut_id]
                if record.status != "complete":
                    raise AutomationFailure("AUDIO_PENDING", "Faltan cortes de audio completos.")
                ref = state.artifacts[audio_artifact_id(state.script_version, item.cut_id)]
                result = self.inspector.inspect(
                    contained_path(root, ref.path),
                    item.text,
                    simulated=manifest.batch.backend == "simulated",
                )
                results[item.cut_id] = {
                    **result,
                    "sha256": ref.sha256,
                    "text_sha256": item.text_sha256,
                }
                if not result["passed"]:
                    record.status = "rejected"
            passed = all(r["passed"] for r in results.values())
            if not passed:
                state = audio.save(state, manifest)
            files = {}
            key = f"calidad_audio_{state.revision + 1:06d}"
            report = {
                "audio_manifest_id": state.active_audio_id,
                "script_id": state.active_script_id,
                "passed": passed,
                "results": results,
                "policy": self.inspector.policy,
            }
            add_text(
                state,
                files,
                key,
                f"10_manifiestos/{key}.json",
                "audio_quality",
                "production_validator",
                json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            )
            state.active_audio_quality_id = key
            return self.store.save(state, state.revision, generated_files=files)

    def require_retry_budget(self, state):
        failures = {}
        for key, ref in state.artifacts.items():
            if ref.kind != "audio_quality":
                continue
            report = artifact_document(state, key)
            if report["script_id"] != state.active_script_id:
                continue
            for cut, result in report["results"].items():
                failures[cut] = failures.get(cut, 0) + int(not result["passed"])
        if any(count >= 3 for count in failures.values()):
            raise AutomationFailure(
                "AUDIO_QUALITY_LIMIT", "Un corte acumuló tres fallos técnicos; requiere revisión."
            )

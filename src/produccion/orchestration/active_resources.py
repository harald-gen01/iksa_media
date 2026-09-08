"""Resuelve recursos vigentes sin arrastrar derivados históricos."""

import json

from produccion.domain.audio import AudioManifest
from produccion.domain.hito7 import HostOutput, MusicOutput
from produccion.domain.layout import contained_path
from produccion.domain.production_keys import audio_artifact_id
from produccion.domain.visual_assets import VisualAssets


def _document(state, key, model, *, envelope=False):
    if not key or key not in state.artifacts:
        return None
    data = json.loads(contained_path(state.root, state.artifacts[key].path).read_text())
    return model.model_validate(data["output"] if envelope else data)


def _joined_audio(state, audio_keys):
    matches = []
    required = {state.active_audio_id, *audio_keys}
    for task in state.tasks.values():
        if task.agent_id != "audio_producer" or not required <= set(task.input_artifacts):
            continue
        matches.extend(
            key
            for key in task.output_artifacts
            if key in state.artifacts
            and state.artifacts[key].kind == "audio"
            and key.startswith("narracion_completa_")
        )
    return matches[-1:]


def active_resource_ids(state):
    """Devuelve IDs actuales producidos o pendientes que Control debe considerar."""
    ids = []
    try:
        audio = _document(state, state.active_audio_id, AudioManifest)
        if audio:
            audio_keys = [
                audio_artifact_id(state.script_version, item.cut_id) for item in audio.batch.items
            ]
            ids.extend(audio_keys)
            joined = _joined_audio(state, audio_keys)
            ids.extend(joined)
            ids.extend(
                review_id
                for key in joined
                if (review_id := f"revision_auditiva_{key}") in state.artifacts
            )
        assets = _document(state, state.active_visual_assets_id, VisualAssets)
        if assets:
            ids.extend(resource.visual_id for resource in assets.resources)
        host = _document(state, state.active_host_segments_id, HostOutput, envelope=True)
        if host:
            segments = (host.intro, *host.camera_segments, host.outro)
            ids.extend(f"video_{segment.segment_id}" for segment in segments)
        music = _document(state, state.active_music_id, MusicOutput, envelope=True)
        if music:
            ids.extend(f"musica_{scene.scene_id}" for scene in music.scenes)
        if state.active_packaging_id:
            version = state.artifacts[state.active_packaging_id].version
            ids.append(f"miniatura_youtube_v{version:03d}")
    except (KeyError, OSError, TypeError, ValueError):
        pass
    return list(dict.fromkeys(key for key in ids if key in state.artifacts))

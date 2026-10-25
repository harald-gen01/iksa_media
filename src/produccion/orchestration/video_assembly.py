"""Ensamblar el video base: narración, un visual por corte y marcas de escena."""

import os
import shutil

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.production_keys import audio_artifact_id
from produccion.domain.video_assembly import (
    FPS,
    LEAD_IN_FRAMES,
    LEAD_IN_SECONDS,
    RENDERER,
    TAIL_FRAMES,
    TAIL_SECONDS,
    ZOOM,
    AssemblyManifest,
    Segment,
    scene_marks,
    timeline,
)
from produccion.integrations.video_render import VideoRenderer, chapter_metadata
from produccion.orchestration.video_guide import scenes_guide
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock, sync_directory
from produccion.storage.production_files import add_text
from produccion.storage.project_store import ProjectStore

KIND, MANIFEST_KIND = "assembled_video", "video_assembly_manifest"
WORKDIR = "10_manifiestos/armado"


def latest_manifest(state, kind=MANIFEST_KIND):
    keys = [key for key, ref in state.artifacts.items() if ref.kind == kind]
    return (keys[-1], artifact_document(state, keys[-1])) if keys else (None, None)


class VideoAssembler:
    def __init__(self, projects=None, renderer=None):
        self.projects = projects or ProjectStore()
        self.renderer = renderer or VideoRenderer()

    def _segments(self, state):
        plan = artifact_document(state, state.active_visual_plan_id)["output"]["visuals"]
        version = state.script_version
        audio = {c: state.artifacts[audio_artifact_id(version, c)] for c in state.cut_ids}
        durations = {
            cut: self.renderer.media.duration(contained_path(state.root, ref.path))
            for cut, ref in audio.items()
        }
        segments = []
        for row in timeline(state.cut_ids, durations, plan):
            image = state.artifacts[row["visual_id"]]
            if image.status == "pending":
                raise ValueError(f"Falta producir el visual {row['visual_id']}.")
            segments.append(
                Segment(image_path=image.path, image_sha256=image.sha256,
                        audio_path=audio[row["cut_id"]].path,
                        audio_sha256=audio[row["cut_id"]].sha256, **row)
            )
        music = (
            artifact_document(state, state.active_music_id)["output"]["scenes"]
            if state.active_music_id
            else []
        )
        duration = LEAD_IN_SECONDS + sum(durations.values()) + TAIL_SECONDS
        return segments, scene_marks(state.cut_ids, durations, music), duration

    def assemble(self, root):
        initial = self.projects.load(root)
        with file_lock(contained_path(initial.root, ".execution.lock")):
            state, issues = self.projects.verify(initial.root)
            if issues:
                raise ValueError("Hay archivos producidos ausentes o modificados.")
            if not (state.cut_ids and state.active_visual_plan_id and state.active_audio_id):
                raise ValueError("El video base requiere cortes, audio y plan visual vigentes.")
            segments, scenes, duration = self._segments(state)
            input_sha = fingerprint(
                {
                    "renderer": RENDERER, "fps": FPS, "zoom": ZOOM,
                    "segments": [s.model_dump(mode="json") for s in segments],
                    "scenes": [s.model_dump(mode="json") for s in scenes],
                }
            )
            key, previous = latest_manifest(state)
            if previous and previous["input_sha256"] == input_sha:
                return state, AssemblyManifest.model_validate(previous)
            version = 1 + sum(ref.kind == KIND for ref in state.artifacts.values())
            # Solo el contenido: el video completo de `video_final/` lo envuelve después.
            name = f"contenido_v{version:03d}"
            output = f"{WORKDIR}/{name}.mp4"
            target = contained_path(state.root, output)
            if target.exists():
                raise ValueError("El contenido existe sin registro; se conserva intacto.")
            target.parent.mkdir(parents=True, exist_ok=True)
            stage = contained_path(state.root, "10_manifiestos/video_base")
            stage = stage / input_sha[:16]
            stage.mkdir(parents=True, exist_ok=True)
            parts = []
            for index, segment in enumerate(segments):
                part = stage / f"segmento_{index:03d}.mp4"
                if not part.exists():
                    draft = part.with_suffix(".tmp.mp4")
                    self.renderer.segment(
                        contained_path(state.root, segment.image_path), segment.frames,
                        segment.motion, draft,
                        lead=LEAD_IN_FRAMES if index == 0 else 0,
                        tail=TAIL_FRAMES if index == len(segments) - 1 else 0,
                    )
                    os.replace(draft, part)
                parts.append(part)
            staged = stage / f"{name}.mp4"
            voices = [contained_path(state.root, s.audio_path) for s in segments]
            self.renderer.assemble(parts, voices, chapter_metadata(scenes), staged)
            os.replace(staged, target)
            sync_directory(target.parent)
            shutil.rmtree(stage, ignore_errors=True)
            manifest = AssemblyManifest(
                input_sha256=input_sha, segments=segments, scenes=scenes, output_path=output,
                output_sha256=self.projects.file_digest(target), duration_seconds=duration,
                ffmpeg_version=self.renderer.media.version(),
            )
            candidate = state.model_copy(deep=True)
            candidate.artifacts[name] = ArtifactRecord(
                path=output, kind=KIND, version=version, status="produced",
                sha256=manifest.output_sha256, producer="video_assembler",
            )
            files = {}
            add_text(candidate, files, name + "_manifiesto", f"10_manifiestos/{name}.json",
                     MANIFEST_KIND, "video_assembler", manifest.model_dump_json(indent=2) + "\n")
            add_text(candidate, files, name + "_escenas", f"{WORKDIR}/escenas_v{version:03d}.md",
                     "video_scenes_guide", "video_assembler", scenes_guide(manifest))
            candidate.tasks[name] = TaskRecord(
                agent_id="video_assembler", status="completed", executor="local",
                input_sha256=input_sha, output_artifacts=[name, name + "_manifiesto"],
            )
            saved = self.projects.save(candidate, state.revision, generated_files=files)
            return saved, manifest

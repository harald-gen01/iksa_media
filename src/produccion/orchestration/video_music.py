"""Mezclar en el video base las pistas que el usuario colocó, una por escena."""

import os

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.music_generation import RECEIPT_KIND
from produccion.domain.video_assembly import (
    MUSIC_BELOW_VOICE,
    MUSIC_FADE_IN,
    MUSIC_FADE_OUT,
    RENDERER,
    AssemblyManifest,
    MusicMixManifest,
    MusicTrack,
)
from produccion.orchestration.video_assembly import WORKDIR, latest_manifest
from produccion.storage.authorization import artifact_document
from produccion.storage.files import file_lock, sync_directory
from produccion.storage.production_files import add_text

KIND, MANIFEST_KIND = "music_video", "music_mix_manifest"


def track_path(scene):
    return f"07_musica/{scene.scene_id}_pista.mp3"


def generated_hashes(state):
    """Hashes de las pistas con recibo de Music Track Producer."""
    return {
        artifact_document(state, key)["sha256"]
        for key, ref in state.artifacts.items()
        if ref.kind == RECEIPT_KIND
    }


def mix_music(projects, renderer, root):
    """Devuelve (estado, manifiesto) o (estado, None) cuando no hay ninguna pista."""
    with file_lock(contained_path(root, ".execution.lock")):
        state = projects.load(root)
        _, document = latest_manifest(state)
        if document is None:
            raise ValueError("Primero ensambla el video base.")
        base = AssemblyManifest.model_validate(document)
        present = [
            (scene, contained_path(state.root, track_path(scene)))
            for scene in base.scenes
            if contained_path(state.root, track_path(scene)).is_file()
        ]
        if not present:
            return state, None
        hashes = [projects.file_digest(path) for _, path in present]
        pairs = [[s.scene_id, h] for (s, _), h in zip(present, hashes, strict=True)]
        input_sha = fingerprint(
            {
                "renderer": RENDERER, "base": base.output_sha256, "below": MUSIC_BELOW_VOICE,
                "fade": MUSIC_FADE_OUT, "fade_in": MUSIC_FADE_IN, "tracks": pairs,
            }
        )
        _, previous = latest_manifest(state, MANIFEST_KIND)
        if previous and previous["input_sha256"] == input_sha:
            return state, MusicMixManifest.model_validate(previous)
        version = 1 + sum(ref.kind == KIND for ref in state.artifacts.values())
        name = f"contenido_musica_v{version:03d}"
        output = f"{WORKDIR}/{name}.mp4"
        target = contained_path(state.root, output)
        if target.exists():
            raise ValueError("El contenido con música existe sin registro; se conserva intacto.")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Nivelar: toda pista queda a la misma distancia bajo la voz; nunca se amplifica.
        video = contained_path(state.root, base.output_path)
        voice = renderer.loudness(video)
        tracks, leveled, generated = [], [], generated_hashes(state)
        for (scene, path), sha in zip(present, hashes, strict=True):
            loudness = renderer.loudness(path)
            gain = min(0.0, voice - MUSIC_BELOW_VOICE - loudness)
            tracks.append(MusicTrack(scene_id=scene.scene_id, path=track_path(scene), sha256=sha,
                                     loudness_lufs=loudness, gain_db=round(gain, 2),
                                     origin="generada" if sha in generated else "aportada"))
            leveled.append((scene, path, gain))
        staged = target.with_suffix(".tmp.mp4")
        renderer.mix(video, leveled, staged)
        os.replace(staged, target)
        sync_directory(target.parent)
        manifest = MusicMixManifest(
            input_sha256=input_sha, base_path=base.output_path, base_sha256=base.output_sha256,
            tracks=tracks, voice_lufs=voice, output_path=output,
            output_sha256=projects.file_digest(target),
            silent_scenes=[
                s.scene_id for s in base.scenes if s.scene_id not in {t.scene_id for t in tracks}
            ],
        )
        candidate = state.model_copy(deep=True)
        candidate.artifacts[name] = ArtifactRecord(
            path=output, kind=KIND, version=version, status="produced",
            sha256=manifest.output_sha256, producer="video_assembler",
        )
        files = {}
        add_text(candidate, files, name + "_manifiesto", f"10_manifiestos/{name}.json",
                 MANIFEST_KIND, "video_assembler", manifest.model_dump_json(indent=2) + "\n")
        candidate.tasks[name] = TaskRecord(
            agent_id="video_assembler", status="completed", executor="local",
            input_sha256=input_sha, output_artifacts=[name, name + "_manifiesto"],
        )
        return projects.save(candidate, state.revision, generated_files=files), manifest

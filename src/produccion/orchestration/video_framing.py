"""Video completo de YouTube: apertura, contenido y cierre, sin música y con música."""

import os
import shutil

from produccion.domain.fingerprints import fingerprint
from produccion.domain.layout import contained_path
from produccion.domain.models import ArtifactRecord, TaskRecord
from produccion.domain.video_assembly import AssemblyManifest
from produccion.domain.video_frame import FRAMER, FramedVideo
from produccion.integrations.video_frame import FrameRenderer
from produccion.orchestration.frame_inputs import audio_layers, plan
from produccion.orchestration.video_assembly import latest_manifest
from produccion.orchestration.video_music import MANIFEST_KIND as MIX_KIND
from produccion.storage.files import file_lock, sync_directory
from produccion.storage.production_files import add_text

KINDS = {False: "framed_video", True: "framed_music_video"}
NAMES = {False: "video_base", True: "video_musica"}


def frame_videos(projects, renderer, root, brand, brand_hashes, pieces_by_id, music=True):
    """Devuelve (estado, video sin música, video con música o None).

    Con `music` envuelve también la última mezcla del contenido vigente, si existe.
    """
    frame = FrameRenderer(renderer)
    with file_lock(contained_path(root, ".execution.lock")):
        state = projects.load(root)
        _, document = latest_manifest(state)
        if document is None:
            raise ValueError("Primero arma el contenido del video.")
        content = AssemblyManifest.model_validate(document)
        _, mix = latest_manifest(state, MIX_KIND)
        mix = mix if music and mix and mix["base_sha256"] == content.output_sha256 else None
        plain = contained_path(state.root, content.output_path)
        clips, total, inputs, chapters = plan(
            renderer, state, content, brand, brand_hashes, pieces_by_id
        )
        # La imagen es la misma en los dos videos: la mezcla copia la del contenido.
        workdir = contained_path(
            state.root,
            "10_manifiestos/armado/"
            + fingerprint(
                {
                    "framer": FRAMER,
                    "content": content.output_sha256,
                    "inputs": inputs,
                    "clips": [c.model_dump(mode="json") for c in clips],
                }
            )[:16],
        )
        picture = workdir / "imagen.mp4"
        results = [None, None]
        for with_music in (False, True):
            if with_music and mix is None:
                continue
            path = mix["output_path"] if with_music else content.output_path
            sha = mix["output_sha256"] if with_music else content.output_sha256
            input_sha = fingerprint(
                {
                    "framer": FRAMER,
                    "content": sha,
                    "with_music": with_music,
                    "inputs": inputs,
                    "tempo": brand.host_voice_tempo,
                    "clips": [c.model_dump(mode="json") for c in clips],
                }
            )
            _, previous = latest_manifest(state, KINDS[with_music] + "_manifest")
            if previous and previous["input_sha256"] == input_sha:
                results[with_music] = FramedVideo.model_validate(previous)
                continue
            if not picture.exists():
                workdir.mkdir(parents=True, exist_ok=True)
                frame.pictures(clips, plain, workdir, workdir / "imagen.tmp.mp4")
                os.replace(workdir / "imagen.tmp.mp4", picture)
            audio = contained_path(state.root, path)
            layers = audio_layers(
                renderer, state, clips, brand, pieces_by_id, audio, plain, with_music
            )
            prefix = f"video_final/{NAMES[with_music]}_v"
            version = 1 + sum(ref.path.startswith(prefix) for ref in state.artifacts.values())
            output = f"{prefix}{version:03d}.mp4"
            target = contained_path(state.root, output)
            if target.exists():
                raise ValueError(f"{output} existe sin registro; se conserva intacto.")
            frame.mux(picture, layers, chapters, total, workdir / "final.mp4")
            os.replace(workdir / "final.mp4", target)
            sync_directory(target.parent)
            manifest = FramedVideo(
                input_sha256=input_sha,
                content_path=path,
                content_sha256=sha,
                with_music=with_music,
                clips=clips,
                inputs=inputs,
                host_voice_tempo=brand.host_voice_tempo,
                output_path=output,
                output_sha256=projects.file_digest(target),
                duration_seconds=total,
            )
            name = f"video_completo{'_musica' if with_music else ''}_v{version:03d}"
            candidate, files = state.model_copy(deep=True), {}
            candidate.artifacts[name] = ArtifactRecord(
                path=output,
                kind=KINDS[with_music],
                version=version,
                status="produced",
                sha256=manifest.output_sha256,
                producer="video_assembler",
            )
            add_text(
                candidate,
                files,
                name + "_manifiesto",
                f"10_manifiestos/{name}.json",
                KINDS[with_music] + "_manifest",
                "video_assembler",
                manifest.model_dump_json(indent=2) + "\n",
            )
            candidate.tasks[name] = TaskRecord(
                agent_id="video_assembler",
                status="completed",
                executor="local",
                input_sha256=input_sha,
                output_artifacts=[name, name + "_manifiesto"],
            )
            state = projects.save(candidate, state.revision, generated_files=files)
            results[with_music] = manifest
        shutil.rmtree(workdir, ignore_errors=True)
        return state, results[0], results[1]

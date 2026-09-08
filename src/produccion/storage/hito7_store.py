"""Persistencia de salidas y pendientes humanos del Hito 7."""

from produccion.domain.models import ArtifactRecord
from produccion.storage.hito7_views import render
from produccion.storage.production_files import add_text

SPECS = {
    "host_segments_writer": (
        "segmentos_conductor",
        "08_conductor/segmentos",
        "host_segments",
        "active_host_segments_id",
    ),
    "music_producer": (
        "guia_musical",
        "07_musica/guia_musical",
        "music_guide",
        "active_music_id",
    ),
    "packaging_producer": (
        "empaque_youtube",
        "09_empaque_youtube/empaque",
        "youtube_packaging",
        "active_packaging_id",
    ),
    "metadata_producer": (
        "metadata_youtube",
        "09_empaque_youtube/metadata",
        "youtube_metadata",
        "active_metadata_id",
    ),
}

PREFIX = {
    "host_segments_writer": "Contenido humano:",
    "music_producer": "Música:",
    "packaging_producer": "YouTube empaque:",
    "metadata_producer": "YouTube metadatos:",
}


def specification(role, version=1):
    try:
        key, path, kind, active = SPECS[role]
        suffix = f"_v{version:03d}"
        return key + suffix, path + suffix + ".json", kind, active
    except KeyError:
        raise ValueError("Especialista ajeno al Hito 7.") from None


class Hito7Store:
    def __init__(self, projects):
        self.projects = projects

    def accept(self, state, request, role, output, files, key):
        _, _, kind, active = specification(role)
        path = state.artifacts[key].path
        setattr(state, active, key)
        display_id = key + "_lectura"
        display_path = path.removesuffix(".json") + ".md"
        add_text(
            state,
            files,
            display_id,
            display_path,
            kind + "_display",
            role,
            render(role, output),
        )
        state.tasks[request.request_id].output_artifacts.append(display_id)
        state.pending = [p for p in state.pending if not p.startswith(PREFIX[role])]
        if role == "host_segments_writer":
            self._host_pending(state, request, output)
        elif role == "music_producer":
            for scene in output.scenes:
                track_id = f"musica_{scene.scene_id}"
                state.artifacts[track_id] = ArtifactRecord(
                    path=f"07_musica/{scene.scene_id}_pista.mp3",
                    kind="music_track",
                    producer="usuario_biblioteca_youtube",
                )
                state.tasks[request.request_id].output_artifacts.append(track_id)
            state.pending.append("Música: el usuario debe buscar y registrar una pista por escena.")
        elif role == "packaging_producer":
            suffix = key.removeprefix("empaque_youtube")
            thumbnail_id = "miniatura_youtube" + suffix
            state.artifacts[thumbnail_id] = ArtifactRecord(
                path=f"09_empaque_youtube/miniatura{suffix}.png",
                kind="youtube_thumbnail",
                producer="visual_asset_producer",
            )
            state.tasks[request.request_id].output_artifacts.append(thumbnail_id)
            state.pending.append("YouTube empaque: elegir propuesta y producir la miniatura final.")
        else:
            state.pending.append(
                "YouTube metadatos: agregar capítulos después de la edición con tiempos reales."
            )
        return self.projects.save(state, state.revision, generated_files=files)

    def _host_pending(self, state, request, output):
        segments = (output.intro, *output.camera_segments, output.outro)
        for segment in segments:
            if segment.kind == "intro":
                path = "08_conductor/intro/intro_toma_001.mp4"
            elif segment.kind == "outro":
                path = "08_conductor/outro/outro_toma_001.mp4"
            else:
                number = segment.segment_id.removeprefix("camara_")
                path = f"08_conductor/tomas_a_camara/camara_toma_{number}.mp4"
            key = f"video_{segment.segment_id}"
            state.artifacts[key] = ArtifactRecord(
                path=path,
                kind="host_video",
                producer="usuario_geminiflow",
            )
            state.tasks[request.request_id].output_artifacts.append(key)
        state.pending.append(
            "Contenido humano: generar o grabar los videos usando los textos exactos."
        )

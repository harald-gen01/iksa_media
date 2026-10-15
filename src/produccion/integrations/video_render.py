"""Renderizar segmentos y ensamblar el video base con el FFmpeg del ambiente."""

import re
from pathlib import Path

from produccion.domain.video_assembly import (
    FPS,
    LEAD_IN_SECONDS,
    MUSIC_FADE_IN,
    MUSIC_FADE_OUT,
    TAIL_SECONDS,
    ZOOM,
)
from produccion.integrations.ffmpeg import FFmpeg

SIZE = "1920:1080"
ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS), "-an"]


class VideoRenderer:
    def __init__(self, media=None):
        self.media = media or FFmpeg()

    def _run(self, arguments):
        return self.media.execute(
            [self.media.executable, "-hide_banner", "-loglevel", "error", "-y", *arguments]
        )

    def segment(self, image, frames, motion, destination, lead=0, tail=0):
        """Imagen fija, o Ken Burns suave de acercamiento o alejamiento centrado.

        `lead` y `tail` son cuadros extra quietos al inicio y al final: el aire de los
        extremos. Durante ellos el acercamiento queda detenido en su punto de partida o
        de llegada.
        """
        total = frames + lead + tail
        if motion == "static":
            scale = f"scale={SIZE}:force_original_aspect_ratio=decrease"
            filters = f"{scale},pad={SIZE}:(ow-iw)/2:(oh-ih)/2:color=black,format=yuv420p"
            source = ["-loop", "1", "-framerate", str(FPS), "-i", str(image)]
        else:
            steps = max(frames - 1, 1)
            # Avance del acercamiento: 0 durante el aire inicial y `steps` durante el final.
            step = f"min(max(on-{lead},0),{steps})"
            zoom = (
                f"1+{ZOOM}*{step}/{steps}" if motion == "zoom_in"
                else f"{1 + ZOOM}-{ZOOM}*{step}/{steps}"
            )
            # Escalar antes del zoom evita el temblor por redondeo de píxeles.
            filters = (
                "scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,"
                f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={total}:s=1920x1080:fps={FPS},format=yuv420p"
            )
            source = ["-i", str(image)]
        self._run([*source, "-vf", filters, "-frames:v", str(total), *ENCODE, str(destination)])

    def assemble(self, segments, audios, chapters, destination):
        """Une los segmentos sin recodificar y la voz corte por corte, con capítulos.

        La voz se concatena decodificada: unir los MP3 por copia añade relleno en cada
        frontera y desfasa la imagen respecto de la narración. Entra después del aire
        inicial y termina con silencio durante el aire final.
        """
        listing = Path(destination).with_suffix(".txt")
        listing.write_text("".join(f"file '{Path(path).resolve()}'\n" for path in segments))
        metadata = Path(destination).with_suffix(".ffmeta")
        metadata.write_text(chapters)
        try:
            self._run(
                [
                    "-f", "concat", "-safe", "0", "-i", str(listing),
                    *[item for audio in audios for item in ("-i", str(audio))],
                    "-i", str(metadata),
                    "-filter_complex",
                    "".join(f"[{n}:a]" for n in range(1, len(audios) + 1))
                    + f"concat=n={len(audios)}:v=0:a=1,"
                    f"adelay={round(LEAD_IN_SECONDS * 1000)}:all=1,"
                    f"apad=pad_dur={TAIL_SECONDS}[voz]",
                    "-map", "0:v:0", "-map", "[voz]",
                    "-map_metadata", str(len(audios) + 1), "-map_chapters", str(len(audios) + 1),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart",
                    str(destination),
                ]
            )
        finally:
            listing.unlink(missing_ok=True)
            metadata.unlink(missing_ok=True)


    def loudness(self, path):
        """Sonoridad integrada (LUFS) del audio, medida localmente."""
        result = self.media.runner(
            [self.media.executable, "-hide_banner", "-nostats", "-i", str(path), "-vn",
             "-af", "ebur128", "-f", "null", "-"],
            check=True, capture_output=True, text=True,
        )
        values = re.findall(r"I:\s+(-?[\d.]+) LUFS", result.stderr)
        if not values:
            raise ValueError("FFmpeg no pudo medir la sonoridad del audio.")
        return float(values[-1])

    def mix(self, base, tracks, destination):
        """Mezcla bajo la voz una pista por escena: se repite si es corta y se funde.

        Cada elemento es (escena, archivo, ganancia en dB); la ganancia nivela la pista.
        Si la escena siguiente también trae pista, la actual se prolonga MUSIC_FADE_IN
        para terminar de salir mientras la otra entra.
        """
        inputs, filters, labels = ["-i", str(base)], [], ["[0:a]"]
        for index, (scene, track, gain) in enumerate(tracks, 1):
            following = tracks[index][0] if index < len(tracks) else None
            joined = following and abs(following.start_seconds - scene.end_seconds) < 0.05
            length = scene.end_seconds - scene.start_seconds + (MUSIC_FADE_IN if joined else 0)
            fade = min(MUSIC_FADE_OUT, length / 2)
            delay = round(scene.start_seconds * 1000)
            inputs += ["-stream_loop", "-1", "-i", str(track)]
            filters.append(
                f"[{index}:a]atrim=0:{length:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:d={min(MUSIC_FADE_IN, length / 2):.3f},"
                f"afade=t=out:st={length - fade:.3f}:d={fade:.3f},"
                f"volume={gain:.2f}dB,adelay={delay}:all=1[m{index}]"
            )
            labels.append(f"[m{index}]")
        # La voz conserva su nivel; la música entra ya atenuada y no se normaliza la suma.
        filters.append(
            "".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0[mix]"
        )
        self._run(
            [
                *inputs,
                "-filter_complex", ";".join(filters),
                "-map", "0:v:0", "-map", "[mix]", "-map_chapters", "0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart",
                str(destination),
            ]
        )


def chapter_metadata(scenes):
    lines = [";FFMETADATA1"]
    for scene in scenes:
        title = f"Escena {scene.number}"
        if scene.atmosphere:
            title += f": {scene.atmosphere[:60]}"
        lines += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={round(scene.start_seconds * 1000)}",
            f"END={round(scene.end_seconds * 1000)}",
            "title=" + title.replace("=", "\\=").replace(";", "\\;").replace("\n", " "),
        ]
    return "\n".join(lines) + "\n"

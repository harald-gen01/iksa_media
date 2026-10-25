"""Video completo de YouTube con FFmpeg: piezas fijas, difuminados y audio por capas.

Usa `VideoRenderer.segment` tal cual para cada imagen; no cambia nada de lo que la
rama de Facebook usa.
"""

import os
from pathlib import Path

from produccion.domain.video_assembly import FPS
from produccion.domain.video_frame import FADE
from produccion.integrations.audio_layers import chain

ENCODE = [
    "-c:v",
    "libx264",
    "-preset",
    "medium",
    "-crf",
    "18",
    "-pix_fmt",
    "yuv420p",
    "-r",
    str(FPS),
]


class FrameRenderer:
    def __init__(self, renderer):
        self.renderer, self.media = renderer, renderer.media

    def _run(self, arguments):
        return self.media.execute(
            [self.media.executable, "-hide_banner", "-loglevel", "error", "-y", *arguments]
        )

    def pictures(self, clips, content, workdir, destination):
        """Imagen del video completo, sin audio: cada pieza con su movimiento y difuminados."""
        inputs = []
        for n, clip in enumerate(clips):
            part = Path(content)
            if clip.image is not None:
                part = Path(workdir) / f"pieza_{n:02d}.mp4"
                if not part.exists():
                    draft = part.with_suffix(".tmp.mp4")
                    self.renderer.segment(clip.image, clip.frames, clip.motion, draft)
                    os.replace(draft, part)
            inputs += ["-i", str(part)]
        # Cada entrada queda con sus cuadros exactos para que los difuminados caigan a tiempo.
        filters = [
            f"[{n}:v]fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={c.frames},"
            f"setpts=PTS-STARTPTS,settb=AVTB,setsar=1,format=yuv420p,fps={FPS}[p{n}]"
            for n, c in enumerate(clips)
        ]
        current = "p0"
        for n, clip in enumerate(clips[1:], 1):
            join = (
                f"xfade=transition=fade:duration={clip.fade_in}:offset={clip.start_frame / FPS:.6f}"
                if clip.fade_in
                else f"concat=n=2:v=1:a=0,fps={FPS}"
            )
            filters.append(f"[{current}][p{n}]{join}[x{n}]")
            current = f"x{n}"
        frames = clips[-1].start_frame + clips[-1].frames
        filters.append(
            f"[{current}]fade=t=out:st={frames / FPS - FADE:.6f}:d={FADE},"
            "scale=out_range=tv,format=yuv420p[video]"
        )
        self._run(
            [
                *inputs,
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[video]",
                "-frames:v",
                str(frames),
                *ENCODE,
                "-an",
                str(destination),
            ]
        )

    def mux(self, pictures, layers, chapters, total, destination):
        """Copia la imagen y suma las capas de audio sin normalizar; añade los capítulos."""
        metadata = Path(destination).with_suffix(".ffmeta")
        metadata.write_text(chapters)
        inputs = ["-i", str(pictures)]
        for layer in layers:
            inputs += ["-i", str(layer.path)]
        filters = [chain(n, layer) for n, layer in enumerate(layers, 1)]
        filters.append(
            "".join(f"[a{n}]" for n in range(1, len(layers) + 1))
            + f"amix=inputs={len(layers)}:duration=longest:normalize=0,"
            f"apad,atrim=0:{total:.3f}[audio]"
        )
        chapters_input = str(len(layers) + 1)
        try:
            self._run(
                [
                    *inputs,
                    "-i",
                    str(metadata),
                    "-filter_complex",
                    ";".join(filters),
                    "-map",
                    "0:v:0",
                    "-map",
                    "[audio]",
                    "-map_metadata",
                    chapters_input,
                    "-map_chapters",
                    chapters_input,
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    str(destination),
                ]
            )
        finally:
            metadata.unlink(missing_ok=True)

"""FFmpeg de la rama: cuadros fijos con difuminados, voz colocada y música debajo.

El difuminado se centra en cada cambio: empieza medio difuminado antes de que entre
la voz del bloque y termina medio después. La voz se coloca ya decodificada en su
segundo exacto; unir MP3 por copia mete relleno y desfasa la imagen.
"""

from dataclasses import dataclass
from pathlib import Path

from produccion.domain.video_assembly import FPS, MUSIC_FADE_OUT
from produccion.integrations.ffmpeg import FFmpeg
from produccion.integrations.video_render import VideoRenderer


@dataclass(frozen=True)
class Mix:
    """Pista bajo la voz desde `start` y, si hay, logo sonoro desde el segundo 0."""

    track: Path
    gain_db: float
    start: float
    fade_in: float
    sting: Path | None = None
    sting_gain_db: float = 0.0


class Montage:
    def __init__(self, media=None):
        self.media = media or FFmpeg()

    def _run(self, arguments):
        self.media.execute(
            [self.media.executable, "-hide_banner", "-loglevel", "error", "-y", *arguments]
        )

    def loudness(self, path):
        return VideoRenderer(self.media).loudness(path)

    def voice(self, placements, total_frames, destination, tempo=1.0):
        """`placements`: (MP3, segundo de entrada); silencio en pausa y aire.

        `tempo` acelera cada MP3 sin cambiar el tono.
        """
        inputs = [item for path, _ in placements for item in ("-i", str(path))]
        delays = [
            f"[{n}:a]atempo={tempo},adelay={round(at * 1000)}:all=1[a{n}]"
            for n, (_, at) in enumerate(placements)
        ]
        labels = "".join(f"[a{n}]" for n in range(len(placements)))
        # Con atempo, sin renumerar los tiempos el relleno del aire final se corta.
        mix = (
            f"{labels}amix=inputs={len(placements)}:duration=longest:normalize=0,"
            f"asetpts=N/SR/TB,apad=whole_dur={total_frames / FPS:.6f},"
            f"atrim=0:{total_frames / FPS:.6f}[voz]"
        )
        graph = ";".join([*delays, mix])
        self._run([*inputs, "-filter_complex", graph, "-map", "[voz]", str(destination)])

    def render(self, shots, voice, mix: Mix, total_frames, dissolve, destination):
        """Une los cuadros con difuminados y mezcla pista y logo bajo la voz, sin normalizar."""
        half = round(dissolve * FPS / 2)
        last = len(shots) - 1
        inputs, graph = [], []
        for n, shot in enumerate(shots):
            # Cada cuadro dura su toma más medio difuminado por cada lado que se funde.
            frames = shot.frames + (half if n else 0) + (half if n < last else 0)
            inputs += ["-loop", "1", "-framerate", str(FPS), "-i", str(shot.path)]
            graph.append(
                f"[{n}:v]trim=end_frame={frames},setpts=PTS-STARTPTS,fps={FPS},format=yuv420p,setsar=1[v{n}]"
            )
        current = "[v0]"
        for n, shot in enumerate(shots[1:], 1):
            offset = (shot.start_frame - half) / FPS
            graph.append(
                f"{current}[v{n}]xfade=transition=fade:duration={2 * half / FPS:.6f}"
                f":offset={offset:.6f}[x{n}]"
            )
            current = f"[x{n}]"
        voice_in, music_in = len(shots), len(shots) + 1
        inputs += ["-i", str(voice), "-stream_loop", "-1", "-i", str(mix.track)]
        length = total_frames / FPS - mix.start
        fade = min(MUSIC_FADE_OUT, length / 2)
        rise = f"afade=t=in:d={min(mix.fade_in, length / 2):.3f}," if mix.fade_in else ""
        graph.append(
            f"[{music_in}:a]atrim=0:{length:.6f},asetpts=PTS-STARTPTS,{rise}"
            f"afade=t=out:st={length - fade:.3f}:d={fade:.3f},volume={mix.gain_db:.2f}dB,"
            f"adelay={round(mix.start * 1000)}:all=1[m]"
        )
        labels = f"[{voice_in}:a][m]"
        if mix.sting:
            inputs += ["-i", str(mix.sting)]
            graph.append(f"[{music_in + 1}:a]volume={mix.sting_gain_db:.2f}dB[s]")
            labels += "[s]"
        count = labels.count("[")
        graph.append(f"{labels}amix=inputs={count}:duration=first:normalize=0[mix]")
        self._run(
            [
                *inputs,
                "-filter_complex", ";".join(graph),
                "-map", current, "-map", "[mix]",
                "-frames:v", str(total_frames),
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-r", str(FPS),
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(destination),
            ]
        )  # fmt: skip

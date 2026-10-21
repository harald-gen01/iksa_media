"""FFmpeg de la rama: cuadros fijos con difuminados, voz colocada y música debajo.

El difuminado se centra en cada cambio: empieza medio difuminado antes de que entre
la voz del bloque y termina medio después. La voz se coloca ya decodificada en su
segundo exacto; unir MP3 por copia mete relleno y desfasa la imagen.
"""

from produccion.domain.video_assembly import FPS, MUSIC_FADE_IN, MUSIC_FADE_OUT
from produccion.integrations.ffmpeg import FFmpeg
from produccion.integrations.video_render import VideoRenderer


class Montage:
    def __init__(self, media=None):
        self.media = media or FFmpeg()

    def _run(self, arguments):
        self.media.execute(
            [self.media.executable, "-hide_banner", "-loglevel", "error", "-y", *arguments]
        )

    def loudness(self, path):
        return VideoRenderer(self.media).loudness(path)

    def voice(self, placements, total_frames, destination):
        """`placements`: (MP3, segundo de entrada); silencio en pausa y aire."""
        inputs = [item for path, _ in placements for item in ("-i", str(path))]
        delays = [
            f"[{n}:a]adelay={round(at * 1000)}:all=1[a{n}]" for n, (_, at) in enumerate(placements)
        ]
        labels = "".join(f"[a{n}]" for n in range(len(placements)))
        mix = (
            f"{labels}amix=inputs={len(placements)}:duration=longest:normalize=0,"
            f"apad=whole_dur={total_frames / FPS:.6f},atrim=0:{total_frames / FPS:.6f}[voz]"
        )
        graph = ";".join([*delays, mix])
        self._run([*inputs, "-filter_complex", graph, "-map", "[voz]", str(destination)])

    def render(self, shots, voice, track, gain_db, total_frames, dissolve, destination):
        """Une los cuadros con difuminados y mezcla la pista bajo la voz, sin normalizar."""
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
        total = total_frames / FPS
        voice_in, music_in = len(shots), len(shots) + 1
        inputs += ["-i", str(voice), "-stream_loop", "-1", "-i", str(track)]
        fade = min(MUSIC_FADE_OUT, total / 2)
        graph += [
            f"[{music_in}:a]atrim=0:{total:.6f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={min(MUSIC_FADE_IN, total / 2):.3f},"
            f"afade=t=out:st={total - fade:.3f}:d={fade:.3f},volume={gain_db:.2f}dB[m]",
            f"[{voice_in}:a][m]amix=inputs=2:duration=first:normalize=0[mix]",
        ]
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

"""Adaptador al binario FFmpeg distribuido dentro del ambiente uv."""

import os
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg


class FFmpeg:
    def __init__(self, *, executable=None, runner=None):
        self.executable = executable or imageio_ffmpeg.get_ffmpeg_exe()
        self.runner = runner or subprocess.run

    def execute(self, arguments):
        return self.runner(arguments, check=True, capture_output=True, text=True)

    def version(self):
        return self.execute([self.executable, "-version"]).stdout.splitlines()[0]

    def duration(self, path):
        result = self.execute(
            [
                self.executable,
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-f",
                "null",
                "-",
                "-progress",
                "pipe:1",
                "-nostats",
            ]
        )
        values = [line for line in result.stdout.splitlines() if line.startswith("out_time_us=")]
        if not values or int(values[-1].split("=", 1)[1]) <= 0:
            raise ValueError("FFmpeg no pudo medir la narración unida.")
        return int(values[-1].split("=", 1)[1]) / 1_000_000

    def concat(self, audio_dir, sources, destination):
        list_fd, list_name = tempfile.mkstemp(dir=audio_dir, suffix=".txt")
        out_fd, out_name = tempfile.mkstemp(dir=audio_dir, suffix=".mp3")
        os.close(out_fd)
        Path(out_name).unlink()
        try:
            with os.fdopen(list_fd, "w") as stream:
                stream.writelines(f"file '{Path(path).name}'\n" for path in sources)
            self.execute(
                [
                    self.executable,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-f",
                    "concat",
                    "-safe",
                    "1",
                    "-i",
                    list_name,
                    "-map",
                    "0:a:0",
                    "-c",
                    "copy",
                    "-map_metadata",
                    "-1",
                    "-y",
                    out_name,
                ]
            )
            if not Path(out_name).is_file() or not Path(out_name).stat().st_size:
                raise ValueError("FFmpeg no produjo una narración válida.")
            os.replace(out_name, destination)
        finally:
            Path(list_name).unlink(missing_ok=True)
            Path(out_name).unlink(missing_ok=True)

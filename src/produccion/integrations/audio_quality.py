"""Controles reproducibles de decodificación, duración y silencios."""

import array
import math
import re
import subprocess

from produccion.integrations.ffmpeg import FFmpeg


class AudioInspector:
    policy = "audio-technical-v1"

    def __init__(self, media=None):
        self.media = media or FFmpeg()

    def inspect(self, path, text, *, simulated=False):
        try:
            result = subprocess.run(
                [
                    self.media.executable,
                    "-v",
                    "info",
                    "-xerror",
                    "-i",
                    str(path),
                    "-t",
                    "300",
                    "-f",
                    "s16le",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-",
                ],
                check=True,
                capture_output=True,
                timeout=60,
            )
        except (subprocess.SubprocessError, OSError):
            return {"passed": False, "issues": ["audio_decode_failed"], "duration_seconds": None}
        samples = array.array("h", result.stdout)
        duration = len(samples) / 16000
        issues = []
        parameters = re.search(
            r"Audio: mp3[^\n]*, 44100 Hz[^\n]*, 192 kb/s", result.stderr.decode(errors="replace")
        )
        if not parameters:
            issues.append("audio_source_parameters_invalid")
        if duration <= 0 or duration >= 300:
            issues.append("audio_duration_invalid")
        silent, longest, run = 0, 0, 0
        windows = [samples[i : i + 1600] for i in range(0, len(samples), 1600)]
        for block in windows:
            rms = math.sqrt(sum(float(v) ** 2 for v in block) / len(block)) / 32768
            if rms < 0.0032:
                silent += 1
                run += 1
                longest = max(longest, run)
            else:
                run = 0
        fraction = silent / max(1, len(windows))
        if not simulated:
            if fraction > 0.45 or longest >= 30:
                issues.append("audio_excessive_silence")
            rate = len(text.split()) / max(duration, 0.01)
            if not 0.8 <= rate <= 5.0:
                issues.append("audio_text_duration_mismatch")
        return dict(
            passed=not issues,
            issues=issues,
            duration_seconds=duration,
            longest_silence_seconds=longest / 10,
            silence_fraction=fraction,
            decoded_rate=16000,
            simulated=simulated,
            policy=self.policy,
        )

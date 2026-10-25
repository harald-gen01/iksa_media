"""Capas de audio del video completo como filtros de FFmpeg."""

from dataclasses import dataclass
from pathlib import Path

RAMP = 0.3  # Segundos para bajar y subir la música alrededor de la voz.


@dataclass(frozen=True)
class Layer:
    """Un audio colocado en el video; los tiempos de `duck` son del propio audio."""

    path: Path
    start: float
    gain_db: float = 0.0
    tempo: float = 1.0
    length: float | None = None
    fade_in: float = 0.0
    fade_out: float = 0.0
    duck: tuple[float, float, float] | None = None  # (inicio, fin, ganancia en dB)


def _volume(layer):
    if layer.duck is None:
        return f"volume={layer.gain_db:.2f}dB"
    begin, end, low = layer.duck
    full, duck = 10 ** (layer.gain_db / 20), 10 ** (low / 20)
    down, up = (
        f"{full}+({duck}-{full})*(t-({begin - RAMP}))/{RAMP}",
        f"{duck}+({full}-{duck})*(t-({end}))/{RAMP}",
    )
    level = (
        f"if(lt(t,{begin - RAMP}),{full},if(lt(t,{begin}),{down},"
        f"if(lt(t,{end}),{duck},if(lt(t,{end + RAMP}),{up},{full}))))"
    )
    return f"volume='{level}':eval=frame"


def chain(n, layer):
    steps = [f"atempo={layer.tempo}"] if layer.tempo != 1 else []
    steps += [f"atrim=0:{layer.length:.3f}"] if layer.length else []
    steps += ["asetpts=PTS-STARTPTS", _volume(layer)]
    if layer.fade_in:
        steps.append(f"afade=t=in:d={layer.fade_in:.3f}")
    if layer.fade_out and layer.length:
        steps.append(f"afade=t=out:st={layer.length - layer.fade_out:.3f}:d={layer.fade_out:.3f}")
    steps += [
        "aformat=sample_rates=48000:channel_layouts=stereo",
        f"adelay={round(layer.start * 1000)}:all=1",
    ]
    return f"[{n}:a]" + ",".join(steps) + f"[a{n}]"

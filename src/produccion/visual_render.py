"""Placas explicativas reproducibles; ningún modelo genera texto ni datos."""

import os
import tempfile
from pathlib import Path
from textwrap import fill

from pydantic import Field

from produccion.domain.models import Record, Text

_CACHE = Path(tempfile.gettempdir()) / "produccion-matplotlib-cache"
_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_CACHE))
os.environ.setdefault("XDG_CACHE_HOME", str(_CACHE))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


class Bar(Record):
    label: Text
    value: float = Field(gt=0)
    display: Text


class BarComparison(Record):
    kicker: str = ""
    title: Text
    bars: list[Bar] = Field(min_length=2, max_length=2)
    highlight: str = ""
    # Unidad común de ambos valores; se muestra bajo cada cifra.
    unit: str = ""
    source: Text


def render_bar_comparison(spec: BarComparison, destination: Path) -> Path:
    """Renderiza una comparación 16:9 desde valores y textos literales."""
    destination = destination.resolve()
    if destination.exists():
        raise ValueError(f"El destino ya existe: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp.png")
    if temporary.exists():
        raise ValueError(f"Existe un render temporal pendiente: {temporary}")

    figure = plt.figure(figsize=(16, 9), dpi=120, facecolor="#0b0f14")
    # Con nota, la gráfica sube para dejarle espacio debajo de las etiquetas.
    bottom = 0.27 if spec.highlight else 0.19
    axis = figure.add_axes((0.08, bottom, 0.84, 0.68 - bottom), facecolor="#0b0f14")
    bars = axis.bar(
        [0, 1],
        [item.value for item in spec.bars],
        width=0.46,
        color=["#596675", "#3281f7"],
    )
    axis.set_ylim(0, max(item.value for item in spec.bars) * 1.36)
    axis.set_xlim(-0.65, 1.65)
    axis.set_xticks([0, 1], [item.label for item in spec.bars])
    axis.tick_params(axis="x", colors="#aeb8c4", labelsize=19, pad=14, length=0)
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.axhline(0, color="#34404d", linewidth=1.4)
    step = axis.get_ylim()[1]
    for rectangle, item in zip(bars, spec.bars):
        center = rectangle.get_x() + rectangle.get_width() / 2
        if spec.unit:
            axis.text(
                center, rectangle.get_height() + step * 0.03, spec.unit,
                ha="center", va="bottom", color="#aeb8c4", fontsize=16,
            )
        axis.text(
            center,
            rectangle.get_height() + step * (0.095 if spec.unit else 0.03),
            item.display,
            ha="center",
            va="bottom",
            color="#f2f0ea",
            fontsize=27,
            fontweight="bold",
        )

    if spec.kicker:
        figure.text(0.08, 0.88, spec.kicker, color="#6da6ff", fontsize=18, fontweight="bold")
    figure.text(
        0.08, 0.79, fill(spec.title, 52), color="#f2f0ea", fontsize=31,
        fontweight="bold", va="top", linespacing=1.05,
    )
    if spec.highlight:
        # Se parte en renglones y se alinea con el título: nunca sale del margen.
        figure.text(
            0.08,
            0.105,
            fill(spec.highlight, 78),
            ha="left",
            va="center",
            color="#8ab9ff",
            fontsize=19,
            fontweight="bold",
            linespacing=1.2,
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "#16253a", "edgecolor": "none"},
        )
    # La fuente va sola en su renglón: una URL no se parte ni choca con otro bloque.
    source = fill(spec.source, 120, break_long_words=False, break_on_hyphens=False)
    figure.text(0.08, 0.02, source, color="#a4afbb", fontsize=13, va="bottom")
    try:
        figure.savefig(temporary, dpi=120, facecolor=figure.get_facecolor(), metadata={})
        temporary.replace(destination)
    finally:
        plt.close(figure)
        if temporary.exists():
            temporary.unlink()
    return destination

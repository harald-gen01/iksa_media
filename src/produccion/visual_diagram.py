"""Diagramas editoriales reproducibles sin texto ni formas generadas por IA."""

from pathlib import Path
from textwrap import fill
from typing import Literal

from matplotlib.patches import Circle, FancyBboxPatch
from pydantic import Field

from produccion.domain.models import Record, Text
from produccion.visual_render import plt


class DiagramItem(Record):
    label: Text
    detail: str | None = None


class DiagramSpec(Record):
    kind: Literal["cards", "timeline", "network", "venn"]
    kicker: Text
    title: Text
    items: list[DiagramItem] = Field(min_length=2, max_length=5)
    footer: str | None = None


def render_diagram(spec: DiagramSpec, destination: Path) -> Path:
    """Renderiza un diagrama 16:9 con una de cuatro gramáticas simples."""
    destination = destination.resolve()
    if destination.exists():
        raise ValueError(f"El destino ya existe: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp.png")
    if temporary.exists():
        raise ValueError(f"Existe un render temporal pendiente: {temporary}")
    figure = plt.figure(figsize=(16, 9), dpi=120, facecolor="#0b0f14")
    axis = figure.add_axes((0, 0, 1, 1), facecolor="#0b0f14")
    axis.set(xlim=(0, 16), ylim=(0, 9))
    axis.axis("off")
    figure.text(0.07, 0.89, spec.kicker, color="#6da6ff", fontsize=18, weight="bold")
    figure.text(
        0.07, 0.80, fill(spec.title, 52), color="#f2f0ea", fontsize=31,
        weight="bold", va="top", linespacing=1.05,
    )
    globals()[f"_{spec.kind}"](axis, spec.items)
    if spec.footer:
        figure.text(0.07, 0.06, spec.footer, color="#778391", fontsize=11)
    try:
        figure.savefig(temporary, dpi=120, facecolor=figure.get_facecolor(), metadata={})
        temporary.replace(destination)
    finally:
        plt.close(figure)
        if temporary.exists():
            temporary.unlink()
    return destination


def _cards(axis, items):
    width = 12.8 / len(items)
    for index, item in enumerate(items):
        x = 1.25 + index * width
        box = FancyBboxPatch(
            (x, 2.3), width - 0.35, 3.5,
            boxstyle="round,pad=0.08,rounding_size=0.15",
            facecolor="#15202c", edgecolor="#33475c", linewidth=2,
        )
        axis.add_patch(box)
        axis.text(x + 0.3, 5.15, f"{index + 1:02d}", color="#6da6ff", fontsize=18)
        axis.text(x + 0.3, 4.35, fill(item.label, 18), color="#f2f0ea", fontsize=20,
                  weight="bold", va="top")
        if item.detail:
            axis.text(x + 0.3, 3.25, fill(item.detail, 25), color="#9aa7b5", fontsize=14,
                      va="top")


def _timeline(axis, items):
    xs = [1.5 + index * 13 / (len(items) - 1) for index in range(len(items))]
    axis.plot((xs[0], xs[-1]), (4.0, 4.0), color="#405163", linewidth=4)
    for index, (x, item) in enumerate(zip(xs, items)):
        color = "#6da6ff" if index == len(items) - 1 else "#8e9aa7"
        axis.add_patch(Circle((x, 4.0), 0.18, color=color))
        axis.text(x, 4.65, fill(item.label, 16), ha="center", color="#f2f0ea",
                  fontsize=17, weight="bold")
        if item.detail:
            axis.text(x, 3.35, fill(item.detail, 20), ha="center", va="top",
                      color="#9aa7b5", fontsize=13)


def _network(axis, items):
    center = (8, 4.1)
    axis.add_patch(Circle(center, 0.95, facecolor="#1d4775", edgecolor="#6da6ff", linewidth=3))
    axis.text(*center, fill(items[0].label, 12), ha="center", va="center",
              color="#f2f0ea", fontsize=18, weight="bold")
    positions = [(3, 5.3), (13, 5.3), (3, 2.5), (13, 2.5)]
    for index, item in enumerate(items[1:]):
        x, y = positions[index]
        axis.plot((center[0], x), (center[1], y), color="#405163", linewidth=2,
                  linestyle="--" if index % 2 else "-")
        axis.add_patch(Circle((x, y), 0.72, facecolor="#15202c", edgecolor="#73869a", linewidth=2))
        axis.text(x, y, fill(item.label, 11), ha="center", va="center",
                  color="#e4e8ec", fontsize=15, weight="bold")


def _venn(axis, items):
    positions = [(6.2, 4.2), (9.8, 4.2), (8.0, 2.9)]
    for index, item in enumerate(items[:3]):
        x, y = positions[index]
        axis.add_patch(Circle((x, y), 2.0, facecolor=(0.18, 0.45, 0.82, 0.18),
                              edgecolor="#6da6ff", linewidth=2))
        axis.text(x, y + (1.15 if index < 2 else -1.15), fill(item.label, 18),
                  ha="center", va="center", color="#f2f0ea", fontsize=17, weight="bold")
    axis.text(8, 4.0, "LÍMITES NO\nOBSERVABLES", ha="center", va="center",
              color="#b7c5d4", fontsize=14, weight="bold")

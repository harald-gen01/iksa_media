import pytest
from PIL import Image

from produccion.visual_diagram import DiagramItem, DiagramSpec, render_diagram


@pytest.mark.parametrize("kind", ["cards", "timeline", "network", "venn"])
def test_renders_each_diagram_grammar(tmp_path, kind):
    count = 5 if kind == "network" else 3
    spec = DiagramSpec(
        kind=kind,
        kicker="PRUEBA",
        title="Composición determinística",
        items=[DiagramItem(label=f"Elemento {index}") for index in range(count)],
    )
    target = render_diagram(spec, tmp_path / f"{kind}.png")

    with Image.open(target) as image:
        assert image.size == (1920, 1080)


def test_refuses_to_overwrite_diagram(tmp_path):
    target = tmp_path / "existente.png"
    target.write_bytes(b"usuario")
    spec = DiagramSpec(
        kind="cards",
        kicker="K",
        title="T",
        items=[DiagramItem(label="A"), DiagramItem(label="B")],
    )

    with pytest.raises(ValueError, match="ya existe"):
        render_diagram(spec, target)
    assert target.read_bytes() == b"usuario"

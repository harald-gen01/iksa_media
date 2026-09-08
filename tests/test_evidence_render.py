"""La composición de evidencia conserva píxeles reales y no sobrescribe."""

import pytest
from PIL import Image

from produccion.evidence_render import EvidenceComposition, compose_evidence


def spec():
    return EvidenceComposition(
        heading="FUENTE OFICIAL",
        caption="Dato exacto",
        source_url="https://example.invalid/source",
        crop_box=(10, 10, 90, 90),
    )


def test_composer_produces_png_16_9(tmp_path):
    source = tmp_path / "source.png"
    Image.new("RGB", (100, 100), "white").save(source)
    target = compose_evidence(source, spec(), tmp_path / "result.png")
    with Image.open(target) as image:
        assert image.format == "PNG"
        assert image.size == (1920, 1080)


def test_composer_rejects_missing_source_overwrite_and_bad_crop(tmp_path):
    with pytest.raises(ValueError, match="no existe"):
        compose_evidence(tmp_path / "missing.png", spec(), tmp_path / "result.png")
    source, target = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGB", (100, 100), "white").save(source)
    target.write_bytes(b"keep")
    with pytest.raises(ValueError, match="ya existe"):
        compose_evidence(source, spec(), target)
    invalid = spec().model_copy(update={"crop_box": (10, 10, 5, 5)})
    with pytest.raises(ValueError, match="recorte"):
        compose_evidence(source, invalid, tmp_path / "other.png")


def test_composer_accepts_three_exact_crops(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGB", (400, 400), "white").save(source)
    multi = spec().model_copy(
        update={
            "crop_box": None,
            "crop_boxes": [(0, 0, 400, 80), (0, 120, 400, 200), (0, 240, 400, 320)],
        }
    )

    assert compose_evidence(source, multi, target).exists()

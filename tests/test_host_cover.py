"""Portada para YouTube con el conductor: un rechazo la rehace y reanudar no paga."""

import io
from types import SimpleNamespace

import pytest
from music_helpers import allow
from PIL import Image
from production_helpers import production_flow
from test_host_pieces import FakeReviewer

from produccion.domain.automation import AutomationFailure
from produccion.orchestration.host_cover import host_cover
from produccion.orchestration.host_cover_inputs import without_metadata
from produccion.storage.consumption_documents import load_ledger


class FakeEditor:
    name, model = "openai", "imagen-prueba"

    def __init__(self):
        self.calls = []

    def edit(self, prompt, images):
        self.calls.append([name for name, _, _ in images])
        data = io.BytesIO()
        Image.new("RGB", (1536, 1024), (30, 30, len(self.calls))).save(data, "PNG")
        return data.getvalue()


class Rejected(Exception):
    status_code = 400


class RejectingEditor(FakeEditor):
    def edit(self, prompt, images):
        raise Rejected


def test_rejected_cover_is_redone_and_resuming_pays_nothing(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    runner.run(root, max_actions=100)
    allow(engine.store, root, 16)
    photo = tmp_path / "yo.jpg"
    Image.new("RGB", (300, 500), (0, 160, 60)).save(photo, "JPEG")
    brand = SimpleNamespace(host_photos=[SimpleNamespace(path=str(photo), gesture="serio")])
    images, reviewer = FakeEditor(), FakeReviewer(engine.registry, ["CORREGIR", "APROBADO"])
    state, path = host_cover(engine.store, images, reviewer, root, brand)
    assert path == "video_final/portada_youtube_v001.png" and (root / path).is_file()
    # La escena sin texto de la miniatura y la foto van al generador; la foto, también a Gemini.
    assert images.calls == [["escena.png", "conductor"]] * 2 and len(reviewer.requests) == 2
    media = reviewer.requests[-1].input["media"]
    assert [m["mime_type"] for m in media] == ["image/png", "image/jpeg"]
    assert engine.store.verify(root)[1] == []
    _, again = host_cover(engine.store, images, reviewer, root, brand)
    assert again == path and (len(images.calls), len(reviewer.requests)) == (2, 2)


def test_rejected_request_stops_and_resuming_retries(tmp_path):
    engine, root, _, runner = production_flow(tmp_path)
    runner.run(root, max_actions=100)
    allow(engine.store, root, 16)
    photo = tmp_path / "yo.jpg"
    Image.new("RGB", (300, 500), (0, 160, 60)).save(photo, "JPEG")
    brand = SimpleNamespace(host_photos=[SimpleNamespace(path=str(photo), gesture="serio")])
    reviewer = FakeReviewer(engine.registry, ["APROBADO"])
    with pytest.raises(AutomationFailure) as stopped:
        host_cover(engine.store, RejectingEditor(), reviewer, root, brand)
    assert stopped.value.block.code == "OUTPUT_REJECTED"
    attempt = load_ledger(engine.store.load(root)).attempts[-1]
    assert attempt.status == "not_sent"
    # Reanudar no exige resolver la reserva a mano.
    _, path = host_cover(engine.store, FakeEditor(), reviewer, root, brand)
    assert (root / path).is_file()


def test_photo_leaves_without_metadata():
    exif, data = Image.Exif(), io.BytesIO()
    exif[271] = "MarcaDeCamara"
    exif.get_ifd(0x8825)[1] = "N"
    Image.new("RGB", (30, 50), (0, 160, 60)).save(data, "JPEG", exif=exif, comment=b"privado")
    assert b"MarcaDeCamara" in data.getvalue() and b"privado" in data.getvalue()
    clean = without_metadata(data.getvalue())
    assert b"MarcaDeCamara" not in clean and b"privado" not in clean
    with Image.open(io.BytesIO(clean)) as image:
        assert image.size == (30, 50) and not image.getexif()

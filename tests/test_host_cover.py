"""Portada para YouTube con el conductor: un rechazo la rehace y reanudar no paga."""

import io
from types import SimpleNamespace

from music_helpers import allow
from PIL import Image
from production_helpers import production_flow
from test_host_pieces import FakeReviewer

from produccion.orchestration.host_cover import host_cover


class FakeEditor:
    name, model = "openai", "imagen-prueba"

    def __init__(self):
        self.calls = []

    def edit(self, prompt, images):
        self.calls.append([name for name, _, _ in images])
        data = io.BytesIO()
        Image.new("RGB", (1536, 1024), (30, 30, len(self.calls))).save(data, "PNG")
        return data.getvalue()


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

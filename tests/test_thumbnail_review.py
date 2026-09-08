import json

import pytest

from produccion.domain.contribution import ContributionReceipt
from produccion.storage.contribution_store import ContributionStore
from produccion.storage.project_store import digest
from produccion.storage.thumbnail_review_store import ThumbnailReviewStore


def test_thumbnail_review_is_auditable_and_idempotent(hito7_project):
    _, root, engine, _ = hito7_project()
    state = engine.store.load(root)
    thumbnail_id = "miniatura_youtube_v001"
    data = b"miniatura de prueba"
    (root / state.artifacts[thumbnail_id].path).write_bytes(data)
    receipt = ContributionReceipt(
        artifact_id=thumbnail_id,
        sha256=digest(data),
        origin="Generación ficticia local",
        registered_by="Usuario de prueba",
    )
    ContributionStore(engine.store).register(root, receipt, "youtube_thumbnail")
    store = ThumbnailReviewStore(engine.store)
    approved = store.approve(root)
    review_id = "revision_miniatura_youtube_v001"
    review = json.loads((root / approved.artifacts[review_id].path).read_text())
    assert review["decision"] == "APROBADA"
    assert review["sha256"] == digest(data)
    assert len(approved.approvals) == 2
    before = (root / "project.json").read_bytes()
    assert store.approve(root) == approved
    assert (root / "project.json").read_bytes() == before


def test_thumbnail_review_rejects_pending_file(hito7_project):
    _, root, engine, _ = hito7_project()
    with pytest.raises(ValueError, match="producida y registrada"):
        ThumbnailReviewStore(engine.store).approve(root)

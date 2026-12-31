"""Entradas de la portada para YouTube: la miniatura vigente, la foto y la revisión."""

import hashlib
import io
from pathlib import Path

from PIL import Image, ImageOps

from produccion.domain.host_pieces import FOLDER
from produccion.domain.layout import contained_path
from produccion.domain.production_review import ProductionReviewInput
from produccion.storage.authorization import artifact_document
from produccion.storage.files import atomic_write

PROMPT = (
    "Primera imagen: la escena de una miniatura de YouTube, horizontal 16:9, con el tercio "
    "izquierdo oscuro. Segunda imagen: foto del conductor sobre fondo verde. Integra a esa "
    "persona en la escena, grande en la mitad derecha, del pecho hacia arriba, mirando a "
    "cámara, con la luz y el color de la escena. Conserva exactamente su rostro, rasgos, "
    "lentes, peinado, barba, edad y ropa; no lo embellezcas ni lo cambies. Quita todo el "
    "fondo verde y cualquier borde verde. Mantén la escena y deja el tercio izquierdo oscuro "
    "y vacío. No agregues otras personas, texto, letras, cifras, logotipos ni marcas."
)
USE = (
    "Portada para subir a YouTube: la escena y el texto de la miniatura con el conductor a "
    "la derecha. La segunda imagen es la foto de referencia del conductor y no forma parte "
    "de la portada. Rechaza si el rostro no es claramente la misma persona de la foto "
    "(rasgos, lentes, peinado, barba y edad), si aparece otra persona, si quedan fondo o "
    "bordes verdes, o si hay texto generado distinto del texto compuesto."
)
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def thumbnail_source(state):
    """(id, recibo del fondo) de la miniatura vigente, la misma de la apertura."""
    keys = [
        k
        for k, ref in state.artifacts.items()
        if ref.kind == "youtube_thumbnail" and ref.status in ("produced", "approved")
    ]
    if not keys:
        raise ValueError("La portada con el conductor requiere la miniatura producida.")
    key, sha = keys[-1], state.artifacts[keys[-1]].sha256
    for artifact_id, ref in reversed(state.artifacts.items()):
        if ref.kind == "asset_response":
            document = artifact_document(state, artifact_id)
            if document["specification"].get("target_id") == key and (
                document["output_sha256"] == sha
            ):
                return key, artifact_id
    raise ValueError("La miniatura vigente no conserva el recibo de su fondo.")


def without_metadata(data):
    """La misma foto sin EXIF, GPS ni otros metadatos; el original no se toca."""
    output = io.BytesIO()
    with Image.open(io.BytesIO(data)) as opened:
        # Un JPEG de iPhone puede traer otras imágenes dentro (MPO); solo sale la principal.
        kind = "JPEG" if opened.format == "MPO" else opened.format
        color = opened.info.get("icc_profile")
        image = ImageOps.exif_transpose(opened)
        image.info = {}
        image.save(output, kind, quality=95, subsampling=0, icc_profile=color)
    return output.getvalue()


def host_photo(projects, state, brand):
    """Primera foto del perfil, sin metadatos, en el proyecto: (ruta, hash, bytes, MIME)."""
    source = Path(brand.host_photos[0].path)
    mime = MIME.get(source.suffix.lower())
    if mime is None or not source.is_file():
        raise ValueError(f"La foto del conductor {source} no existe o no es JPG, PNG o WEBP.")
    data = without_metadata(source.read_bytes())
    sha = hashlib.sha256(data).hexdigest()
    path = f"{FOLDER}/foto_conductor_{sha[:16]}{source.suffix.lower()}"
    target = contained_path(state.root, path)
    if not target.is_file() or projects.file_digest(target) != sha:
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(target, data)
    return path, sha, data, mime


def review_input(receipt, photo, thumbnail_id, title):
    """La portada y, como referencia, la foto del conductor."""
    return ProductionReviewInput(
        target_id="portada_youtube",
        target_sha256=receipt.sha256,
        resource_key=f"host_cover:{thumbnail_id}",
        kind="image",
        material=receipt.prompt,
        context={"use": USE, "title": title, "copy": receipt.copy_text},
        media=[
            {"path": receipt.path, "sha256": receipt.sha256, "mime_type": "image/png"},
            {"path": photo[0], "sha256": photo[1], "mime_type": photo[3]},
        ],
    )

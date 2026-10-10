"""PDFs mínimos reales para probar extracción sin red ni proveedores."""

import io

from PIL import Image


def text_pdf(*, vector=False, numbers=False):
    lines = ["This document contains selectable evidence."] * 6
    if numbers:
        lines.append("10 20 30 40 50 60")
    stream = b"BT /F1 10 Tf 20 250 Td 14 TL\n"
    stream += b"".join(f"({line}) Tj T*\n".encode() for line in lines) + b"ET\n"
    if vector:
        stream += b"20 20 50 50 re S\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 300] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
    ]
    data, offsets = b"%PDF-1.4\n", [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    position = len(data)
    data += b"xref\n0 6\n0000000000 65535 f \n"
    data += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:])
    return data + f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{position}\n%%EOF\n".encode()


def scanned_pdf(pages=1):
    buffer = io.BytesIO()
    with Image.new("RGB", (200, 200), "white") as image:
        image.save(buffer, format="PDF", save_all=True, append_images=[image] * (pages - 1))
    return buffer.getvalue()


def noisy_scanned_pdf(pages=30, side=200):
    buffer = io.BytesIO()
    image = Image.effect_noise((side, side), 100).convert("RGB")
    with image:
        image.save(buffer, format="PDF", save_all=True, append_images=[image] * (pages - 1))
    return buffer.getvalue()


class DocumentFetcher:
    def __init__(self, data):
        self.data, self.calls = data, 0

    def fetch(self, url, *, document_only):
        assert document_only
        self.calls += 1
        return self.data, "application/pdf"


def long_text_pdf(pages, special):
    """PDF de texto con una cifra distinta por página; `special` asigna texto a páginas."""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure

    buffer = io.BytesIO()
    with matplotlib.rc_context({"pdf.fonttype": 42}), PdfPages(buffer) as pdf:
        for number in range(1, pages + 1):
            figure = Figure(figsize=(4, 3))
            figure.text(0.1, 0.6, special.get(number, f"Relleno de la hoja {number}."))
            filler = "Texto seleccionable " * 6 + "para superar el umbral visual. " * 3
            figure.text(0.1, 0.4, filler)
            pdf.savefig(figure)
    return buffer.getvalue()

"""Extraer texto de un HTML ya obtenido; este módulo no ejecuta código ni consulta enlaces."""

from html.parser import HTMLParser


class DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.stack = []
        self.html = False
        self.limited = False
        self.events = 0

    def handle_starttag(self, tag, attrs):
        self.events += 1
        if self.events > 100_000 or len(self.stack) > 200:
            raise ValueError("HTML_STRUCTURE_LIMIT")
        attributes = dict(attrs)
        self.html |= tag == "html"
        hidden = (
            bool(self.stack and self.stack[-1][1])
            or tag in ("script", "style", "head", "template", "noscript")
            or "hidden" in attributes
            or attributes.get("aria-hidden") == "true"
        )
        void = tag in (
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        )
        if not void:
            self.stack.append((tag, hidden))
        if hidden:
            return
        if tag in ("img", "svg", "canvas", "iframe", "object", "embed"):
            self.limited = True
        if tag in ("td", "th"):
            self.parts.append(" | ")
            if attributes.get("colspan", "1") != "1" or attributes.get("rowspan", "1") != "1":
                self.limited = True
        if tag in ("p", "div", "section", "article", "tr", "li", "br", "hr"):
            self.parts.append("\n")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append("\n" + "#" * int(tag[1]) + " ")

    def handle_endtag(self, tag):
        hidden = bool(self.stack and self.stack[-1][1])
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break
        if not hidden and tag in (
            "p",
            "div",
            "section",
            "article",
            "tr",
            "li",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "table",
        ):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.stack or not self.stack[-1][1]:
            self.parts.append(data.replace("|", "\\|"))


def extract_html(data, *, rendered_sha256=None):
    if not data or len(data) > 2_000_000:
        raise ValueError("HTML_SIZE_LIMIT")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("HTML_ENCODING_UNSUPPORTED") from None
    parser = DocumentParser()
    parser.feed(text)
    parser.close()
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    body = "\n".join(line for line in lines if line)
    if not parser.html or len(body) < 80 or len(body) > 200_000:
        raise ValueError("HTML_CONTENT_UNAVAILABLE")
    normalized = body.casefold()
    challenge = (
        "not a bot" in normalized
        and ("javascript" in normalized or "checking" in normalized or "loading" in normalized)
    ) or (
        ("captcha" in normalized or "verify you are human" in normalized)
        and ("javascript" in normalized or "browser" in normalized)
    )
    if challenge:
        raise ValueError("HTML_ACCESS_CHALLENGE")
    note = (
        "Texto estático; no se ejecutó JavaScript ni se cargaron CSS o recursos externos. "
        "No demuestra integridad visual ni disponibilidad de contenido dinámico."
    )
    if rendered_sha256:
        note = (
            "Texto derivado: el HTML original no lo contenía y se obtuvo del DOM tras ejecutar "
            "JavaScript en un navegador aislado, sin sesión ni credenciales. No es el archivo "
            f"original. SHA-256 del DOM renderizado: {rendered_sha256}."
        )
    if parser.limited:
        note += " Hay imágenes, recursos embebidos o celdas combinadas sin representación completa."
    markdown = f"# Documento HTML\n\n{note}\n\n## Texto extraído\n\n{body}\n"
    return 0, {"contenido.md": markdown.encode()}

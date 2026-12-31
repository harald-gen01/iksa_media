"""El navegador aislado recupera texto público que depende de JavaScript y respeta candados."""

import socketserver
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from tls_helper import serve_tls

from produccion.integrations import browser_worker
from produccion.integrations.browser_fetch import extract_html_source
from produccion.integrations.browser_worker import render

FACT = "El 56.3 por ciento de las mujeres cuidadoras participa en el mercado laboral del país."
PAGES = {
    "/dinamica": "<html><body><div id=a></div><script>document.getElementById('a').innerHTML="
    f"'<h1>Informe</h1><p>{FACT}</p>'</script></body></html>",
    "/login": "<html><body><form><input type=password></form><p>Inicia sesión.</p></body></html>",
    "/privado": "<html><body><script>location.href='/login'</script></body></html>",
    "/prohibido": "",
    "/muro": "<html><body><iframe src='/recaptcha/anchor'></iframe><p>Verifica.</p></body></html>",
    "/formulario": "<html><body><h1>Informe</h1>" + f"<p>{FACT}</p>" * 8
    + "<iframe src='/recaptcha/anchor'></iframe></body></html>",
    "/ventana": f"<html><body><p>{FACT}</p><script>open('/salto');"
    "fetch('/salto',{mode:'no-cors'}).catch(()=>0)</script></body></html>",
    "/recaptcha/anchor": "<html><body></body></html>",
}

HITS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.headers["Host"].split(":")[0], self.path))
        if self.path == "/salto":
            self.send_response(302)
            self.send_header("Location", f"https://localhost:{self.server.server_port}/secreto")
            return self.end_headers()
        if self.path == "/sin_cifrar":
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1:81/")
            return self.end_headers()
        body = PAGES.get(self.path)
        self.send_response(403 if self.path == "/prohibido" else 200 if body is not None else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((body or "").encode())

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    def server_bind(self):  # Evita la consulta DNS inversa de HTTPServer, lenta en macOS.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


@pytest.fixture(scope="module")
def site(monkeypatch_module, tmp_path_factory):
    server = Server(("127.0.0.1", 0), Handler)
    serve_tls(server, tmp_path_factory.mktemp("tls"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"https://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def monkeypatch_module():
    patch = pytest.MonkeyPatch()
    patch.setenv("PLAYWRIGHT_BROWSERS_PATH", "0")
    # Solo aquí se acepta el certificado de prueba; el motor siempre lo valida.
    patch.setattr(browser_worker, "ARGS", [*browser_worker.ARGS, "--ignore-certificate-errors"])
    yield patch
    patch.undo()


def only_loopback(host, port):
    return [host] if host == "127.0.0.1" else []


def local(url):
    try:
        return render(url, resolve=only_loopback, timeout=10_000)
    except ValueError as error:
        if str(error) == "SOURCE_BROWSER_UNAVAILABLE":
            pytest.skip("Chromium no está instalado en el ambiente virtual.")
        raise


def test_javascript_content_is_recovered_and_declared_as_derived(site):
    static = PAGES["/dinamica"].encode()
    with pytest.raises(ValueError, match="HTML_CONTENT_UNAVAILABLE"):
        extract_html_source(static, site + "/dinamica")

    class Renderer:
        def render(self, url):
            return local(url)[0]

    pages, files, rendered = extract_html_source(static, site + "/dinamica", Renderer())
    content = files["contenido.md"].decode()
    assert rendered and pages == 0 and FACT in content
    assert "Texto derivado" in content and "No es el archivo original" in content


def test_verification_widget_beside_real_content_is_not_a_wall(site):
    html, _ = local(site + "/formulario")
    assert FACT.encode() in html


@pytest.mark.parametrize("path", ["/privado", "/prohibido", "/muro"])
def test_login_walls_and_denials_are_not_bypassed(site, path):
    with pytest.raises(ValueError, match="SOURCE_ACCESS_CONTROL"):
        local(site + path)


def test_private_network_is_unreachable_by_default(site):
    with pytest.raises(ValueError, match="SOURCE_BROWSER_FAILED"):
        try:
            render(site + "/dinamica", timeout=10_000)
        except ValueError as error:
            if str(error) == "SOURCE_BROWSER_UNAVAILABLE":
                pytest.skip("Chromium no está instalado en el ambiente virtual.")
            raise


def test_redirects_and_popups_cannot_reach_a_blocked_host(site):
    HITS.clear()
    local(site + "/ventana")
    with pytest.raises(ValueError, match="SOURCE_BROWSER_FAILED"):
        local(site + "/salto")
    assert ("127.0.0.1", "/salto") in HITS
    assert not [hit for hit in HITS if hit[0] == "localhost"]


def test_plain_http_never_leaves_the_browser(site):
    asked = []

    def resolve(host, port):
        asked.append(port)
        return only_loopback(host, port)

    for url in (site + "/sin_cifrar", "http://127.0.0.1:81/"):
        with pytest.raises(ValueError, match="SOURCE_BROWSER_FAILED"):
            render(url, resolve=resolve, timeout=10_000)
    assert set(asked) == {int(site.rsplit(":", 1)[1])}

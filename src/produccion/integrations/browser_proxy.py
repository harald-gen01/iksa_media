"""Única salida de red del navegador: conecta solo con la dirección pública que validó."""

import selectors
import socket
import socketserver
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

from produccion.integrations.public_address import is_public

PORTS = (80, 443)
MAX_CONNECTIONS = 64
MAX_REQUEST_BYTES = 1_000_000
MAX_CONNECTION_BYTES = 50_000_000
HOP_HEADERS = {"proxy-connection", "proxy-authorization", "connection", "keep-alive"}


def public_addresses(host, port):
    """Direcciones del host, o ninguna si alguna es privada o el puerto no es web."""
    if port not in PORTS:
        return []
    try:
        found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return []
    addresses = list(dict.fromkeys(entry[4][0] for entry in found))
    if any(not is_public(address) for address in addresses):
        return []
    return addresses


class _Handler(BaseHTTPRequestHandler):
    rbufsize = 0
    timeout = 30

    def _connect(self, host, port):
        # Se conecta a la IP ya validada: el nombre no vuelve a resolverse.
        for address in self.server.resolve(host, port) if host else ():
            try:
                return socket.create_connection((address, port), timeout=15)
            except OSError:
                continue
        return None

    def _relay(self, upstream, *, both):
        moved = 0
        with selectors.DefaultSelector() as selector:
            selector.register(upstream, selectors.EVENT_READ, self.connection)
            if both:
                selector.register(self.connection, selectors.EVENT_READ, upstream)
            while ready := selector.select(self.timeout):
                for key, _ in ready:
                    data = key.fileobj.recv(65_536)
                    moved += len(data)
                    if not data or moved > MAX_CONNECTION_BYTES:
                        return
                    key.data.sendall(data)

    def do_CONNECT(self):
        self.close_connection = True
        parts = urlsplit("//" + self.path)
        upstream = self._connect(parts.hostname, parts.port or 443)
        if upstream is None:
            return  # Destino no permitido: se cierra sin responder.
        with upstream:
            self.connection.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            self._relay(upstream, both=True)

    def _forward(self):
        self.close_connection = True
        parts = urlsplit(self.path)
        size = int(self.headers.get("Content-Length") or 0)
        if parts.scheme != "http" or not 0 <= size <= MAX_REQUEST_BYTES:
            return
        upstream = self._connect(parts.hostname, parts.port or 80)
        if upstream is None:
            return
        with upstream:
            target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            lines = [f"{self.command} {target} HTTP/1.1"]
            lines += [f"{k}: {v}" for k, v in self.headers.items() if k.lower() not in HOP_HEADERS]
            body = self.rfile.read(size)
            head = "\r\n".join([*lines, "Connection: close", "", ""])
            upstream.sendall(head.encode("latin-1") + body)
            self._relay(upstream, both=False)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _forward

    def log_message(self, *args):
        pass


class _Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    block_on_close = False

    def __init__(self, *args):
        super().__init__(*args)
        self.slots = threading.BoundedSemaphore(MAX_CONNECTIONS)

    def process_request(self, request, client_address):
        if self.slots.acquire(blocking=False):
            super().process_request(request, client_address)
        else:
            self.shutdown_request(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        pass  # Una conexión cortada no interesa; el navegador reporta su propio fallo.


@contextmanager
def filtered_proxy(resolve=public_addresses):
    """URL de un proxy local que vive mientras dura la visita."""
    with _Server(("127.0.0.1", 0), _Handler) as server:
        server.resolve = resolve
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}"
        finally:
            server.shutdown()

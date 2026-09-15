"""HTML mantiene controles de URL y rechaza headers antes de leer."""

import http.client
import io
import socket
from types import SimpleNamespace

import pytest

from produccion.integrations.source_fetch import SourceFetcher


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/report",
        "https://example.com:8443/report",
        "https://user:pass@example.com/report",
        "https://demo.trycloudflare.com/report",
    ],
)
def test_html_unsafe_url_is_rejected_before_dns(monkeypatch, url):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **kw: pytest.fail("No DNS"))
    with pytest.raises(ValueError):
        SourceFetcher().fetch(url, document_only=True)


def test_html_private_address_is_rejected_before_connect(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("127.0.0.1", 443))])
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda *a, **kw: pytest.fail("No conectar"))
    with pytest.raises(ValueError, match="red privada"):
        SourceFetcher().fetch("https://example.com/report", document_only=True)


@pytest.mark.parametrize(
    "status,mime,encoding,success",
    [
        (200, "text/html", "identity", True),
        (302, "text/html", "identity", False),
        (200, "application/json", "identity", False),
        (200, "text/csv", "identity", False),
        (200, "text/html", "gzip", False),
    ],
)
def test_html_transport_checks_headers_before_read(monkeypatch, status, mime, encoding, success):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    raw = b"<html><body>Static document</body></html>"
    stream = io.BytesIO(raw)
    headers = {"Content-Type": mime, "Content-Encoding": encoding}

    def read(size):
        assert success, "No leer un tipo/recurso rechazado"
        return stream.read1(size)

    response = SimpleNamespace(status=status, getheader=headers.get, read1=read)
    closed = []
    connection = SimpleNamespace(
        request=lambda *a, **kw: None,
        getresponse=lambda: response,
        close=lambda: closed.append(True),
    )
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda *a, **kw: connection)
    if success:
        assert SourceFetcher().fetch("https://example.com/report", document_only=True) == (
            raw,
            mime,
        )
    else:
        with pytest.raises(ValueError):
            SourceFetcher().fetch("https://example.com/report", document_only=True)
    assert closed == [True]

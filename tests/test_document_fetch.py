"""HTTPS directo, firma, tamaño y dirección fijada antes de recibir un PDF."""

import http.client
import io
import socket
import ssl
import time
from types import SimpleNamespace

import pytest

from produccion.integrations.source_fetch import SourceFetcher


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/a.pdf",
        "https://example.com:80/a.pdf",
        "https://u:p@example.com/a.pdf",
        "https://test.ngrok-free.app/a.pdf",
    ],
)
def test_unsafe_document_urls_fail_before_dns(url, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **kw: pytest.fail("No consultar DNS"))
    with pytest.raises(ValueError):
        SourceFetcher().fetch(url, pdf_only=True)
    if "ngrok" not in url:  # Las imágenes de evidencia siguen la misma regla.
        with pytest.raises(ValueError):
            SourceFetcher().fetch(url)


@pytest.mark.parametrize(
    "mime,data,error",
    [
        ("text/html", b"%PDF-1.4", "SOURCE_TYPE_INVALID"),
        ("application/pdf", b"<html>not a pdf</html>", "SOURCE_SIGNATURE_INVALID"),
        ("application/pdf", b"%PDF-" + b"x" * 20_000_000, "SOURCE_DOWNLOAD_LIMIT"),
        ("application/pdf", b"%PDF-1.4", None),
    ],
    ids=["mime", "signature", "size", "valid"],
)
def test_document_transport_enforces_type_signature_and_size(monkeypatch, mime, data, error):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    stream = io.BytesIO(data)
    response = SimpleNamespace(
        status=200,
        getheader=lambda name, default="": mime if name == "Content-Type" else default,
        read1=stream.read1,
    )
    connection = SimpleNamespace(
        request=lambda *a, **kw: None, getresponse=lambda: response, close=lambda: None
    )
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda *a, **kw: connection)
    if error:
        with pytest.raises(ValueError, match=error):
            SourceFetcher().fetch("https://example.com/a.pdf", pdf_only=True)
    else:
        assert SourceFetcher().fetch("https://example.com/a.pdf", pdf_only=True) == (data, mime)
    captured = []
    monkeypatch.setattr(socket, "create_connection", lambda address, *a: captured.append(address))
    connection._create_connection(("different.test", 443), 30)
    assert captured == [("93.184.216.34", 443)]


@pytest.mark.parametrize("elapsed", [60, 91])
def test_pdf_download_accepts_slow_response_but_keeps_time_limit(monkeypatch, elapsed):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    ticks = iter([0, elapsed, elapsed])
    monkeypatch.setattr(time, "monotonic", lambda: next(ticks))
    stream = io.BytesIO(b"%PDF-1.4")
    response = SimpleNamespace(
        status=200,
        getheader=lambda name, default="": "application/pdf" if name == "Content-Type" else default,
        read1=stream.read1,
    )
    closed, timeouts = [], []
    connection = SimpleNamespace(
        request=lambda *a, **kw: None,
        getresponse=lambda: response,
        close=lambda: closed.append(True),
    )

    def connect(*args, **kwargs):
        timeouts.append(kwargs["timeout"])
        return connection

    monkeypatch.setattr(http.client, "HTTPSConnection", connect)
    if elapsed > 90:
        with pytest.raises(ValueError, match="SOURCE_DOWNLOAD_LIMIT"):
            SourceFetcher().fetch("https://example.com/a.pdf", pdf_only=True)
    else:
        assert SourceFetcher().fetch("https://example.com/a.pdf", pdf_only=True)[0] == b"%PDF-1.4"
    assert timeouts == [90]
    assert closed == [True]


def test_https_uses_certifi_ca_bundle(monkeypatch):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    captured = {}
    context = object()
    monkeypatch.setattr("produccion.integrations.source_fetch.certifi.where", lambda: "/ca.pem")

    def create_context(**kwargs):
        captured["cafile"] = kwargs["cafile"]
        return context

    monkeypatch.setattr(ssl, "create_default_context", create_context)
    response = SimpleNamespace(
        status=200,
        getheader=lambda name, default="": "application/pdf" if name == "Content-Type" else default,
        read1=io.BytesIO(b"%PDF-1.4").read1,
    )
    connection = SimpleNamespace(
        request=lambda *a, **kw: None, getresponse=lambda: response, close=lambda: None
    )
    def connect(*args, **kwargs):
        captured["context"] = kwargs["context"]
        return connection

    monkeypatch.setattr(http.client, "HTTPSConnection", connect)
    SourceFetcher().fetch("https://example.com/a.pdf", pdf_only=True)
    assert captured == {"cafile": "/ca.pem", "context": context}

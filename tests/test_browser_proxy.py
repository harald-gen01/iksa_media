"""El proxy del navegador solo sale a internet público y con límites."""

import socket

import pytest

from produccion.integrations import browser_proxy
from produccion.integrations.browser_proxy import filtered_proxy, public_addresses


@pytest.mark.parametrize(
    "address, public",
    [
        ("93.184.216.34", True),
        ("2606:4700::1111", True),
        ("64:ff9b::5db8:d822", True),  # NAT64 de una dirección pública.
        ("192.168.1.1", False),
        ("224.0.0.1", False),
        ("ff0e::1", False),
        ("64:ff9b::c0a8:101", False),
        ("2002:c0a8:101::1", False),
    ],
)
def test_only_public_destinations_are_allowed(address, public):
    assert bool(public_addresses(address, 443)) == public
    assert public_addresses(address, 80) == []


def test_plain_http_and_extra_connections_are_dropped(monkeypatch):
    monkeypatch.setattr(browser_proxy, "MAX_CONNECTIONS", 1)
    asked = []

    def resolve(host, port):
        asked.append(host)
        return []

    def connect(proxy):
        return socket.create_connection(("127.0.0.1", int(proxy.rsplit(":", 1)[1])), 5)

    with filtered_proxy(resolve) as proxy, connect(proxy) as client:
        client.sendall(b"GET http://a.test/ HTTP/1.1\r\nHost: a.test\r\n\r\n")
        assert client.recv(10) == b"" and asked == []
    # La primera conexión ocupa el único lugar.
    with filtered_proxy(resolve) as proxy, connect(proxy), connect(proxy) as extra:
        assert extra.recv(10) == b""

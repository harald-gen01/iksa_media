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
    assert public_addresses(address, 8080) == []


def test_oversized_requests_and_extra_connections_are_dropped(monkeypatch):
    monkeypatch.setattr(browser_proxy, "MAX_CONNECTIONS", 1)
    asked = []

    def resolve(host, port):
        asked.append(host)
        return []

    def send(proxy, size):
        with socket.create_connection(("127.0.0.1", int(proxy.rsplit(":", 1)[1])), 5) as client:
            head = f"POST http://a.test/ HTTP/1.1\r\nContent-Length: {size}\r\n\r\n"
            client.sendall(head.encode())
            return client.recv(10)

    with filtered_proxy(resolve) as proxy:
        assert send(proxy, 2_000_000) == send(proxy, -1) == b"" and asked == []
    with filtered_proxy(resolve) as proxy:
        port = int(proxy.rsplit(":", 1)[1])
        with socket.create_connection(("127.0.0.1", port), 5):  # Ocupa el único lugar.
            with socket.create_connection(("127.0.0.1", port), 5) as extra:
                assert extra.recv(10) == b""

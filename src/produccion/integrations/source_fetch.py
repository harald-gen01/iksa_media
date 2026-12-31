"""Adquisición acotada desde una URL aprobada, sin redirecciones ni credenciales."""

import http.client
import socket
import ssl
import time
from urllib.parse import urlsplit

import certifi

from produccion.integrations.fetch_identity import user_agent
from produccion.integrations.public_address import is_public

PDF_TIMEOUT_SECONDS = 90


class SourceFetcher:
    def fetch(self, url, *, pdf_only=False, document_only=False):
        documentary = pdf_only or document_only
        parsed = urlsplit(url)
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError("La fuente requiere una URL pública HTTPS sin credenciales.")
        port = parsed.port or 443
        if parsed.scheme != "https" or port != 443:
            raise ValueError("SOURCE_HTTPS_REQUIRED")
        if documentary:
            tunnels = (
                "ngrok.io",
                "ngrok-free.app",
                "trycloudflare.com",
                "localhost.run",
                "loca.lt",
                "pinggy.link",
                "serveo.net",
            )
            host = parsed.hostname.lower().rstrip(".")
            if any(host == domain or host.endswith("." + domain) for domain in tunnels):
                raise ValueError("SOURCE_TUNNEL_BLOCKED")
        addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
        ips = [entry[4][0] for entry in addresses]
        if not ips or any(not is_public(ip) for ip in ips):
            raise ValueError("La fuente no puede dirigirse a una red privada.")
        timeout = PDF_TIMEOUT_SECONDS if documentary else 30
        context = ssl.create_default_context(cafile=certifi.where())
        connection = http.client.HTTPSConnection(
            parsed.hostname, port, timeout=timeout, context=context
        )
        # Fijar la IP validada; se conserva hostname/SNI y validación del certificado.
        connection._create_connection = lambda address, timeout, source_address=None: (
            socket.create_connection((ips[0], port), timeout, source_address)
        )
        try:
            connection.request(
                "GET",
                (parsed.path or "/") + ("?" + parsed.query if parsed.query else ""),
                headers={
                    "User-Agent": user_agent(parsed.hostname),
                    "Accept": "application/pdf,text/html,*/*;q=0.1"
                    if document_only
                    else "image/*,application/pdf",
                    "Accept-Encoding": "identity",
                },
            )
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"SOURCE_HTTP_STATUS_{response.status}")
            mime = response.getheader("Content-Type", "").split(";")[0].strip().lower()
            if pdf_only and mime != "application/pdf":
                raise ValueError("SOURCE_TYPE_INVALID")
            if document_only and mime not in ("application/pdf", "text/html"):
                raise ValueError("SOURCE_TYPE_INVALID")
            if documentary and response.getheader("Content-Encoding", "identity") != "identity":
                raise ValueError("SOURCE_ENCODING_UNSUPPORTED")
            if documentary:
                chunks, size, started = [], 0, time.monotonic()
                while True:
                    chunk = response.read1(min(65_536, 20_000_001 - size))
                    if time.monotonic() - started > timeout:
                        raise ValueError("SOURCE_DOWNLOAD_LIMIT")
                    if not chunk:
                        break
                    chunks.append(chunk)
                    size += len(chunk)
                    if size > 20_000_000:
                        raise ValueError("SOURCE_DOWNLOAD_LIMIT")
                data = b"".join(chunks)
                if mime == "application/pdf" and not data.startswith(b"%PDF-"):
                    raise ValueError("SOURCE_SIGNATURE_INVALID")
            else:
                data = response.read(20_000_001)
            if not data or len(data) > 20_000_000:
                raise ValueError("La fuente excede el tamaño admitido o está vacía.")
            return data, mime
        except ssl.SSLCertVerificationError:
            raise ValueError("SOURCE_TLS_INVALID") from None
        except (TimeoutError, socket.timeout):
            raise ValueError("SOURCE_TIMEOUT") from None
        except OSError:
            raise ValueError("SOURCE_CONNECTION_FAILED") from None
        finally:
            connection.close()

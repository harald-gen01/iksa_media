"""Proceso aislado: abre una URL pública en Chromium sin ventana y guarda su DOM final."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from produccion.integrations.browser_proxy import filtered_proxy, public_addresses

DENIED = (401, 403, 407, 429, 451)
LOGIN_PATH = re.compile(r"(login|signin|sign-in|sso|auth)", re.IGNORECASE)
CHALLENGE = "iframe[src*='recaptcha'], iframe[src*='hcaptcha'], iframe[src*='turnstile']"
STRIP = "document.querySelectorAll('script,style,noscript,link,template').forEach(e=>e.remove())"


# El navegador no resuelve nombres ni abre UDP: todo pasa por el proxy filtrado.
ARGS = ["--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", "--disable-quic"]
NO_WEBRTC = "delete window.RTCPeerConnection; delete window.webkitRTCPeerConnection;"
SKIPPED = ("image", "media", "font")


def _guard(route):
    web = urlsplit(route.request.url).scheme in ("http", "https")
    return route.continue_() if web and route.request.resource_type not in SKIPPED else (
        route.abort()
    )


def render(url, *, resolve=public_addresses, timeout=30_000):
    """Devuelve el HTML renderizado; nunca resuelve desafíos ni completa formularios."""
    from playwright.sync_api import Error, sync_playwright
    from playwright.sync_api import TimeoutError as BrowserTimeout

    try:
        with filtered_proxy(resolve) as proxy, sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True,
                chromium_sandbox=True,
                args=ARGS,
                proxy={"server": proxy, "bypass": "<-loopback>"},
            )
            try:
                context = browser.new_context(accept_downloads=False, service_workers="block")
                context.add_init_script(NO_WEBRTC)
                context.route("**/*", _guard)
                page = context.new_page()
                try:
                    response = page.goto(url, wait_until="networkidle", timeout=timeout)
                except BrowserTimeout:
                    response = None
                    page.wait_for_load_state("domcontentloaded", timeout=5_000)
                if response is not None and response.status in DENIED:
                    raise ValueError("SOURCE_ACCESS_CONTROL")
                if response is not None and response.status != 200:
                    raise ValueError(f"SOURCE_HTTP_STATUS_{response.status}")
                password = page.locator("input[type=password]:visible").count()
                moved = LOGIN_PATH.search(urlsplit(page.url).path) and page.url != url
                # Un widget de verificación en un formulario secundario no es un muro; sí lo es
                # cuando ocupa el lugar del contenido. En ningún caso se interactúa con él.
                walled = page.locator(CHALLENGE).count() and len(page.inner_text("body")) < 600
                if walled or (password and moved):
                    raise ValueError("SOURCE_ACCESS_CONTROL")
                page.evaluate(STRIP)
                return page.content().encode(), page.url
            finally:
                browser.close()
    except BrowserTimeout:
        raise ValueError("SOURCE_BROWSER_TIMEOUT") from None
    except Error as error:
        missing = "Executable doesn't exist" in str(error)
        raise ValueError(
            "SOURCE_BROWSER_UNAVAILABLE" if missing else "SOURCE_BROWSER_FAILED"
        ) from None


def main():
    output = Path(sys.argv[2])
    try:
        html, final_url = render(sys.argv[1])
        (output / "rendered.html").write_bytes(html)
        (output / "meta.json").write_text(json.dumps({"final_url": final_url}))
    except ValueError as error:
        (output / "error.json").write_text(json.dumps({"code": str(error)}))
        sys.exit(2)
    except Exception:
        sys.exit(2)


if __name__ == "__main__":
    main()

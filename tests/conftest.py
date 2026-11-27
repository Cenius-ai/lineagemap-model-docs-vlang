"""Test bootstrap: a throwaway SQLite file, a real Uvicorn server, a stdlib client.

No third-party HTTP client is involved: `Client` speaks HTTP to the Uvicorn
server started in a background thread using `urllib` plus a cookie jar, so the
suite exercises exactly the ASGI app the running product serves.
"""

import http.cookiejar
import json
import os
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

_TMP_DIR = Path(tempfile.mkdtemp(prefix="lineagemap-tests-"))
os.environ["LINEAGEMAP_DB"] = str(_TMP_DIR / "test.db")
os.environ["SESSION_SECRET"] = "test-only-session-secret"

import uvicorn  # noqa: E402  (imported after the environment is prepared)
from app.main import app as asgi_app  # noqa: E402

REDIRECT_STATUSES = (301, 302, 303, 307, 308)


class Response:
    """The slice of an HTTP response the tests need."""

    def __init__(self, status_code: int, headers: dict[str, str], body: bytes):
        self.status_code = status_code
        self.headers = headers
        self.content = body

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.text)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep redirects visible: the client follows them itself, on request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    """Minimal HTTP client: urllib, a cookie jar, explicit redirect control."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar), _NoRedirect()
        )

    def get(self, path: str, params=None, follow_redirects: bool = True) -> Response:
        return self.request("GET", path, params=params, follow_redirects=follow_redirects)

    def post(self, path: str, data=None, follow_redirects: bool = True) -> Response:
        return self.request("POST", path, data=data, follow_redirects=follow_redirects)

    def request(self, method, path, data=None, params=None, follow_redirects=True):
        url = self.base_url + path
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)

        body = None
        headers = {}
        if data is not None:
            body = urllib.parse.urlencode(data, doseq=True).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"

        response = Response(0, {}, b"")
        for _ in range(6):
            request = urllib.request.Request(url, data=body, method=method, headers=headers)
            try:
                with self.opener.open(request, timeout=15) as raw:
                    response = Response(
                        raw.status,
                        {key.lower(): value for key, value in raw.headers.items()},
                        raw.read(),
                    )
            except urllib.error.HTTPError as error:
                response = Response(
                    error.code,
                    {key.lower(): value for key, value in error.headers.items()},
                    error.read(),
                )
            location = response.headers.get("location")
            if (
                not follow_redirects
                or response.status_code not in REDIRECT_STATUSES
                or not location
            ):
                return response
            url = urllib.parse.urljoin(url, location)
            if response.status_code in (301, 302, 303):
                method, body, headers = "GET", None, {}
        return response


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def base_url():
    port = _free_port()
    config = uvicorn.Config(
        asgi_app, host="127.0.0.1", port=port, log_level="warning", lifespan="on"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 20
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    if not server.started:
        raise RuntimeError("uvicorn did not start for the test session")

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture()
def client(base_url):
    """A fresh browser: new cookie jar per test."""
    return Client(base_url)

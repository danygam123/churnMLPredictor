from __future__ import annotations

from io import BytesIO
from pathlib import Path
import sys

APP_DIR = Path(__file__).resolve().parents[2]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import _fastapi_proxy as proxy


class Headers(dict):
    def get(self, key, default=None):
        return super().get(key, default)


class FakeHandler:
    def __init__(self, *, path="/api/score?view=stats", method="GET", body=b""):
        self.path = path
        self.command = method
        self.headers = Headers({"Content-Length": str(len(body)), "Content-Type": "application/json"})
        self.rfile = BytesIO(body)
        self.wfile = BytesIO()
        self.status = None
        self.response_headers = {}

    def send_response(self, status):
        self.status = status

    def send_header(self, key, value):
        self.response_headers[key] = value

    def end_headers(self):
        pass


class FakeResponse:
    status = 200

    def read(self, limit):
        return b'{"status":"ready"}'

    def getheader(self, name, default=None):
        return "application/json" if name == "Content-Type" else default


def test_proxy_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CRAM_FASTAPI_UPSTREAM_URL", raising=False)
    handler = FakeHandler()
    assert proxy.proxy_if_configured(handler) is False
    assert handler.status is None


def test_incomplete_proxy_configuration_fails_closed(monkeypatch):
    monkeypatch.setenv("CRAM_FASTAPI_UPSTREAM_URL", "https://api.example.test")
    monkeypatch.delenv("CRAM_FASTAPI_TOKEN", raising=False)
    handler = FakeHandler()
    assert proxy.proxy_if_configured(handler) is True
    assert handler.status == 503
    assert b"token" not in handler.wfile.getvalue().lower()


def test_proxy_forwards_only_server_credential_and_relays_response(monkeypatch):
    monkeypatch.setenv("CRAM_FASTAPI_UPSTREAM_URL", "https://api.example.test")
    monkeypatch.setenv("CRAM_FASTAPI_TOKEN", "server-only-token")
    captured = {}

    class FakeConnection:
        def __init__(self, host, port, timeout):
            captured.update(host=host, port=port, timeout=timeout)

        def request(self, method, target, body=None, headers=None):
            captured.update(method=method, target=target, body=body, headers=headers)

        def getresponse(self):
            return FakeResponse()

        def close(self):
            pass

    monkeypatch.setattr(proxy, "HTTPSConnection", FakeConnection)
    body = b'{"profile":{"Account length":128}}'
    handler = FakeHandler(path="/api/score?mode=single", method="POST", body=body)
    handler.headers["Authorization"] = "Bearer caller-value"

    assert proxy.proxy_if_configured(handler) is True
    assert captured["host"] == "api.example.test"
    assert captured["target"] == "/api/score?mode=single"
    assert captured["body"] == body
    assert captured["headers"]["Authorization"] == "Bearer server-only-token"
    assert "caller-value" not in captured["headers"].values()
    assert handler.status == 200
    assert handler.wfile.getvalue() == b'{"status":"ready"}'
    assert handler.response_headers["Cache-Control"] == "no-store"


def test_proxy_rejects_unsafe_upstream_and_oversized_body(monkeypatch):
    monkeypatch.setenv("CRAM_FASTAPI_UPSTREAM_URL", "http://public.example.test")
    monkeypatch.setenv("CRAM_FASTAPI_TOKEN", "server-only-token")
    handler = FakeHandler()
    assert proxy.proxy_if_configured(handler) is True
    assert handler.status == 502
    assert b"public.example.test" not in handler.wfile.getvalue()

    monkeypatch.setenv("CRAM_FASTAPI_UPSTREAM_URL", "https://api.example.test")
    oversized = FakeHandler(method="POST")
    oversized.headers["Content-Length"] = str(proxy.MAX_REQUEST_BYTES + 1)
    assert proxy.proxy_if_configured(oversized) is True
    assert oversized.status == 413


def test_proxy_timeout_and_unavailable_upstream_are_sanitized(monkeypatch):
    monkeypatch.setenv("CRAM_FASTAPI_UPSTREAM_URL", "http://127.0.0.1:8000")
    monkeypatch.setenv("CRAM_FASTAPI_TOKEN", "server-only-token")

    class BrokenConnection:
        def __init__(self, *_args, **_kwargs):
            pass

        def request(self, *_args, **_kwargs):
            raise TimeoutError("private upstream and credential details")

        def close(self):
            pass

    monkeypatch.setattr(proxy, "HTTPConnection", BrokenConnection)
    timed_out = FakeHandler()
    assert proxy.proxy_if_configured(timed_out) is True
    assert timed_out.status == 502
    assert b"private upstream" not in timed_out.wfile.getvalue()
    assert b"server-only-token" not in timed_out.wfile.getvalue()

    class UnavailableConnection(BrokenConnection):
        def request(self, *_args, **_kwargs):
            raise ConnectionError("private host detail")

    monkeypatch.setattr(proxy, "HTTPConnection", UnavailableConnection)
    unavailable = FakeHandler()
    assert proxy.proxy_if_configured(unavailable) is True
    assert unavailable.status == 502
    assert b"private host detail" not in unavailable.wfile.getvalue()

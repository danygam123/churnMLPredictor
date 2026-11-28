"""Optional server-side proxy from Vercel handlers to the FastAPI service.

The proxy is disabled unless CRAM_FASTAPI_UPSTREAM_URL is configured. Its
credential is read only in the Vercel Python runtime and is never forwarded
from, or exposed to, browser code.
"""

from __future__ import annotations

import json
import os
from http.client import HTTPException as HTTPClientException, HTTPConnection, HTTPSConnection
from typing import Any
from urllib.parse import urlsplit

MAX_REQUEST_BYTES = 4_500_000
MAX_RESPONSE_BYTES = 5_000_000


def _write_json(handler: Any, status: int, payload: dict[str, str]) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _upstream_origin(value: str):
    parsed = urlsplit(value)
    local_http = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"}
    if (
        parsed.scheme != "https" and not local_http
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("FastAPI upstream must be an HTTPS origin (HTTP is allowed only for localhost).")
    return parsed


def proxy_if_configured(handler: Any) -> bool:
    """Forward this Vercel request when staging upstream settings are present.

    Returns False only when the upstream variable is absent, allowing the
    existing Vercel handler to remain the default production implementation.
    An incomplete or unsafe proxy configuration fails closed with 503.
    """
    upstream = os.environ.get("CRAM_FASTAPI_UPSTREAM_URL", "").strip()
    if not upstream:
        return False

    token = os.environ.get("CRAM_FASTAPI_TOKEN", "")
    if not token:
        _write_json(handler, 503, {"error": "The configured analysis service is unavailable."})
        return True

    try:
        base = _upstream_origin(upstream)
        request_target = urlsplit(handler.path)
        if request_target.scheme or request_target.netloc or not request_target.path.startswith("/api/"):
            raise ValueError("Only same-origin API paths may be proxied.")

        raw_length = handler.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            _write_json(handler, 400, {"error": "Invalid request length."})
            return True
        if length < 0 or length > MAX_REQUEST_BYTES:
            _write_json(handler, 413, {"error": "Request body exceeds the 4.5 MB limit."})
            return True
        body = handler.rfile.read(length) if length else None

        connection_type = HTTPSConnection if base.scheme == "https" else HTTPConnection
        connection = connection_type(base.hostname, base.port, timeout=float(os.environ.get("CRAM_FASTAPI_TIMEOUT_SECONDS", "20")))
        target = request_target.path + (f"?{request_target.query}" if request_target.query else "")
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Connection": "close",
        }
        if body is not None:
            headers["Content-Type"] = handler.headers.get("Content-Type", "application/json")
        try:
            connection.request(handler.command, target, body=body, headers=headers)
            response = connection.getresponse()
            response_body = response.read(MAX_RESPONSE_BYTES + 1)
        finally:
            connection.close()
        if len(response_body) > MAX_RESPONSE_BYTES:
            _write_json(handler, 502, {"error": "The analysis service returned an oversized response."})
            return True

        handler.send_response(response.status)
        handler.send_header("Content-Type", response.getheader("Content-Type", "application/json; charset=utf-8"))
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Content-Length", str(len(response_body)))
        handler.end_headers()
        handler.wfile.write(response_body)
        return True
    except (HTTPClientException, OSError, TimeoutError, ValueError):
        # Never include the upstream URL, credential, request body, or exception
        # details in the user-visible response.
        _write_json(handler, 502, {"error": "The analysis service could not complete this request."})
        return True

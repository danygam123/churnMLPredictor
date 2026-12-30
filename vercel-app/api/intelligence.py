"""V4 registry, customer-profile, and bounded dataset-analysis endpoint."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from typing import Any

from ml.industry_intelligence import handle_intelligence

MAX_REQUEST_BYTES = 4_500_000


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (float,)):
        if value != value or value in (float("inf"), float("-inf")):
            return None
    if hasattr(value, "item"):
        try:
            return _json_safe(value.item())
        except (ValueError, TypeError):
            pass
    return value


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return handle_intelligence(payload)


class handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(_json_safe(payload), ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._send(200, handle({"action": "registry"}))

    def do_POST(self) -> None:
        try:
            raw_length = self.headers.get("Content-Length", "0")
            length = int(raw_length)
        except (TypeError, ValueError):
            self._send(400, {"error": "Invalid request length."})
            return
        if length <= 0:
            self._send(400, {"error": "A request body is required."})
            return
        if length > MAX_REQUEST_BYTES:
            self._send(413, {"error": "Request body exceeds the 4.5 MB limit."})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Request body must be an object.")
            self._send(200, handle(payload))
        except (json.JSONDecodeError, ValueError, TypeError) as error:
            self._send(400, {"error": str(error)[:400]})
        except RuntimeError:
            self._send(503, {"error": "The registered analysis model is unavailable."})
        except Exception:
            self._send(500, {"error": "The analysis request could not be completed."})

"""Vercel health endpoint for the deployed model service."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler

from _engine import EngineError, get_predictor, json_safe


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        try:
            predictor = get_predictor()
            status, payload = 200, {
                "status": "ready",
                "model_loaded": True,
                "model": predictor.metadata.get("champion_model_name"),
            }
        except EngineError as error:
            status, payload = 503, {"status": "unavailable", "model_loaded": False, "error": error.message}
        body = json.dumps(json_safe(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

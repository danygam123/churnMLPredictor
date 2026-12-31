"""Vercel health endpoint for the deployed model service."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler

from _engine import EngineError, json_safe
from ml.industry_intelligence import _load_model_bundle
from _fastapi_proxy import proxy_if_configured


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if proxy_if_configured(self):
            return
        try:
            if os.environ.get("CRAM_REQUIRE_AUTH", "false").strip().lower() in {"1", "true", "yes"} and not os.environ.get("CRAM_API_TOKEN"):
                raise EngineError("The analysis service is not configured.")
            _, metadata = _load_model_bundle("telecommunications_iranian_churn")
            status, payload = 200, {
                "status": "ready",
                "model_loaded": True,
                "model": metadata.get("model_id"),
            }
        except EngineError as error:
            status, payload = 503, {"status": "unavailable", "model_loaded": False, "error": error.message}
        except (RuntimeError, OSError):
            status, payload = 503, {"status": "unavailable", "model_loaded": False, "error": "The research model is unavailable."}
        body = json.dumps(json_safe(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

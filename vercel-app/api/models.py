"""Content-addressed metadata for the model currently packaged on Vercel."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from _engine import EngineError, get_predictor, json_safe
from api.score import model_identity
from _fastapi_proxy import proxy_if_configured


def models_payload(model_id: str | None = None) -> tuple[int, dict]:
    predictor = get_predictor()
    identity = model_identity(predictor.model_path, predictor.metadata)
    if model_id and model_id != identity["id"]:
        return 404, {"error": "That model version is not packaged in this deployment."}
    if model_id:
        return 200, {
            **identity,
            "status": "served",
            "metadata": predictor.metadata,
        }
    return 200, {
        "models": [{
            **identity,
            "status": "served",
            "created_at_utc": predictor.metadata.get("created_at_utc"),
        }],
        "active_model_id": identity["id"],
        "registry": "content-addressed deployment artifact; historical MLflow runs are local unless a tracking URI is configured",
    }


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if proxy_if_configured(self):
            return
        query = parse_qs(urlparse(self.path).query)
        model_id = query.get("id", [None])[0]
        try:
            status, payload = models_payload(model_id)
        except EngineError as error:
            status, payload = 503, {"error": error.message}
        body = json.dumps(json_safe(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

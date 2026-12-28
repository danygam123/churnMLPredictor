"""Single-customer V2 scoring endpoint.

Contract: POST {"profile": {13 model inputs}, "thresholds": {optional session
risk bands}} → score, binary label at the production 0.5 cutoff, V2 risk band,
estimated fields, and one-at-a-time sensitivity signals against typical values.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict

import pandas as pd

from _engine import (
    BINARY_DECISION_THRESHOLD,
    EngineError,
    get_predictor,
    json_safe,
    thresholds_from_payload,
)
from ml.risk_intelligence import classify_risk
from ml.preprocessing import INPUT_FEATURES
from _fastapi_proxy import proxy_if_configured


def score_customer(payload: Dict[str, Any]) -> Dict[str, Any]:
    profile = payload.get("profile")
    if not isinstance(profile, dict):
        raise EngineError("A customer profile is required.")
    predictor = get_predictor()
    thresholds = thresholds_from_payload(payload, predictor)
    result = predictor.predict_single(profile, threshold=BINARY_DECISION_THRESHOLD)
    probability = float(result["churn_probability"])
    return {
        "score": probability,
        "label": result["prediction"],
        "estimatedFields": result["estimated_fields"],
        "riskBand": classify_risk([probability], thresholds)[0],
        "riskThresholds": {
            "medium_threshold": thresholds.medium_threshold,
            "high_threshold": thresholds.high_threshold,
        },
        "decisionThreshold": BINARY_DECISION_THRESHOLD,
        "modelVersion": model_identity(predictor.model_path, predictor.metadata)["id"],
        "signals": [
            {"name": signal["feature"], "change": signal["score_delta_vs_typical"]}
            for signal in result.get("top_sensitivity_signals", [])
        ],
    }


def score_profiles(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Score a bounded list of profiles in one vectorized model call."""
    profiles = payload.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise EngineError("Provide at least one customer profile.")
    if len(profiles) > 1000:
        raise EngineError("Batch scoring accepts at most 1,000 customer profiles.")
    if not all(isinstance(profile, dict) for profile in profiles):
        raise EngineError("Every customer profile must be an object.")
    predictor = get_predictor()
    thresholds = thresholds_from_payload(payload, predictor)
    frame = pd.DataFrame(profiles).reindex(columns=INPUT_FEATURES)
    missing_by_row = [
        [feature for feature in INPUT_FEATURES if feature not in profile or profile[feature] is None or (isinstance(profile[feature], str) and not profile[feature].strip())]
        for profile in profiles
    ]
    validation = predictor.validator.validate(frame, remove_duplicates=False)
    probabilities = predictor.model.predict_proba(validation.cleaned_df[INPUT_FEATURES])[:, 1]
    return {
        "predictions": [
            {
                "score": float(probability),
                "label": "Likely to churn" if probability >= BINARY_DECISION_THRESHOLD else "Less likely to churn",
                "estimatedFields": missing_by_row[index],
                "riskBand": classify_risk([float(probability)], thresholds)[0],
            }
            for index, probability in enumerate(probabilities)
        ],
        "model_version": model_identity(predictor.model_path, predictor.metadata)["id"],
        "decision_threshold": BINARY_DECISION_THRESHOLD,
    }


def model_identity(model_path, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Return a content-addressed identifier for the served model artifact."""
    import hashlib
    from pathlib import Path

    path = Path(model_path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    name = str(metadata.get("champion_model_name", "C.R.A.M. model"))
    return {
        "id": f"cram-{digest[:16]}",
        "name": name,
        "artifact_sha256": digest,
        "path": path.name,
    }


class handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(json_safe(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if proxy_if_configured(self):
            return
        self._send(200, {"status": "ready", "engine": "C.R.A.M. V2"})

    def do_POST(self) -> None:
        if proxy_if_configured(self):
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4_500_000:
                self._send(413, {"error": "Request must contain customer data and stay under 4.5 MB."})
                return
            payload = json.loads(self.rfile.read(length))
            self._send(200, score_customer(payload))
        except EngineError as error:
            self._send(400, {"error": error.message})
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            self._send(400, {"error": f"Could not score this request: {error}"})

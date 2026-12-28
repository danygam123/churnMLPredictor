"""Portfolio monitoring endpoint for data quality and distribution changes."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from _engine import EngineError, get_predictor, json_safe
from _fastapi_proxy import proxy_if_configured
from ml.monitoring import build_monitoring_report
from ml.preprocessing import INPUT_FEATURES, CustomerDataValidator
from ml.risk_intelligence import RiskThresholds, classify_risk

REFERENCE_PATH = Path(__file__).resolve().parents[1] / "public" / "sample_customers.csv"


def monitor_rows(payload: Dict[str, Any]) -> Dict[str, Any]:
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise EngineError("A scored customer portfolio is required.")
    try:
        reference = pd.read_csv(REFERENCE_PATH)
        predictor = get_predictor()
        cleaned_reference = CustomerDataValidator().validate(
            reference[INPUT_FEATURES], remove_duplicates=False
        ).cleaned_df
        reference["Churn_Probability"] = predictor.model.predict_proba(cleaned_reference)[:, 1]
        thresholds = payload.get("thresholds") or {
            "medium_threshold": predictor.optimal_threshold,
            "high_threshold": predictor.default_threshold,
        }
        reference["Risk_Category"] = classify_risk(
            reference["Churn_Probability"].tolist(),
            RiskThresholds(float(thresholds["medium_threshold"]), float(thresholds["high_threshold"])),
        )
        report = build_monitoring_report(rows, reference, payload.get("thresholds") or {})
    except (OSError, ValueError, TypeError) as error:
        raise EngineError(str(error)) from error
    return json_safe(report)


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
        self._send(200, {"status": "ready", "reference_rows": 80, "retains_uploaded_data": False})

    def do_POST(self) -> None:
        if proxy_if_configured(self):
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4_500_000:
                self._send(413, {"error": "The monitoring request must contain data and stay under 4.5 MB."})
                return
            payload = json.loads(self.rfile.read(length))
            self._send(200, monitor_rows(payload))
        except EngineError as error:
            self._send(400, {"error": error.message})
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            self._send(400, {"error": f"Could not monitor this portfolio: {error}"})

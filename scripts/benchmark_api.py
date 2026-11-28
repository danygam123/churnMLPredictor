"""Reproducible in-process latency and memory benchmark for the local API."""

from __future__ import annotations

import argparse
import asyncio
import importlib.metadata
import json
import math
import platform
import statistics
import sys
import time
import tracemalloc
from types import MethodType
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
from fastapi.testclient import TestClient

APP_DIR = Path(__file__).resolve().parents[1] / "vercel-app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.main import app
from api.score import model_identity
from _engine import get_predictor
from ml.predict import ChurnPredictor

PROFILE = {
    "Account length": 128, "International plan": "No", "Voice mail plan": "Yes",
    "Number vmail messages": 25, "Total day minutes": 265.1, "Total day calls": 110,
    "Total eve minutes": 197.4, "Total eve calls": 99, "Total night minutes": 244.7,
    "Total night calls": 91, "Total intl minutes": 10.0, "Total intl calls": 3,
    "Customer service calls": 1,
}


def legacy_predict_single(self, customer_profile, threshold=None, explain_sensitivities=True):
    """Reproduce the pre-audit per-feature sensitivity loop for comparison."""
    thresh = threshold if threshold is not None else self.optimal_threshold
    raw = pd.DataFrame([customer_profile])
    missing = [
        feature for feature in self.input_features
        if feature not in customer_profile or pd.isna(customer_profile[feature])
        or customer_profile[feature] is None
    ]
    cleaned = self.validator.validate(raw, remove_duplicates=False).cleaned_df
    probability = float(self.model.predict_proba(cleaned)[0, 1])
    result = {
        "churn_probability": probability,
        "prediction": "Likely to churn" if probability >= thresh else "Less likely to churn",
        "risk_category": self.categorize_risk(probability),
        "decision_threshold_used": thresh,
        "estimated_fields": missing,
        "estimated_fields_count": len(missing),
    }
    if explain_sensitivities and self.medians:
        signals = []
        for feature in self.input_features:
            if feature in missing:
                continue
            value = customer_profile.get(feature)
            if value is None or pd.isna(value):
                continue
            perturbed = dict(customer_profile)
            perturbed[feature] = self.medians.get(feature, 0.0)
            p_df = self.validator.validate(
                pd.DataFrame([perturbed]), remove_duplicates=False
            ).cleaned_df
            changed = float(self.model.predict_proba(p_df)[0, 1])
            signals.append({
                "feature": feature,
                "value": value,
                "score_delta_vs_typical": probability - changed,
            })
        signals.sort(key=lambda item: abs(item["score_delta_vs_typical"]), reverse=True)
        result["top_sensitivity_signals"] = signals[:5]
    return result


def summarize(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
    return {
        "samples": len(samples),
        "mean_ms": round(statistics.mean(samples) * 1000, 3),
        "p50_ms": round(statistics.median(samples) * 1000, 3),
        "p95_ms": round(p95 * 1000, 3),
    }


def time_path(callback, iterations: int) -> dict[str, float]:
    callback()
    samples = []
    for _ in range(iterations):
        started = time.perf_counter()
        callback()
        samples.append(time.perf_counter() - started)
    return summarize(samples)


def profile_prediction_stages(predictor: ChurnPredictor, iterations: int) -> dict[str, Any]:
    """Measure warm single-customer stages without tracemalloc overhead."""
    raw = pd.DataFrame([PROFILE])
    prepared = predictor.validator.validate(raw, remove_duplicates=False).cleaned_df

    return {
        "fresh_predictor_initialization": time_path(ChurnPredictor, max(3, iterations // 4)),
        "input_validation_only": time_path(
            lambda: predictor.validator.validate(raw, remove_duplicates=False), iterations,
        ),
        "single_model_predict_proba_only": time_path(
            lambda: predictor.model.predict_proba(prepared), iterations,
        ),
        "predict_single_without_sensitivities": time_path(
            lambda: predictor.predict_single(PROFILE, threshold=0.5, explain_sensitivities=False),
            iterations,
        ),
        "predict_single_with_sensitivities": time_path(
            lambda: predictor.predict_single(PROFILE, threshold=0.5, explain_sensitivities=True),
            iterations,
        ),
        "model_fingerprint_only": time_path(
            lambda: model_identity(predictor.model_path, predictor.metadata), iterations,
        ),
    }


def measure(client: TestClient, path: str, body: dict[str, Any], iterations: int) -> dict[str, Any]:
    client.post(path, json=body)  # warm model and route
    samples = []
    errors = 0
    for _ in range(iterations):
        started = time.perf_counter()
        response = client.post(path, json=body)
        samples.append(time.perf_counter() - started)
        errors += response.status_code >= 400
    # Keep allocation tracing out of the latency samples: tracemalloc adds
    # substantial Python overhead to this validation and serialization path.
    tracemalloc.start()
    memory_response = client.post(path, json=body)
    memory_errors = memory_response.status_code >= 400
    _current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        **summarize(samples),
        "errors": errors,
        "memory_probe_errors": int(memory_errors),
        "python_tracemalloc_peak_mib": round(peak / 1024**2, 3),
    }


async def concurrency(iterations: int) -> dict[str, Any]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://benchmark.local") as client:
        async def one_request() -> tuple[float, int]:
            started = time.perf_counter()
            response = await client.post("/predict", json={"profile": PROFILE})
            return time.perf_counter() - started, response.status_code

        started = time.perf_counter()
        results = await asyncio.gather(*(one_request() for _ in range(iterations)))
        elapsed = time.perf_counter() - started
    latencies = [item[0] for item in results]
    errors = sum(status >= 400 for _, status in results)
    return {
        **summarize(latencies),
        "requests": iterations,
        "error_rate": errors / iterations,
        "throughput_requests_per_second": round(iterations / elapsed, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.iterations < 2:
        parser.error("Use at least two iterations.")

    predictor = get_predictor()
    try:
        import fastapi
        fastapi_version = fastapi.__version__
    except Exception:
        fastapi_version = "unknown"
    with TestClient(app) as client:
        optimized_predict_single = predictor.predict_single
        predictor.predict_single = MethodType(legacy_predict_single, predictor)
        before_optimization = measure(
            client, "/predict", {"profile": PROFILE}, args.iterations,
        )
        concurrent_before = asyncio.run(concurrency(8))
        predictor.predict_single = optimized_predict_single
        after_optimization = measure(
            client, "/predict", {"profile": PROFILE}, args.iterations,
        )
        concurrent_after = asyncio.run(concurrency(8))
        report = {
            "environment": {
                "platform": platform.platform(),
                "python": platform.python_version(),
                "fastapi": fastapi_version,
                "numpy": importlib.metadata.version("numpy"),
                "pandas": importlib.metadata.version("pandas"),
                "scikit_learn": importlib.metadata.version("scikit-learn"),
                "model_id": model_identity(predictor.model_path, predictor.metadata)["id"],
            "measurement": "in-process ASGI calls without tracing for latency; a separate request is traced for memory; excludes network, container startup, and Vercel cold starts",
            },
            "individual_prediction_before_optimization": before_optimization,
            "individual_prediction_after_optimization": after_optimization,
            "individual_prediction": after_optimization,
            "individual_prediction_stage_breakdown": profile_prediction_stages(predictor, args.iterations),
            "batch_prediction_80": measure(client, "/predict/batch", {"profiles": [PROFILE] * 80}, args.iterations),
            "batch_prediction_1000": measure(client, "/predict/batch", {"profiles": [PROFILE] * 1000}, max(2, args.iterations // 4)),
            "concurrent_predictions_8_before_optimization": concurrent_before,
            "concurrent_predictions_8_after_optimization": concurrent_after,
            "concurrent_predictions_8": concurrent_after,
            "memory_note": "tracemalloc runs separately from latency samples, records Python-managed allocations, and does not include all NumPy/native model memory.",
        }
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()

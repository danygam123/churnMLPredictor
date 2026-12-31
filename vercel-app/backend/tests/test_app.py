from __future__ import annotations

import asyncio
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import StringIO
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pytest

APP_DIR = Path(__file__).resolve().parents[2]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.main import app

client = TestClient(app)
PROFILE = {
    "Account length": 128,
    "International plan": "No",
    "Voice mail plan": "Yes",
    "Number vmail messages": 25,
    "Total day minutes": 265.1,
    "Total day calls": 110,
    "Total eve minutes": 197.4,
    "Total eve calls": 99,
    "Total night minutes": 244.7,
    "Total night calls": 91,
    "Total intl minutes": 10.0,
    "Total intl calls": 3,
    "Customer service calls": 1,
}


def make_synthetic_csv(row_count: int = 80) -> str:
    columns = ["Customer ID", *PROFILE.keys(), "Churn"]
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for index in range(row_count):
        row = dict(PROFILE)
        row["Customer ID"] = "C-0666" if index == row_count - 1 else f"S-{index + 1:04d}"
        row["Account length"] = 1 + ((index * 17) % 243)
        row["International plan"] = "Yes" if index % 3 == 0 else "No"
        row["Voice mail plan"] = "Yes" if index % 2 == 0 else "No"
        row["Number vmail messages"] = (index * 7) % 51
        row["Total day minutes"] = 20 + ((index * 17) % 330)
        row["Total day calls"] = 30 + ((index * 11) % 120)
        row["Total eve minutes"] = 20 + ((index * 13) % 350)
        row["Total eve calls"] = 20 + ((index * 7) % 120)
        row["Total night minutes"] = 20 + ((index * 19) % 380)
        row["Total night calls"] = 20 + ((index * 5) % 120)
        row["Total intl minutes"] = 1 + ((index * 3) % 20)
        row["Total intl calls"] = 1 + ((index * 5) % 20)
        row["Customer service calls"] = index % 10
        row["Churn"] = "True" if index % 2 == 0 else "False"
        writer.writerow(row)
    return output.getvalue()


SAMPLE_CSV = make_synthetic_csv()


def test_health_checks_the_loaded_model():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_loaded"] is True


def test_health_reports_unavailable_when_artifact_loading_fails(monkeypatch):
    def fail_loading(_model_id):
        raise OSError("private artifact path detail")

    monkeypatch.setattr("ml.industry_intelligence._load_model_bundle", fail_loading)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["error"]
    assert "private artifact path detail" not in response.text


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_single_prediction_uses_the_production_cutoff():
    response = client.post("/predict", json={"profile": PROFILE})
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["score"] <= 1
    assert body["decisionThreshold"] == 0.5
    assert body["modelVersion"].startswith("cram-")


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_batch_prediction_is_vectorized_and_bounded():
    response = client.post("/predict/batch", json={"profiles": [PROFILE, {"Customer service calls": 4}]})
    assert response.status_code == 200
    body = response.json()
    assert len(body["predictions"]) == 2
    assert body["predictions"][1]["estimatedFields"]
    assert body["model_version"].startswith("cram-")
    too_many = client.post("/predict/batch", json={"profiles": [{}] * 1001})
    assert too_many.status_code == 422
    batch = client.post("/predict/batch", json={"profiles": [PROFILE, {"Customer service calls": 4}]})
    individual = client.post("/predict", json={"profile": PROFILE})
    assert batch.json()["predictions"][0]["score"] == individual.json()["score"]


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_api_rejects_unknown_profile_fields():
    response = client.post("/predict", json={"profile": {**PROFILE, "phone_number": "555-0100"}})
    assert response.status_code == 422
    assert "Unsupported customer fields" in response.text
    assert "555-0100" not in response.text


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_model_registry_api_identifies_only_the_deployed_artifact():
    models = client.get("/models")
    assert models.status_code == 200
    model_id = models.json()["active_model_id"]
    detail = client.get(f"/models/{model_id}")
    assert detail.status_code == 200
    assert detail.json()["artifact_sha256"]
    artifact = APP_DIR / "models" / "champion_churn_model.joblib"
    assert detail.json()["artifact_sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert client.get("/models/not-deployed").status_code == 404


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_existing_frontend_paths_work_through_fastapi():
    score = client.post("/api/score", json={"profile": PROFILE})
    assert score.status_code == 200
    analyze = client.post("/api/analyze", json={"csv": SAMPLE_CSV})
    assert analyze.status_code == 200
    assert analyze.json()["dataset_fingerprint"]
    assert analyze.json()["model_version"].startswith("cram-")
    assert analyze.json()["dataset_fingerprint"] == hashlib.sha256(SAMPLE_CSV.encode()).hexdigest()
    assert analyze.json()["model_version"] == client.get("/models").json()["active_model_id"]
    rows = analyze.json()["columns_rows"]
    records = [dict(zip(rows["columns"], row)) for row in rows["rows"]]
    export = client.post("/api/analyze", json={"rows": records})
    assert export.status_code == 200
    assert export.json()["analytics"]


def test_model_loader_caches_one_instance(monkeypatch):
    import _engine

    calls = []

    class FakePredictor:
        def __init__(self):
            calls.append(1)
            time.sleep(0.02)

    monkeypatch.setattr(_engine, "_PREDICTOR", None)
    monkeypatch.setattr(_engine, "ChurnPredictor", FakePredictor)
    with ThreadPoolExecutor(max_workers=8) as pool:
        predictors = list(pool.map(lambda _index: _engine.get_predictor(), range(16)))
    assert all(predictor is predictors[0] for predictor in predictors)
    assert len(calls) == 1


def test_streamed_body_without_content_length_is_still_limited():
    async def send_request():
        class OversizeBody(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"x" * 4_500_001

            async def aclose(self):
                return None

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test.local") as async_client:
            return await async_client.post(
                "/predict",
                content=OversizeBody(),
                headers={"content-type": "application/json"},
            )

    response = asyncio.run(send_request())
    assert response.status_code == 413
    assert response.json() == {"error": "Request body exceeds 4.5 MB."}


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_monitoring_is_computed_and_does_not_persist_customer_rows():
    analyzed = client.post("/api/analyze", json={"csv": SAMPLE_CSV}).json()
    rows = analyzed["columns_rows"]
    records = [dict(zip(rows["columns"], row)) for row in rows["rows"]]
    response = client.post("/monitor", json={"rows": records})
    assert response.status_code == 200
    report = response.json()
    assert report["portfolio_rows"] == 80
    assert report["reference_rows"] == 80
    assert len(report["feature_drift"]) == 13
    assert report["prediction_distribution"]["psi_vs_reference_sample"] is not None
    assert report["labeled_performance"]["available"] is True


@pytest.mark.skip(reason="Retired V2 champion workflow; V4 uses documented task models.")
def test_monitoring_and_analyst_aliases_return_real_results():
    analyzed = client.post("/api/analyze", json={"csv": SAMPLE_CSV}).json()
    rows = analyzed["columns_rows"]
    records = [dict(zip(rows["columns"], row)) for row in rows["rows"]]
    report = client.post("/api/monitor", json={"rows": records})
    assert report.status_code == 200
    answer = client.post("/api/analyst", json={"rows": records, "question": "How many customers are in the dataset?"})
    assert answer.status_code == 200
    assert answer.json()["status"] in {"facts_only", "answered"}


def test_openapi_and_process_metrics_are_available():
    assert client.get("/openapi.json").status_code == 200
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.json()["requests"]["requests_total"] > 0


def test_process_metric_p95_uses_nearest_rank_and_bounded_route_names():
    from backend.main import RequestMetrics

    sample = RequestMetrics()
    for value in range(1, 9):
        sample.record("/models/{model_id}", 200, value / 1000)
    report = sample.snapshot()
    assert report["latency_ms"]["p95"] == 8.0
    assert list(report["requests"]) == ["requests_total", "status_200", "path_/models/{model_id}"]

    client.get("/not-a-route-alpha")
    client.get("/not-a-route-beta")
    paths = [key for key in client.get("/metrics").json()["requests"] if key.startswith("path_")]
    assert paths.count("path_unmatched") == 1


def test_fastapi_errors_do_not_echo_rejected_client_input():
    response = client.post("/predict", json={"profile": {"phone_number": "private-identifier"}})
    assert response.status_code == 422
    assert response.json()["error"] == "Request validation failed."
    assert "private-identifier" not in response.text


def test_frontend_cors_is_limited_to_local_origins():
    allowed = client.options(
        "/api/score",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    denied = client.options(
        "/api/score",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert denied.headers.get("access-control-allow-origin") is None


def test_server_auth_protects_analysis_metrics_and_docs(monkeypatch):
    monkeypatch.setenv("CRAM_REQUIRE_AUTH", "true")
    monkeypatch.setenv("CRAM_API_TOKEN", "test-token")
    assert client.get("/health").status_code == 200
    assert client.post("/predict", json={"profile": PROFILE}).status_code == 401
    assert client.post("/predict", json={"profile": PROFILE}, headers={"Authorization": b"Bearer \xff"}).status_code == 401
    assert client.get("/metrics").status_code == 401

    headers = {"Authorization": "Bearer test-token"}
    assert client.post("/predict", json={"profile": PROFILE}, headers=headers).status_code == 200
    assert client.post("/predict/batch", json={"profiles": [PROFILE]}, headers=headers).status_code == 200
    assert client.get("/metrics", headers=headers).status_code == 200
    assert client.get("/openapi.json").status_code == 401


def test_server_auth_rejects_missing_and_invalid_proxy_tokens(monkeypatch):
    monkeypatch.setenv("CRAM_REQUIRE_AUTH", "true")
    monkeypatch.setenv("CRAM_API_TOKEN", "expected-local-token")
    assert client.get("/health").status_code == 200
    missing = client.post("/api/score", json={"profile": PROFILE})
    invalid = client.post(
        "/api/score",
        json={"profile": PROFILE},
        headers={"Authorization": "Bearer wrong-local-token"},
    )
    assert missing.status_code == invalid.status_code == 401
    assert "wrong-local-token" not in invalid.text
    assert client.post(
        "/api/score",
        json={"profile": PROFILE},
        headers={"Authorization": "Bearer expected-local-token"},
    ).status_code == 200


def test_required_server_auth_fails_closed_without_a_configured_secret(monkeypatch):
    monkeypatch.setenv("CRAM_REQUIRE_AUTH", "true")
    monkeypatch.delenv("CRAM_API_TOKEN", raising=False)
    response = client.post("/predict", json={"profile": PROFILE})
    assert response.status_code == 503
    assert client.get("/health").status_code == 503
    assert "credential" not in response.text.lower()


def test_per_process_rate_limiter_uses_a_rolling_minute():
    from backend.main import RequestRateLimit

    limiter = RequestRateLimit()
    assert limiter.allow(2, now=0)
    assert limiter.allow(2, now=10)
    assert not limiter.allow(2, now=20)
    assert limiter.allow(2, now=61)

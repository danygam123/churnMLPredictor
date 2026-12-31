"""Local FastAPI backend using the same engine functions as Vercel routes.

Run from ``vercel-app`` with ``python -m uvicorn backend.main:app``. Production
continues to use the existing Vercel Python functions; this API is an
independently testable backend and local integration target.
"""

from __future__ import annotations

import time
import os
import importlib
import math
import hmac
from collections import defaultdict, deque
from threading import Lock
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from _engine import EngineError, get_predictor
from api.analyze import analyze_csv, handle as analyze_payload
from api.analyst import answer as answer_analyst, analyst_status
from api.explain import explain_customer
from api.monitor import monitor_rows
from api.recommend import recommend_rows
from api.score import model_identity, score_customer, score_profiles
from api.simulate import simulate as simulate_payload
from ml.preprocessing import INPUT_FEATURES
from ml.industry_intelligence import handle_intelligence

MAX_REQUEST_BYTES = 4_500_000
MAX_BATCH_PROFILES = 1_000
_FEATURE_SET = set(INPUT_FEATURES)


class Thresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")
    medium_threshold: float = Field(ge=0, le=1)
    high_threshold: float = Field(gt=0, le=1)


class ProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: Dict[str, Any]
    thresholds: Optional[Thresholds] = None

    @field_validator("profile")
    @classmethod
    def supported_profile_fields(cls, value: Dict[str, Any]) -> Dict[str, Any]:
        unknown = sorted(set(value) - _FEATURE_SET)
        if unknown:
            raise ValueError("Unsupported customer fields: " + ", ".join(unknown))
        if not value:
            raise ValueError("Provide at least one supported customer detail.")
        return value


class BatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profiles: List[Dict[str, Any]] = Field(min_length=1, max_length=MAX_BATCH_PROFILES)
    thresholds: Optional[Thresholds] = None

    @field_validator("profiles")
    @classmethod
    def supported_batch_fields(cls, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        for index, profile in enumerate(profiles):
            if not profile:
                raise ValueError(f"Profile {index + 1} must include a supported customer detail.")
            unknown = sorted(set(profile) - _FEATURE_SET)
            if unknown:
                raise ValueError(f"Profile {index + 1} has unsupported fields: " + ", ".join(unknown))
        return profiles


class MonitorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rows: List[Dict[str, Any]] = Field(min_length=1, max_length=10_000)
    thresholds: Optional[Thresholds] = None


class CsvBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv: str = Field(min_length=1, max_length=4_000_000)
    thresholds: Optional[Thresholds] = None


class RequestMetrics:
    """Process-local API telemetry; it intentionally contains no request data."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._counts: Dict[str, int] = defaultdict(int)
        self._durations: deque[float] = deque(maxlen=2_000)

    def record(self, path: str, status: int, elapsed: float) -> None:
        with self._lock:
            self._counts["requests_total"] += 1
            self._counts[f"status_{status}"] += 1
            self._counts[f"path_{path}"] += 1
            self._durations.append(elapsed)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            durations = sorted(self._durations)
            p95_index = max(0, math.ceil(0.95 * len(durations)) - 1)
            return {
                "scope": "this FastAPI process only; resets on restart",
                "requests": dict(self._counts),
                "latency_ms": {
                    "samples_retained": len(durations),
                    "mean": round(sum(durations) * 1000 / len(durations), 3) if durations else None,
                    "p95": round(durations[p95_index] * 1000, 3) if durations else None,
                },
            }


class RequestRateLimit:
    """Process-local ceiling for the single trusted service caller."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._window: deque[float] = deque()

    def allow(self, limit: int, now: Optional[float] = None) -> bool:
        if limit <= 0:
            return True
        current = time.monotonic() if now is None else now
        cutoff = current - 60
        with self._lock:
            while self._window and self._window[0] <= cutoff:
                self._window.popleft()
            if len(self._window) >= limit:
                return False
            self._window.append(current)
            return True


def _auth_required() -> bool:
    return os.environ.get("CRAM_REQUIRE_AUTH", "false").strip().lower() in {"1", "true", "yes"}


class RequestBodyLimitMiddleware:
    """Bound request bodies at the ASGI receive boundary, including chunked bodies."""

    def __init__(self, app, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        raw_length = headers.get(b"content-length")
        try:
            declared_length = int(raw_length) if raw_length is not None else 0
        except ValueError:
            await JSONResponse(status_code=400, content={"error": "Invalid Content-Length header."})(scope, receive, send)
            return
        if declared_length < 0:
            await JSONResponse(status_code=400, content={"error": "Invalid Content-Length header."})(scope, receive, send)
            return
        if declared_length > self.max_bytes:
            await JSONResponse(status_code=413, content={"error": "Request body exceeds 4.5 MB."})(scope, receive, send)
            return

        buffered = []
        size = 0
        while True:
            message = await receive()
            buffered.append(message)
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > self.max_bytes:
                    await JSONResponse(status_code=413, content={"error": "Request body exceeds 4.5 MB."})(scope, receive, send)
                    return
                if not message.get("more_body", False):
                    break
            elif message["type"] == "http.disconnect":
                break

        async def replay_receive():
            if buffered:
                return buffered.pop(0)
            return await receive()

        await self.app(scope, replay_receive, send)


metrics = RequestMetrics()
rate_limit = RequestRateLimit()
app = FastAPI(
    title="C.R.A.M. V3 API",
    version="3.0.0",
    description="Validated customer churn scoring and monitoring over the preserved C.R.A.M. model.",
    docs_url=None if _auth_required() else "/docs",
    redoc_url=None if _auth_required() else "/redoc",
    openapi_url=None if _auth_required() else "/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.environ.get(
        "CRAM_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",") if origin.strip()],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.add_middleware(RequestBodyLimitMiddleware, max_bytes=MAX_REQUEST_BYTES)


@app.middleware("http")
async def observe_request(request: Request, call_next):
    def metric_path() -> str:
        route = request.scope.get("route")
        # Route templates bound cardinality and avoid putting user-controlled
        # path segments into process metrics.
        return getattr(route, "path", "unmatched")

    started = time.perf_counter()
    try:
        protected_path = request.url.path not in {"/health", "/api/health"}
        if protected_path and _auth_required():
            expected = os.environ.get("CRAM_API_TOKEN", "")
            scheme, _, supplied = request.headers.get("authorization", "").partition(" ")
            if not expected:
                response = JSONResponse(status_code=503, content={"error": "The analysis service is not configured."})
                return response
            if scheme.lower() != "bearer" or not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
                response = JSONResponse(
                    status_code=401,
                    content={"error": "Authentication is required."},
                    headers={"WWW-Authenticate": "Bearer"},
                )
                return response
            try:
                limit = int(os.environ.get("CRAM_RATE_LIMIT_PER_MINUTE", "120"))
            except ValueError:
                limit = 120
            limit = max(0, min(limit, 10_000))
            if not rate_limit.allow(limit):
                response = JSONResponse(
                    status_code=429,
                    content={"error": "Request rate limit exceeded."},
                    headers={"Retry-After": "60"},
                )
                return response
        response = await call_next(request)
        return response
    finally:
        status = response.status_code if "response" in locals() else 500
        metrics.record(metric_path(), status, time.perf_counter() - started)


@app.exception_handler(EngineError)
async def engine_error_handler(_request: Request, error: EngineError):
    return JSONResponse(status_code=400, content={"error": error.message})


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, error: HTTPException):
    detail = error.detail
    message = detail.get("error") if isinstance(detail, dict) else str(detail)
    return JSONResponse(status_code=error.status_code, content={"error": message})


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(_request: Request, error: RequestValidationError):
    # Pydantic's default response includes the submitted `input`, which can
    # echo private identifiers from rejected extra fields. Return only metadata.
    details = [
        {
            "location": list(item.get("loc", ())),
            "message": item.get("msg", "Invalid value."),
            "type": item.get("type", "value_error"),
        }
        for item in error.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": "Request validation failed.", "details": details},
    )


def _payload(model: BaseModel) -> Dict[str, Any]:
    return model.model_dump(exclude_none=True)


@app.get("/health", tags=["operations"])
def health() -> Dict[str, Any]:
    if _auth_required() and not os.environ.get("CRAM_API_TOKEN"):
        raise HTTPException(status_code=503, detail={"error": "The analysis service is not configured."})
    from ml.industry_intelligence import _load_model_bundle
    try:
        _load_model_bundle("telecommunications_iranian_churn")
    except (RuntimeError, OSError) as error:
        raise HTTPException(status_code=503, detail={"error": "The research model is unavailable."}) from error
    return {"status": "ready", "model_loaded": True, "model": "telecommunications_iranian_churn"}


@app.post("/predict", tags=["prediction"])
def predict(body: ProfileRequest) -> Dict[str, Any]:
    return score_customer(_payload(body))


@app.post("/predict/batch", tags=["prediction"])
def predict_batch(body: BatchRequest) -> Dict[str, Any]:
    return score_profiles(_payload(body))


@app.post("/predict/csv", tags=["data"])
def predict_csv(body: CsvBatchRequest) -> Dict[str, Any]:
    result = analyze_csv(_payload(body))
    if result.get("rejected"):
        raise HTTPException(status_code=422, detail={"error": result.get("reason")})
    return result


@app.post("/explain", tags=["explainability"])
def explain(body: ProfileRequest) -> Dict[str, Any]:
    return explain_customer(_payload(body))


@app.post("/monitor", tags=["monitoring"])
def monitor(body: MonitorRequest) -> Dict[str, Any]:
    return monitor_rows(_payload(body))


@app.get("/models", tags=["models"])
def list_models() -> Dict[str, Any]:
    predictor = get_predictor()
    identity = model_identity(predictor.model_path, predictor.metadata)
    return {"models": [{**identity, "status": "served", "created_at_utc": predictor.metadata.get("created_at_utc")}], "active_model_id": identity["id"]}


@app.get("/models/{model_id}", tags=["models"])
def get_model(model_id: str) -> Dict[str, Any]:
    predictor = get_predictor()
    identity = model_identity(predictor.model_path, predictor.metadata)
    if model_id != identity["id"]:
        raise HTTPException(status_code=404, detail={"error": "That model version is not available in this deployment."})
    return {**identity, "status": "served", "metadata": predictor.metadata}


@app.get("/metrics", tags=["operations"])
def get_metrics() -> Dict[str, Any]:
    return metrics.snapshot()


# Same-origin route aliases let the existing Next.js UI use this local FastAPI
# backend by setting NEXT_PUBLIC_CRAM_API_BASE_URL. Production remains on Vercel.
@app.get("/api/health", tags=["operations"])
def api_health() -> Dict[str, Any]:
    return health()


@app.get("/api/score", tags=["prediction"])
def api_score_ready() -> Dict[str, Any]:
    return {"status": "ready", "engine": "C.R.A.M. V3"}


@app.post("/api/score", tags=["prediction"])
def api_score(body: ProfileRequest) -> Dict[str, Any]:
    return predict(body)


@app.post("/api/analyze", tags=["data"])
def api_analyze(body: Dict[str, Any]) -> Dict[str, Any]:
    return analyze_payload(body)


@app.get("/api/analyze", tags=["data"])
def api_analyze_ready() -> Dict[str, Any]:
    return {"status": "ready", "max_file_mb": 4, "max_rows": 10_000}


@app.post("/api/explain", tags=["explainability"])
def api_explain(body: ProfileRequest) -> Dict[str, Any]:
    return explain(body)


@app.get("/api/explain", tags=["explainability"])
def api_explain_ready() -> Dict[str, Any]:
    return {"status": "ready", "method": "SHAP PermutationExplainer"}


@app.post("/api/monitor", tags=["monitoring"])
def api_monitor(body: MonitorRequest) -> Dict[str, Any]:
    return monitor(body)


@app.get("/api/monitor", tags=["monitoring"])
def api_monitor_ready() -> Dict[str, Any]:
    return {"status": "ready", "reference_rows": 80, "retains_uploaded_data": False}


@app.post("/api/recommend", tags=["recommendations"])
def api_recommend(body: Dict[str, Any]) -> Dict[str, Any]:
    return recommend_rows(body)


@app.get("/api/recommend", tags=["recommendations"])
def api_recommend_ready() -> Dict[str, Any]:
    return {"status": "ready", "engine": "rule-based retention review suggestions"}


@app.post("/api/simulate", tags=["simulation"])
def api_simulate(body: Dict[str, Any]) -> Dict[str, Any]:
    return simulate_payload(body)


@app.get("/api/simulate", tags=["simulation"])
def api_simulate_ready() -> Dict[str, Any]:
    return {"status": "ready", "engine": "what-if scenario simulation"}


@app.get("/api/analyst", tags=["analyst"])
def api_analyst_status() -> Dict[str, Any]:
    return analyst_status()


@app.post("/api/analyst", tags=["analyst"])
def api_analyst(body: Dict[str, Any]) -> Dict[str, Any]:
    return answer_analyst(body)


@app.get("/api/intelligence", tags=["V4 multi-industry intelligence"])
def api_intelligence_registry() -> Dict[str, Any]:
    return handle_intelligence({"action": "registry"})


@app.post("/api/intelligence", tags=["V4 multi-industry intelligence"])
def api_intelligence(body: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return handle_intelligence(body)
    except ValueError as error:
        raise HTTPException(status_code=400, detail={"error": str(error)[:400]}) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail={"error": "The registered analysis model is unavailable."}) from error


@app.get("/api/predict", tags=["legacy model comparison"])
def api_legacy_predict(view: Optional[str] = None) -> Dict[str, Any]:
    if view != "stats":
        return {"status": "ready", "model": "C.R.A.M."}
    legacy = importlib.import_module("api.predict")
    importance = {
        feature: float(legacy.MODEL.feature_importances_[legacy.FEATURES.index(feature)])
        for feature in legacy.FEATURES
    }
    for charge, formula in legacy.METADATA["charge_formulas"].items():
        minutes = formula["minutes_feature"]
        importance[minutes] += importance.pop(charge)
    ranked = sorted(
        ({"name": name, "value": importance[name]} for name in legacy.INPUT_FEATURES),
        key=lambda item: item["value"], reverse=True,
    )
    return {"status": "ready", "model": "C.R.A.M.", "importance": ranked}


@app.get("/api/models", tags=["models"])
def api_models() -> Dict[str, Any]:
    return list_models()


@app.get("/api/model", tags=["models"])
def api_model(model_id: str) -> Dict[str, Any]:
    return get_model(model_id)


@app.get("/api/metrics", tags=["operations"])
def api_metrics() -> Dict[str, Any]:
    return get_metrics()


@app.get("/openapi.json", include_in_schema=False)
def openapi_document():
    return app.openapi()

"""Smoke-test a running C.R.A.M. FastAPI container over HTTP."""

from __future__ import annotations

import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000"
API_TOKEN = os.environ.get("CRAM_API_TOKEN", "")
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


def request(
    path: str,
    payload: dict | None = None,
    *,
    authenticated: bool = True,
) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if path not in {"/health", "/api/health"} and API_TOKEN and authenticated:
        headers["Authorization"] = f"Bearer {API_TOKEN}"
    req = Request(f"{BASE_URL}{path}", data=data, headers=headers)
    try:
        with urlopen(req, timeout=5) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        body = error.read()
        try:
            return error.code, json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return error.code, {}


def main() -> None:
    deadline = time.monotonic() + 90
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            status, health = request("/health")
            if status == 200 and health.get("status") == "ready":
                break
        except (OSError, URLError, TimeoutError) as error:
            last_error = error
        time.sleep(1)
    else:
        raise RuntimeError(f"Container health did not become ready: {last_error}")

    status, unauthorized = request("/predict", {"profile": PROFILE}, authenticated=False)
    assert status == 401, (status, unauthorized)

    status, score = request("/predict", {"profile": PROFILE})
    assert status == 200 and 0 <= score["score"] <= 1, (status, score)

    status, explanation = request("/explain", {"profile": PROFILE})
    assert status == 200 and explanation.get("all_contributions"), (status, explanation)

    status, batch = request("/predict/batch", {"profiles": [PROFILE, PROFILE]})
    assert status == 200 and len(batch["predictions"]) == 2, (status, batch)

    status, rejected = request("/predict", {"profile": {"private-field": "synthetic"}})
    assert status == 422 and "synthetic" not in json.dumps(rejected), (status, rejected)
    print("Container health, authentication, prediction, explanation, batch, and validation checks passed.")


if __name__ == "__main__":
    main()

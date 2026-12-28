# V3.5 Local End-to-End Verification

## Scope and boundary

This replaces the previous cloud-deployed staging objective under the strict $0 constraint. It verifies the local Next.js application, same-origin handler path, server-side proxy, authenticated local FastAPI backend, and shared inference engine. It is **not equivalent to a deployed cloud integration**, and it says nothing about hosted availability, cloud IAM, public network security, scaling, or platform reliability.

The Vercel Python handlers import `_fastapi_proxy.py`; the local `vercel-app/vercel.json` manifest explicitly requests that helper through `includeFiles`. The Python runtime includes reachable project files by default, so this explicit entry may be redundant; no Vercel build checked the packaging result. Per the owner's dashboard review, `main` is Production, `v2-final-development` is the Preview branch, and the project has no environment variables, including the two FastAPI proxy variables. No live settings were modified. Pushes to the target branch trigger Preview behavior; this local E2E test remains distinct from Vercel deployment verification.

## Procedure

From `vercel-app/` after installing root and backend requirements and building Next.js:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path ..\.playwright-browsers).Path
npm run test:e2e
```

The wrapper starts FastAPI on `127.0.0.1:8000` with authentication enabled, starts the Vercel Python handlers configured to proxy to that FastAPI process, starts the built Next.js server and the same-origin browser proxy, then runs Playwright. The token is synthetic, local-only, supplied to server processes, and never placed in browser-side configuration.

The existing 14 customer journeys remain intact. An added integration journey verifies proxy health, prediction through the browser without an Authorization header, sanitized invalid input, and authenticated batch scoring. The other journeys exercise SHAP explanation, CSV portfolio scoring, monitoring, retention suggestions, what-if simulation, and UI errors through the same request path.

Backend/proxy tests also cover missing and invalid tokens, timeout, unavailable upstream, size/field validation, and sanitized error responses. These controls use synthetic test inputs.

## Latest local result

On 2026-11-28, after switching the test harness sample endpoint to deterministic synthetic rows, the FastAPI-backed suite passed **15/15 three times on Windows** (24.6, 26.9, and 23.1 seconds). The latest run exited 0 and logged graceful shutdown for the browser proxy, Next.js, Python handler adapters, and FastAPI. The suite verified browser requests carried no Authorization header, invalid profile input was redacted, unauthenticated FastAPI batch was rejected, and authenticated synthetic batch scoring succeeded. Two earlier runs (23.8 and 22.8 seconds) passed before the synthetic sample override and are not counted as the final synthetic-data repeatability record.

The journeys cover prediction, SHAP explanation, CSV scoring, monitoring, retention suggestions, what-if simulation, analyst facts, and UI error handling through the local proxy path. Python tests cover missing/invalid credentials, timeout, backend-unavailable, request limits, and safe errors. CI on Ubuntu remains a separate runner check and does not count as hosted-service deployment testing. GitHub Actions run 52001452126 passed the browser-integration job on source commit 039db38. The current closeout edits postdate that run, so rerun the workflow on the exact final commit.

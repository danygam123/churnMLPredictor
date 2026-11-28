# C.R.A.M. V3 Post-Implementation Engineering Audit

> **Historical V3 audit.** Its future-hosting recommendations predate the strict $0 V3.5 directive and are superseded. Do not use its Cloud Run/Render suggestions as approved deployment steps. The active V3.5 design is local-only; see `docs/V3_5_ZERO_COST_ARCHITECTURE.md`.

**Audit date:** 2026-11-27
**Scope:** working-tree V3 implementation, existing Vercel application, local FastAPI adapter, ML/runtime, tests, container and CI. This audit made local code and documentation fixes only. It did not commit, push, deploy, alter production settings, create infrastructure, or use credentials.

## Overall engineering assessment

The existing Vercel application remains the source of truth: a Next.js 16 / React 19 client in `vercel-app/`, served by Vercel with same-origin Python function handlers under `vercel-app/api/`. Existing customer workflows and V2 model behavior remain in place. The separate FastAPI app is currently a local/integration adapter over those same engine functions; it is not the production API and must not be exposed as a public service until authentication and operational controls are added.

The code builds and the independent automated suites pass after one audit-discovered FastAPI body replay bug was fixed. The browser journeys all pass, including a newly added Monitoring journey, but the Playwright CLI hangs after reporting every test passed and after its child processes have exited. The local Docker image could not be built because Docker is unavailable in this workstation. Neither limitation is hidden as a pass.

The reported individual prediction latency was dominated by the V2 one-at-a-time sensitivity calculation, with benchmark distortion from measuring while `tracemalloc` was active. The implementation now evaluates all sensitivity counterfactuals in one vectorized model call. On the same host and run method, p50 fell from 254.250 ms to 39.208 ms. This is a local warm in-process comparison, not a Vercel latency or cold-start guarantee.

## Component status

| Component | Status | Audit conclusion |
|---|---|---|
| Existing Vercel frontend and V2 journeys | **VERIFIED** | Next.js/React, client-side session portfolio, navigation and existing prediction, explainability, upload, retention, simulation and analyst flows remain. Production build and 13 legacy browser journeys passed. |
| Monitoring UI integration | **VERIFIED** | Added test proxy routing to the actual Python `api/monitor.py` handler; the new browser journey verifies quality, drift and labeled metrics. |
| Vercel Python function architecture | **VERIFIED** | Existing file-routed Python handlers remain same-origin and stateless. Project root/runtime and function inclusion are documented. No production setting was changed. |
| FastAPI local backend | **NEEDS IMPROVEMENT** | Functional and fully tested locally; it is an adapter, not yet an independently deployable secure production service. No authentication, rate limiting, external telemetry, or durable process-level coordination. |
| API validation and error handling | **VERIFIED** | Strict request models, row/profile bounds, sanitized validation messages, request body cap, stable JSON error envelope and batch parity are covered. |
| Model loading and inference | **VERIFIED** | The deployed champion artifact is content-addressed and loaded once per process under a lock; the batch endpoint vectorizes scoring. Model cold boot and peak native RSS remain unmeasured on a hosting platform. |
| Model promotion and rollback | **NEEDS IMPROVEMENT** | MLflow support is optional and promotion is manually gated. Its registry alias does not alter or restore the artifact in a Vercel deployment; production rollback is deployment/artifact rollback. |
| Monitoring and dataset fingerprinting | **NEEDS IMPROVEMENT** | Data-quality checks, PSI screens, prediction distribution, labeled metrics and fingerprints are implemented. PSI compares against a bundled 80-row sample and signals distribution change, not model degradation. Fingerprints are stable and unsalted. |
| Data processing and upload validation | **VERIFIED** | V2 CSV validation and scoring paths remain; upload limits are bounded and failures preserve the active browser-session dataset. Data is not persisted by the current app. |
| Database and migrations | **VERIFIED** | No application database is configured or needed for current stateless/session-only behavior; therefore no migrations run. Persistent users, audit trails, jobs or longitudinal monitoring require a separately designed consent/retention/access/deletion policy and database plan. |
| Security boundary | **NEEDS IMPROVEMENT** | API keys remain server-side, invalid request values are not echoed, and current Vercel routes are same-origin. CORS is not authorization; the FastAPI service has no auth or rate controls and is blocked from public exposure as-is. |
| Container | **NEEDS IMPROVEMENT** | Dockerfile aligns with Python 3.14 and host-provided `PORT`, runs non-root, and CI is configured to build it. Local Docker execution could not be verified because Docker is unavailable. |
| CI/CD | **VERIFIED** | CI covers Python, frontend tests/typecheck/build, backend tests/container build and browser integration. It intentionally has no deploy job. There is no DB migration job because no database exists. Remote CI execution was not attempted. |
| Playwright lifecycle on Windows | **BLOCKED** | All 14 journeys report passing, but the direct Playwright CLI and npm wrapper both hang after tests finish; no Node/Python/browser processes remain. Clean runner exit is unresolved. |

## Architecture review

- **Frontend:** Next.js 16 App Router and React 19, in `vercel-app/`; npm scripts use Next build/start and Vitest/Playwright. The application uses its existing single-page view/navigation conventions rather than adding a replacement framework.
- **Production API:** existing Vercel Python handlers in `vercel-app/api/` expose same-origin endpoints. `vercel-app/vercel.json` includes model/runtime files for Python functions and sets `maxDuration: 30` only for `api/analyst.py`; other routes use their platform/project limits.
- **Local API:** `vercel-app/backend/main.py` exposes FastAPI endpoints and V2 API aliases. This avoids duplicating ML logic but does not make FastAPI a deployed or authenticated service.
- **Persistence:** uploaded rows, scores and session adjustments stay in the user’s browser session. There is no PostgreSQL integration, migration framework, durable job queue or cross-instance monitoring store. MLflow is optional experiment tracking, not customer-data storage.
- **Deployment boundary:** do not point the production browser directly at a future public FastAPI host until authentication, origin policy, privacy handling, request limits, rate limits, secrets, health/metrics exposure and deployment ownership have been designed.

Vercel documents its Python functions as supporting ASGI applications such as FastAPI, with Python 3.12–3.14 available and a 500 MB uncompressed function bundle limit. Its documented default payload cap is 4.5 MB; a newer 20 MiB public beta requires opt-in and a 4 GB performance memory setting. The current app’s 4 MB CSV policy is within the default. Given the already-working per-file Vercel handlers, moving to a single FastAPI router is not required for V3. See [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python), [Vercel function limits](https://vercel.com/docs/functions/limitations), and [large request body beta](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib).

## API and frontend integration review

The local FastAPI API includes `POST /predict`, `POST /predict/batch`, `POST /predict/csv`, `POST /explain`, `GET /models`, `GET /models/{id}`, `GET /health`, `GET /metrics`, and monitoring routes. Same-origin aliases serve the existing UI when a developer opts into the local backend using `NEXT_PUBLIC_CRAM_API_BASE_URL`; with it unset, the frontend continues to use Vercel routes. The frontend helper now reports structured JSON errors and non-JSON upstream failures without throwing a secondary JSON parse error.

Validation rejects unknown profile keys, invalid thresholds, malformed/bounded batches, and oversized bodies. Error responses exclude submitted input values. Monitoring checks scores and labels before calculating metrics. Batch predictions are checked against individual prediction results. Vercel handler contracts remain independently tested and the browser E2E support proxy now includes the Monitoring route.

**Security caveat:** `NEXT_PUBLIC_CRAM_API_BASE_URL` is public browser configuration. It must never contain a secret. `CRAM_ALLOWED_ORIGINS` only constrains browsers and does not authenticate API callers. Do not publish a standalone FastAPI URL before adding service-side authentication and abuse controls.

## ML engineering and monitoring review

- The existing champion model remains the served model; its artifact SHA-256 is used to derive its model ID. Model and dataset identity consistency is tested against the actual artifact and uploaded CSV bytes.
- Model loading is cached once in each process and now guarded by a double-checked lock to avoid simultaneous duplicate initialization during concurrent cold starts.
- Individual scoring computes sensitivity explanations with one validator/model batch for the populated feature counterfactuals. It preserves the original per-feature delta values in a regression test.
- Batch inference is vectorized and capped at 1,000 profiles. Upload paths retain existing validation and 4 MB UI limits.
- Monitoring reports missing/invalid/duplicate feature rows, prediction distribution, PSI against the shipped 80-customer sample, and classification metrics only when both valid outcome classes exist. PSI is a screening signal; it is neither a trained drift detector nor evidence of accuracy decline.
- Dataset fingerprints use plain SHA-256 to detect exact content identity. Because the hash is stable and unsalted, a party holding candidate data can compare it; do not publish it alongside sensitive known datasets.
- Optional MLflow code has an offline/manual promotion path. MLflow packages/services were not installed or remotely exercised in this audit. The code must not be described as an active production experiment tracker or a live Vercel model registry.
- Rollback to an MLflow alias is not a rollback of the Vercel runtime artifact. A promoted model needs evaluation, reviewed artifact update, a deployment and a verified deployment rollback procedure.

## Security and configuration review

The API keys for optional analyst narration are read by server-side Python (`GEMINI_API_KEY` or `GOOGLE_API_KEY`), not by browser code. `CRAM_ANALYST_MODEL` and `CRAM_ANALYST_TIMEOUT_SECONDS` are optional server-side controls. Secrets must be entered through a deployment secret manager, never a `NEXT_PUBLIC_*` variable or committed `.env` file. The monitoring API’s unsalted fingerprints are disclosed above. No access token, database URL, MLflow credential or other credential was present in the deployment plan.

The local FastAPI API has no authentication, rate limiting, persistent audit log or tenant isolation. It is appropriate for local development/integration but **blocked for direct public exposure**. A future public backend needs an authenticated server-side frontend proxy or equivalent machine/user auth, request quotas/rate limits, narrowly scoped origin policy, health/metrics access policy, structured secret management and an explicit data-retention model.

## Performance investigation

### What caused the reported latency

The earlier benchmark timed requests while `tracemalloc` was active. That distorted timings (the saved baseline audit shows p50 717.410 ms with tracing active; the earlier external report of roughly 1.24 seconds is not reproduced by the corrected method). Stage profiling found the primary algorithmic cost: `predict_single()` validated and scored up to 13 sensitivity counterfactuals sequentially. It was not model initialization, hashing, JSON serialization, or a repeated model load.

The model is cached once per Python process. In the warm local benchmark, a freshly constructed predictor initialized in about 12.010 ms p50; input validation was 7.219 ms; one `predict_proba()` was 8.192 ms; model hashing was 0.203 ms. One score without sensitivity signals took 18.160 ms; the optimized sensitivity path took about 35.984 ms p50. Cold process imports, host scheduling, serverless cold starts and process RSS were not included.

### Same-run before/after results

Method: Windows 11, Python 3.14.6, FastAPI 0.165.0, same process and model, in-process ASGI calls; latency requests ran without tracing; separate request for Python `tracemalloc`; nearest-rank p95. Eight concurrent calls were measured as a group. See `docs/benchmark-results.json` and `scripts/benchmark_api.py`.

| Measurement | Before | After | Change |
|---|---:|---:|---:|
| Individual API p50 | 254.250 ms | 39.208 ms | 84.6% lower |
| Individual API p95 | 262.717 ms | 39.942 ms | 84.8% lower |
| Eight-call concurrent p50 | 2,746.059 ms | 373.190 ms | 86.4% lower |
| Eight-call throughput | 2.889 req/s | 20.895 req/s | 7.2× measured throughput |
| Batch of 80 p50 (post-change) | — | 24.578 ms | no errors |
| Batch of 1,000 p50 (post-change) | — | 45.215 ms | no errors |

The original traced comparison in `docs/benchmark-baseline-audit.json` is retained as historical evidence, not treated as an apples-to-apples baseline. Current benchmark memory figures are Python-managed allocation only and omit NumPy/native allocations. Do not extrapolate these local results into a Vercel or external-host SLA.

## Test and build results

Final post-fix local checks:

| Check | Result |
|---|---|
| Full Python suite | **131 passed** (including FastAPI, model/data fingerprint, monitoring, Vercel handler and ML tests) |
| Frontend Vitest | **26 passed** across 3 files |
| TypeScript | `npm run typecheck` passed |
| Next production build | `npm run build` passed; static `/` and `/_not-found` generated |
| Dependency consistency | `pip check`: no broken requirements |
| npm dependency tree | `npm ls --depth=0` exited successfully; the existing local `node_modules` has two optional `@emnapi`/`@img` packages marked extraneous. CI uses `npm ci` from the lockfile. |
| Diff whitespace validation | `git diff --check` passed |
| Playwright journeys | **14/14 assertions passed**, including V3 monitoring, but runner did not exit cleanly (see below) |
| Docker image build | Not run: Docker CLI is not installed in this workstation |
| Remote GitHub CI | Not run; no push/PR was made |
| Vercel production behavior after these local changes | Not tested by deployment; no deployment occurred |

The Python suite emits existing dependency/deprecation warnings (NumPy/joblib serialization, TestClient/httpx, pytest compatibility, and Windows physical-core discovery). The frontend build also warns that it sees an ancestor `package-lock.json` outside the repository; build still succeeds. Local `node_modules` contains two optional packages marked extraneous, although `npm ls` exits successfully and CI performs clean `npm ci` installs. No warnings were suppressed to claim a clean log.

### Windows Playwright teardown investigation

Both `npm run test:e2e` and direct `node node_modules/@playwright/test/cli.js test` completed all test assertions, then hung without the final reporter summary. After the last journey, no Node, Python, Chrome or Edge processes remained. The Python endpoint and Next servers had therefore exited; the evidence points to a Windows runner/process/stdio teardown issue after test completion, not a live application server shutdown failure. The exact Windows handle or Playwright lifecycle hook causing the wait was not isolated. CI uses Ubuntu and explicitly builds before Playwright, but its clean exit was not remotely verified in this audit. Keep this issue open and retain the run as 14 passed assertions with an unresolved process exit, not a clean green E2E job.

## Issues found and fixes made

1. **Sensitivity work serialized one model call per feature.** Batched counterfactual rows into one validation/model call, preserving output values; added a regression test. This is the measured inference improvement above.
2. **FastAPI body-cap middleware consumed request bodies and replayed a disconnect.** A full test run found valid JSON requests were seen as missing by FastAPI (six failures). Replaced it with ASGI receive-boundary byte limiting and buffered message replay. The full suite now passes, including streamed-body-without-Content-Length coverage.
3. **Monitoring route absent from browser test harness.** Added `/api/monitor` to Python support server and proxy and added journey 14 against the production handler code.
4. **Benchmark instrumentation polluted request timings and p95 was miscomputed for small samples.** Separated memory tracing from latency, corrected nearest-rank p95, added stage timings and same-process before/after sensitivity and concurrency measurements.
5. **Concurrent cold starts could instantiate multiple model objects.** Added double-checked locking around the process-level model cache and a concurrency regression test.
6. **Monitoring input validation counted irrelevant columns and accepted invalid scores/labels.** Restricted duplicate counts to model inputs and validated finite bounded probabilities and binary labels.
7. **FastAPI validation could echo submitted values; metrics path cardinality could grow with caller-supplied paths.** Sanitized validation payloads and recorded route templates/unmatched paths.
8. **Container runtime mismatch.** Aligned Docker Python to the Vercel-selected 3.14 runtime, made it non-root, and bound to host-provided `PORT`.
9. **Playwright lifecycle and build orchestration.** Removed `next build` from Playwright's managed server process; CI now builds before E2E. This did not resolve the local post-test Windows runner hang.
10. **Service error parsing and developer docs.** Added safe fallback handling for non-JSON upstream errors, tests for structured/HTML errors, and corrected model training commands to run from the actual `vercel-app/` package root.

## Deployment architecture recommendation

### Current release recommendation

Keep the Next.js frontend and existing Python functions on Vercel. The current app is stateless, loads a compact bundled champion artifact, and uses bounded request handlers; no long-lived worker or database is required for these flows. The Python runtime can run FastAPI/ASGI in a function, but the current per-file routes are already integrated, same-origin and covered. Any consolidation into one ASGI entry point should be a separately reviewed migration because it changes routing and deployment behavior.

For a future independently operated persistent API, Cloud Run is the preferred evaluation candidate because the corrected container reads the injected `PORT`, can scale to zero, and supports persistent service processes. Start with minimum instances 0 to avoid idle baseline charges; explicitly cap max instances and per-instance concurrency after load/RSS measurement. A nonzero minimum can reduce cold start but bills for warm capacity. Google documents the injected [`PORT`](https://docs.cloud.google.com/run/docs/configuring/services/containers) and [minimum-instance behavior](https://docs.cloud.google.com/run/docs/configuring/min-instances). Check current [Cloud Run pricing](https://cloud.google.com/run/pricing) before provisioning; this audit creates no service and makes no cost guarantee. Render free can be useful for a temporary demo only: it idles after 15 minutes and wakes slowly, and its filesystem is ephemeral ([Render free services](https://render.com/docs/free)).

PostgreSQL is unnecessary until the product commits to durable accounts, jobs, user consent, retention and deletion behavior. If adopted, use managed PostgreSQL, least-privilege access and reviewed migrations; do not store uploaded customer rows or MLflow secrets by default. For MLflow, keep it local/optional for development until a protected tracking server and durable artifact store are selected. MLflow must be operationally configured separately; it does not replace Vercel artifact deployment or rollback.

### Configuration plan (names only; no credentials invented)

| Variable | Configure where | Value/purpose |
|---|---|---|
| `NEXT_PUBLIC_CRAM_API_BASE_URL` | Local Next.js only when using local FastAPI | `http://127.0.0.1:8000`; **unset on current Vercel production** to use same-origin Vercel APIs. Public URL only; never a secret. |
| `GEMINI_API_KEY` or `GOOGLE_API_KEY` | Vercel server-side environment or local backend environment, if analyst narration is enabled | Secret value from provider; configure through secret manager/dashboard. Omit for facts-only mode. |
| `CRAM_ANALYST_MODEL` | Vercel/local server environment, optional | Model override; otherwise application default. |
| `CRAM_ANALYST_TIMEOUT_SECONDS` | Vercel/local server environment, optional | Analyst request timeout; code default is 12 seconds. |
| `CRAM_ALLOWED_ORIGINS` | Local/separate FastAPI service only | Comma-separated exact trusted browser origins. Current default is localhost origins. CORS does not authenticate. |
| `PORT` | Container host-injected | Read by Docker startup command; do not hardcode for Cloud Run. Local container default is 8000. |
| `MLFLOW_TRACKING_URI` | Training/MLflow environment only, optional | Selected tracking server URI. Do not set until a protected server and artifact storage are chosen. Local default is SQLite. |
| `DATABASE_URL` | None currently | **Do not configure now**; unused because there is no app database. Define only with a reviewed PostgreSQL design. |

Vercel project root should remain `vercel-app/`, Python runtime is selected by `.python-version` (`3.14`), and Vercel Git integration continues to build preview/production. CI readiness workflows do not deploy. Backend hosting secrets, host URL and database credentials remain unspecified until approved infrastructure exists.

## Remaining blockers and exact next steps

1. **Before public FastAPI hosting:** design and implement authentication, rate limiting/quotas, service-side trust boundary, health/metrics exposure rules, deployment secrets, and request/data handling policy; add integration/security tests.
2. **Before calling MLflow operational:** install and exercise the optional dependency against an isolated tracking server plus artifact store; test failure/retry, candidate/approval, registry migration and deployment rollback end to end.
3. **Before choosing external backend capacity:** measure process RSS and cold/warm startup on the target host, then size CPU/memory/concurrency/max instances and model load strategy using a repeatable load test.
4. **Before durable analytics or accounts:** decide purpose, consent, retention, access, deletion, and threat model; only then design PostgreSQL schema and migrations.
5. **Resolve Playwright Windows process exit:** reproduce on a clean Windows runner with Playwright diagnostics and inspect test-worker/stdio shutdown hooks. Keep current CI Ubuntu path and require its job to exit successfully before relying on it as the only E2E signal.
6. **Complete CI validation:** run the updated workflow remotely on a PR after the user authorizes/opens one; verify its Docker build and Playwright process exit. No code was pushed as part of this audit.
7. **Production release:** no deployment was made. Review the local diff and this audit, then deploy through the existing Vercel workflow only when explicitly requested.

## Files examined

Reviewed the complete current Git diff, added and modified source, API handlers, Next views/client helper, model/preprocessing/monitoring/registry/tracking modules, FastAPI app/tests, Playwright harness, Docker/Compose, CI, dependency manifests, deployment/security/API/architecture/performance docs, README, Vercel config and benchmark artifacts. Audit fixes and this report are in the uncommitted working tree.

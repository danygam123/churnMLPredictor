# C.R.A.M. V3.5 Initial Architecture Audit

> **Historical snapshot.** Initial provider evaluations and Cloud Run recommendations below were superseded by the user's strict $0 revision. The late addendum describing Cloud Run, Neon, and GCS is also superseded; none of those resources were provisioned or approved. Do not use these recommendations as current provisioning instructions. “Local-only” in this snapshot describes added integration/test services, not the product's production architecture. The current production path remains Vercel; see `V3_5_ARCHITECTURE.md` and `V3_5_RELEASE_HANDOFF.md`.

**Audit date:** 2026-11-27 (America/Los_Angeles)

**Checkout:** `v2-final-development`, clean at start of audit

**Release baseline:** V3 release `49bbfa1`; handoff `2959266`

**Scope:** source, configuration, documentation, local test baseline, available raw research data, and the public V3 CI record. No infrastructure was provisioned, no credentials were used, and no production settings or model artifacts were changed.

## Executive assessment

The production application is still the Next.js 16 / React 19 application in `vercel-app/`, with same-origin, stateless Python functions in `vercel-app/api/`. Those functions call the shared engine in `vercel-app/_engine.py` and `vercel-app/ml/`. The separate FastAPI app in `vercel-app/backend/main.py` adapts the same functions for local integration and is not the production backend. The frontend keeps uploaded rows in browser session state and sends bounded requests; the service does not persist customer rows or prediction history.

The checkout has a passing local baseline for Python (131), frontend unit tests (26), TypeScript, and the Next.js production build. Playwright's 14 journeys pass when the existing workspace browser installation is selected with `PLAYWRIGHT_BROWSERS_PATH`, but the runner remains alive after journey 14 and does not print its final summary. The local Docker CLI is unavailable. The public GitHub Actions run for V3 is successful across all four jobs, including the container build and Ubuntu browser job; it emitted Node.js 20 deprecation warnings for the pinned action major versions.

Two facts change the earlier audit's starting assumptions. First, the ignored raw training CSVs are present in this checkout and their SHA-256 values match the existing champion metadata. Their combined 3,333 rows, split counts, class counts, and 20-column schema are consistent with that metadata; no blank values or exact duplicate rows were found. However, the repository does not establish the source dataset's license or use terms. This is a provenance gate before any new training run. Second, no application purpose currently requires PostgreSQL. A database for customer or analysis history would change the documented privacy contract; the plan therefore keeps customer data transient and only considers storage for explicitly justified operational metadata.

## Repository state and production request flow

- The current branch is `v2-final-development`; `main`, `v2-final-development`, and `codex/phase2-signed-off-backup` are present locally. The start-of-audit working tree was clean. Recent history ends at the V3 handoff and release commits.
- `vercel-app/app/` contains the UI. The views and API helper use same-origin `/api/*` routes by default. `NEXT_PUBLIC_CRAM_API_BASE_URL` is an optional local development override and is public browser configuration.
- Vercel's `vercel-app/vercel.json` bundles the model and Python modules for file-routed handlers. `vercel-app/api/` owns score, explain, analyze, recommend, simulate, analyst, model, health, and monitor endpoints. The deployed app does not need the separate FastAPI process.
- A production request follows browser → same-origin Vercel Python handler → `_engine.py` / `ml/` → bundled model and reference files → JSON response. The predictor is cached per warm process; uploads and analysis are request/session memory only.
- `vercel-app/backend/main.py` exposes direct FastAPI routes and same-origin aliases for local testing. It validates request models, limits bodies and batch sizes, sanitizes validation output, has process-local metrics, and applies development CORS defaults. It has no authentication, durable rate limiter, tenant model, durable telemetry, or production secret boundary. It is not safe to expose publicly as-is.
- A future Vercel-to-FastAPI connection must be server-side. A browser-visible base URL cannot carry a secret. Keep the existing production handlers as the default until a separately reviewed staging path and authentication mechanism are verified.

## Models, data, persistence, and MLflow

- Production serves `vercel-app/models/champion_churn_model.joblib`; its matching metadata describes a HistGradientBoosting model, 13 user inputs, and a content-derived model identity. `champion_model_evaluation.joblib` is the held-out evaluation checkpoint. Existing V3 work did not alter these artifacts.
- Training code is `vercel-app/ml/train.py`, with preprocessing and evaluation in `ml/preprocessing.py`, `ml/evaluate.py`, and `ml/calibrate.py`. The workflow uses seeded stratified splitting and candidates; promotion to Vercel is a separate artifact/deployment review. The existing trainer writes model outputs to the repository-level training `models/` location when the raw data is discovered, separate from `vercel-app/models/` serving artifacts.
- `data/raw/churn-80.csv` has 2,666 rows and 388 churn labels; `data/raw/churn-20.csv` has 667 rows and 95 churn labels. Together: 3,333 rows, 483 churn labels (14.49%), 20 columns, zero blank cells, and zero exact duplicate rows. Both file hashes equal the hashes recorded in `vercel-app/models/model_metadata.json`. The code repository's MIT license does not by itself establish the dataset's license; provenance and reuse terms remain unverified. The 80-row demo CSV is a derived held-out sample and is not training data.
- External lineage is partially corroborated: the 3,333-record Orange/BigML-style churn set is referenced by a [research paper](https://www.mdpi.com/2076-3417/11/11/4742) to the Kaggle [`becksddf/churn-in-telecoms-dataset`](https://www.kaggle.com/datasets/becksddf/churn-in-telecoms-dataset) page, and the split filenames match BigML's published `churn-bigml-80.csv` / `churn-bigml-20.csv` naming. The Kaggle page did not expose readable license metadata during this audit. Treat the dataset license and redistribution/retraining terms as **unverified** until the dataset owner/source terms are confirmed. Public availability alone is not a license.
- No PostgreSQL driver, database URL, ORM, migration framework, or app database schema is present. The privacy/security docs explicitly say customer data is not retained. Do not add customer rows, identifiers, predictions, or unsalted dataset fingerprints to a new database without a separate purpose, consent, retention, deletion, and access-control decision.
- `vercel-app/ml/experiment_tracking.py` optionally logs params, aggregate metrics, dataset fingerprints, metadata, and candidate model artifacts. It defaults to local SQLite and local artifacts. The optional MLflow package is pinned in `requirements-mlops.txt`, but it is absent from this workstation environment. Hosted tracking, remote artifact storage, credentials, and operational verification are absent. `model_registry.py` guards aliases and manual approval; aliases do not change the Vercel artifact.

## Container, deployment, and CI

- `vercel-app/Dockerfile` uses `python:3.14-slim`, installs the app and FastAPI requirements, copies the app and model files, runs as UID 10001, and starts Uvicorn on injected `PORT` (default 8000). `compose.yaml` is a local backend-only service with local CORS origins and a health check. No database or MLflow service is composed.
- `.github/workflows/ci.yml` runs Python checks, frontend Vitest/typecheck/build, backend tests plus Docker build, and Playwright browser integration on Ubuntu. It has no deployment job and no migration job. The public V3 Actions run completed all four jobs successfully; public page showed Node.js 20 deprecation warnings for `actions/checkout@v4`, `actions/setup-python@v5`, and `actions/setup-node@v4`.
- Existing production deployment remains Vercel Git integration from `main`. No deployment or Vercel project changes are in scope for this audit phase.

## Baseline verification

| Check | Result on this checkout | Notes |
|---|---|---|
| Python suite | **131 passed** | Command: `venv\\Scripts\\python.exe -m pytest -q`; 5,562 existing warnings, including dependency deprecations and Windows CPU discovery. |
| Backend suite | **Included in 131 passed** | FastAPI tests are part of the repository Python test suite. |
| Frontend unit tests | **26 passed** | `npm run test`; three files. Vite native config warning appeared. |
| TypeScript | **Passed** | `npm run typecheck`. |
| Production build | **Passed** | `npm run build`; ancestor `C:\\Users\\Danny\\package-lock.json` warning appeared. |
| Playwright | **14/14 assertions passed; runner exit unresolved** | `npm run test:e2e` with `PLAYWRIGHT_BROWSERS_PATH` pointed at the existing `.playwright-browsers`; after journey 14, no reporter summary appeared during observation and Ctrl+C was needed to return. Without that variable, the sandbox-specific browser cache path did not contain Chromium. |
| Local Docker build/start | **Unavailable** | `docker` is not installed or on PATH. No local image or container execution is claimed. |
| Remote Docker / Ubuntu Playwright | **Verified on V3 CI run** | Public GitHub Actions run `46091158855` completed successfully on release commit `49bbfa1`. This is a prior commit's workflow, not a run of future V3.5 changes. |
| Working tree after baseline | **Review required** | Playwright generated ignored test artifacts; no tracked source files were changed by checks. |

The local E2E reproduction confirms the teardown symptom but not its cause. The test code uses standard Playwright page fixtures; the harness launches Python endpoint servers, Next.js, and a Node proxy. The support Python server starts eight `ThreadingHTTPServer` instances on daemon threads and waits indefinitely. The exact lingering handle/process must be isolated before making a cleanup change. The first E2E attempt used the wrong sandbox browser cache and is not counted as assertion evidence; the workspace browser run is the valid 14/14 result.

## Objective-by-objective assessment

| Objective | Current state and relevant files | Missing work, dependencies, risks, and verification |
|---|---|---|
| 1. Backend hosting | FastAPI adapter and Docker image exist; Vercel Python routes remain production. See `vercel-app/backend/main.py`, `vercel-app/api/`, `vercel-app/Dockerfile`, `vercel-app/lib/`, `docs/deployment.md`. | Select a staging host; establish a server-side Vercel proxy and service authentication, secret management, quotas/rate controls, health/readiness policy, log policy, and rollback. Requires a cloud account/billing decision and deployment credentials. Risk: competing backends, exposing secrets/customer data, cold starts/RSS. Verify with authenticated/unauthenticated request tests and staging end-to-end flows before production consideration. |
| 2. PostgreSQL | No app database or schema. Current workflows are deliberately stateless. | Decide a justified data purpose and privacy/retention policy first. If database is solely for MLflow metadata, isolate it from customer data and use least-privilege credentials plus migrations/backups. Requires a provider account and possibly paid usage. Risk: creating unused persistence or silently changing privacy promises. Verify migrations, CRUD, invalid inputs, failure behavior, permissions, persistence, backup/restore. |
| 3. Hosted MLflow | Optional local MLflow logging/registry code; local default is SQLite; MLflow dependency and hosted credentials are absent. See `vercel-app/ml/experiment_tracking.py`, `ml/model_registry.py`, `requirements-mlops.txt`. | Select protected tracking service and durable artifact store; exercise remote run/parameter/metric/artifact logging, retrieval, auth, and failure behavior; clarify promotion vs. Vercel deployment rollback. Requires service account/credentials and possibly paid storage. Risk: artifacts or fingerprint metadata disclose research data; remote alias does not deploy. |
| 4. Retraining/evaluation | Trainer and evaluation pipeline exist; raw split CSVs are now present and match champion hashes. See `vercel-app/ml/train.py`, `ml/preprocessing.py`, `ml/evaluate.py`, `docs/model_evaluation.md`, `vercel-app/models/model_metadata.json`. | Verify original dataset source/license and quality/feature leakage assumptions; run only into candidate output paths, log experiment, compare against the held-out checkpoint with class-sensitive/calibration metrics, and preserve served files. Requires provenance evidence. Risk: training on restricted data or overwriting serving artifacts. Verify fixed seeds, hashes, split isolation, reproducibility, candidate/production parity, and review metrics. |
| 5. Docker verification | Dockerfile and CI build exist; local Docker unavailable; existing V3 CI built image. | Run actual image build/start/health/prediction checks locally or in an isolated CI job, record image and runtime evidence, check memory and graceful shutdown. Do not treat an image build as container functional verification. Risk: Python/model native-memory requirement exceeds free-tier limits. |
| 6. Deployed E2E | Existing Vercel production was smoke-tested at V3; there is no separately deployed FastAPI backend or staging Vercel proxy. | Requires objective 1 staging architecture and isolated deployments. Test prediction, explanation, CSV, monitoring, recommendations, simulation, errors, authentication, oversized requests, outages, latency/concurrency, and data handling. Risk: accidental production routing; verify only on staged URLs/credentials and keep production configuration untouched. |
| 7. Playwright teardown | Fourteen journeys/assertions pass locally when browser path is configured, but CLI does not exit cleanly on Windows. Ubuntu CI previously passes. See `vercel-app/playwright.config.ts`, `tests/e2e/*`, and workflow. | Reproduce under diagnostics, determine which child process/stdio handle remains, implement lifecycle cleanup without forced termination or reduced assertions, then repeat runs on Windows and Ubuntu. Risk: masking a leaked server/worker. |

## Security boundaries and documentation discrepancies

- `CRAM_ALLOWED_ORIGINS` only limits browser origins and does not authenticate API clients. `NEXT_PUBLIC_CRAM_API_BASE_URL` is public and must never contain credentials. FastAPI `/metrics` is process-local operational output and should not be publicly exposed by default.
- Vercel Python functions are the deployed contract; the FastAPI routes are an adapter. There is currently no server-to-server credential or per-user tenant identity.
- The release handoff and `docs/architecture.md` accurately describe the current no-database, no-hosted-MLflow state. The main `README.md` still contains historical V1/Streamlit and root training-model guidance alongside its V3 sections; use `docs/architecture.md`, `docs/deployment.md`, the V3 handoff/audit, and code as the current deployment description. Root `data/raw/` training outputs are distinct from protected `vercel-app/models/` serving artifacts.

## Files and sources reviewed

Reviewed the attached V3.5 master implementation prompt and release/audit handoff; repository Git state; `vercel-app/AGENTS.md`; architecture, deployment, development, security, API, model card/evaluation, V3 handoff and post-implementation audit docs; app/API/backend/ML code; model metadata; data hashes and aggregate quality; Docker/Compose; package and Python requirements; CI; Playwright configuration and harness. Public CI status was checked on the GitHub Actions page. Hosting comparisons and current published pricing constraints are recorded in `docs/V3_5_IMPLEMENTATION_PLAN.md`.

## V3.5 completion directive update — 2026-11-27

This audit is the initial-state record. Its later addendum originally proposed Cloud Run for FastAPI and private MLflow, Neon PostgreSQL for MLflow metadata, and private GCS for MLflow artifacts. That proposal was superseded. The production application remains the existing Vercel project; local FastAPI and local MLflow support integration/verification only. PostgreSQL is outside V3.5 scope. The seven related infrastructure templates are excluded and no resources were provisioned.

The Windows E2E hang was traced to Playwright's managed `taskkill` teardown path. A direct-child graceful-shutdown supervisor was added; the first full run passed 14/14 and exited cleanly. At this initial-audit addendum point, repeat local run and current-branch CI remained pending. Dataset license is still unverified, so no retraining occurred and the champion remains unchanged. Docker remains unverified because no local runtime is installed. See `docs/V3_5_ARCHITECTURE_DECISIONS.md`, `docs/V3_5_PLAYWRIGHT_TEARDOWN_REPORT.md`, `docs/V3_5_DOCKER_VERIFICATION.md`, and `docs/V3_5_RELEASE_HANDOFF.md`.

Historical local regression at this addendum: Python suite 138 passed; Vitest 26 passed; TypeScript and production build passed; two consecutive Windows E2E runs passed 14/14 and exited cleanly. This result is superseded by the 2026-11-28 record in `V3_5_RELEASE_HANDOFF.md` (Python 140 and 15/15 FastAPI-backed journeys twice). Container execution for the current workflow, dataset permission, and hosted infrastructure remain pending or deferred.

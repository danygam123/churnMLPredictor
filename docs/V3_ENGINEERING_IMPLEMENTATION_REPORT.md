# C.R.A.M. V3 engineering implementation report

**Review date:** 2026-11-27
**Scope:** local repository inspection and V3 engineering implementation. No production release was made.

## Architecture and release boundary

C.R.A.M. V3 extends the existing Next.js 16 / React 19 App Router application in `vercel-app/`. The Vercel deployment remains the product interface and continues to route its same-origin `/api/*` requests to the existing Python serverless functions. The task did not change Vercel configuration or publish a deployment.

The added FastAPI service is a local and integration-test adapter over the same Python engine and V2 champion artifacts. It supports canonical prediction, batch, CSV, explanation, model metadata, health, monitoring, and process-local metrics endpoints, along with aliases that let the existing UI target it during local development. `NEXT_PUBLIC_CRAM_API_BASE_URL` selects that API; with the variable unset, the UI continues to call same-origin Vercel routes. FastAPI is not currently deployed to an external host.

The deployed Vercel functions remain stateless. Customer uploads and row-level predictions are not persisted. No database or paid service was introduced. Monitoring compares the active portfolio to the bundled 80-row example and reports quality counts, feature PSI, score distribution, and labeled metrics only where labels support them. This is a research diagnostic, not a production population baseline or historical monitor.

## Changes delivered locally

- Preserved the Vercel frontend, established route contracts, design, model artifacts, and serving semantics.
- Added a V3 Monitoring view and model/dataset SHA-256 identifiers.
- Fixed the existing analytics-summary export contract so it returns the summary and risk/group analytics expected by the download flow; added a regression assertion.
- Added local FastAPI endpoints and aliases, request limits, local-origin CORS defaults, health/model/metrics endpoints, and API tests.
- Added optional MLflow experiment logging and candidate/approval-gated alias utilities. This does not automatically replace or promote the current production champion.
- Added a local-only API Docker image and Compose service. The Vercel frontend is not containerized.
- Added CI for Python checks, frontend unit/type/build checks, API/container checks, and browser integration against the existing Vercel handler code. CI does not deploy.
- Added architecture, API, deployment, development, model, security, performance, and development-log documentation.

## Verification

| Check | Result |
| --- | --- |
| Python suite (root, including FastAPI backend) | **118 passed**, 5,235 warnings, 21.71 s |
| Frontend Vitest | **24 passed** |
| TypeScript check | Passed |
| Next.js production build | Passed; static `/` and `/_not-found` generated |
| `pip check` | No broken requirements |
| In-process API benchmark | Completed; see [`performance.md`](performance.md) and [`benchmark-results.json`](benchmark-results.json) |
| Docker image build | Not run locally: Docker is unavailable. CI is configured to build it. |
| Playwright browser E2E | **13/13 journey assertions passed** against the existing Vercel handler harness. On Windows, the Playwright process then hung during web-server teardown and was interrupted, so its final process exit was not clean. CI installs Chromium and runs the suite in one runner environment. |

The Python warnings are predominantly existing NumPy/joblib deprecation warnings, plus a Starlette/httpx TestClient deprecation and a Windows physical-core discovery warning. The frontend emitted a Vite config-loader warning and a Next.js notice about an ancestor `package-lock.json`; neither blocked its checks. The first local Playwright attempt hit a transient generated `.next` directory `EPERM`; subsequent runs reached and passed all 13 browser journeys.

The first benchmark timings in this report were superseded by the audit: the old script captured request timings while `tracemalloc` was active, inflating the Python-heavy path. The independent audit report and current [`benchmark-results.json`](benchmark-results.json) provide an untraced before/after comparison using the same code path and environment.

## Readiness and outstanding external work

The V3 code is ready for review and local iteration; this is not a production release sign-off. The original model remains untouched. The training CSVs are not present under `data/raw/`, so a reproducible retraining and new evaluation were not possible. Optional MLflow was not installed or configured as a hosted service, and no new experiment run was recorded. The workflow runs tests against the repository’s current artifacts; it does not yet run a DB migration step because the app has no database or migrations.

Before any production traffic is routed to FastAPI, choose and configure a hosting target, HTTPS, authentication/service identity, secrets, cost limits, health checks, and deployment/rollback path. Do not point the Vercel frontend at a public unauthenticated API. If longitudinal monitoring or user-owned datasets become a requirement, revisit the current stateless privacy contract before selecting a database. Hosted experiment tracking and artifact retention also need an explicitly selected service and credentials.

No commit, push, merge, Vercel deployment, external service configuration, or paid infrastructure change was made. Task edits remain uncommitted in the local working tree.

# C.R.A.M. V3 Release and V4 Handoff

**Release date:** November 27, 2026 (America/Los_Angeles)  
**Status:** V3 engineering release is published and serving on the existing Vercel production application. V3 is not declared fully complete; the remaining integration work below is deferred for a later pass.

## A. Release identity

- **Production branch:** `main`
- **Release commit:** `49bbfa1bdc8f5446488ebde1d97e9c2b5959fa05` — `Release C.R.A.M. V3 engineering improvements`
- **Release source branch:** `v2-final-development`
- **GitHub remote:** `https://github.com/danygam123/churnMLPredictor.git`
- **Vercel project:** `churn-ml-predictor` (account `dannygam220-2268`)
- **Vercel production URL:** <https://churn-ml-predictor.vercel.app/>
- **Vercel deployment ID:** Not available from the public response headers or local tooling used for this release. The production alias was verified by serving the release-only `/api/monitor` handler and the release's scoring and analysis contracts.
- **Publication:** The tested release branch was fast-forwarded to GitHub `main`; Vercel's existing Git integration deployed from that production branch. No paid infrastructure or production environment settings were added.

## B. Changes published

- Preserved the existing Next.js 16 / React 19 application, existing V2 prediction behavior, and same-origin Vercel Python functions under `vercel-app/api/`.
- Added portfolio monitoring and data-quality reporting, model and dataset fingerprints, bounded CSV and scoring validation, and prediction metadata.
- Added a separate FastAPI adapter in `vercel-app/backend/` for local development and integration, including individual and batch prediction routes. The FastAPI service is not a separate production deployment.
- Added optional MLflow experiment tracking, local Docker configuration, API documentation, CI validation, and the implementation and audit reports.
- Kept optional integrations configuration-driven. No Gemini, database, MLflow, or public browser API secrets were added to Vercel.

## C. Validation results

### Local verification recorded by the November 27 audit

- Python: **131 passed**.
- Frontend Vitest: **26 passed**.
- TypeScript validation: passed.
- Next.js production build: passed.
- Dependency checks: passed (`pip check`; frontend dependency validation completed).
- Playwright: **14/14 assertions passed**. The Windows runner did not exit cleanly after the assertions; this was treated as a runner teardown issue requiring follow-up, not as a passing teardown.
- Local Docker build: not run because Docker was unavailable on the workstation.

### GitHub Actions for the production branch

- Run: [C.R.A.M. CI](https://github.com/danygam123/churnMLPredictor/actions/runs/46091158855)
- Commit: `49bbfa1bdc8f5446488ebde1d97e9c2b5959fa05`
- Result: **success**, all four jobs completed successfully: Python, frontend, backend-and-container, and browser-integration.
- The remote container image build succeeded. The Ubuntu Playwright workflow also completed successfully, including the browser journeys.

### Production smoke checks

Checked against <https://churn-ml-predictor.vercel.app/> using only a synthetic telecom profile:

- Homepage returned HTTP 200 and rendered the C.R.A.M. workspace.
- GET readiness returned HTTP 200 for `/api/score`, `/api/explain`, `/api/analyze`, `/api/recommend`, `/api/simulate`, `/api/analyst`, `/api/predict?view=stats`, and `/api/monitor`.
- POST `/api/score`: HTTP 200 with a finite score, label, risk band, model version, and signals.
- POST `/api/explain`: HTTP 200 with contributions, reconstructed probability, and the matching model version.
- POST `/api/analyze`: HTTP 200, accepted the one-row synthetic CSV, and returned a dataset fingerprint and model version.
- POST `/api/monitor`: HTTP 200, processed the synthetic analyzed row, and returned quality and monitoring sections.
- POST `/api/recommend`: HTTP 200. The low-risk synthetic profile produced zero review suggestions, which is valid output.
- POST `/api/simulate`: HTTP 200 with baseline and hypothetical scenario probabilities. The result remains a model what-if estimate, not evidence that an intervention will reduce churn.
- The live `/api/monitor` response identified readiness, the bundled 80-row reference sample, and that uploaded data is not retained.

These smoke checks establish that the production routes tested above were reachable and responded to valid synthetic requests. They are not a load test, a complete product acceptance test, or verification of optional external services.

## D. Remaining V3 work and status

| Area | Status | Remaining work |
| --- | --- | --- |
| Existing Vercel frontend and serverless APIs | **VERIFIED for this release** | Keep Vercel as production source of truth; continue broader user acceptance checks as V3 touches are completed. |
| Vercel production deployment | **VERIFIED** | Release routes and synthetic smoke workflows responded successfully. Deployment ID was not available from the checks used here. |
| FastAPI service | **NEEDS IMPROVEMENT / deferred** | It is currently a local/integration adapter. Choose and authorize an external host before exposing it to production traffic; then document authentication, CORS, health checks, cold starts, memory, and rollback. |
| Persistent customer history / PostgreSQL | **BLOCKED / deferred** | No database is configured. Design privacy, retention, tenant isolation, migrations, and access controls before adding customer persistence. |
| Hosted MLflow | **NEEDS IMPROVEMENT / optional** | Optional local/configured tracking code exists; no remote tracking URI or credentials are configured or verified. |
| AI Analyst narration | **NEEDS IMPROVEMENT / optional** | Facts-only behavior is the configured default. No Gemini key is configured in Vercel; external narration was not tested or enabled. |
| Docker on the developer workstation | **BLOCKED for local verification** | Docker was unavailable locally. The GitHub CI container build succeeded. |
| Windows Playwright teardown | **NEEDS IMPROVEMENT** | All 14 assertions passed, but the Windows process did not exit cleanly. Ubuntu browser-integration CI completed successfully. Investigate local runner/server shutdown separately. |
| Benchmark reproducibility | **NEEDS IMPROVEMENT** | Consult `docs/benchmark-results.json` and `docs/V3_POST_IMPLEMENTATION_AUDIT.md` for the measured methodology and limitations. Do not treat local smoke checks as performance measurements. |

The original audit and this release did not configure PostgreSQL, deploy the FastAPI service externally, enable hosted MLflow, add production secrets, or claim V3's broader integration roadmap complete.

## E. V4 product direction

V4 is a later product phase: **multi-industry intelligence, natural-language customer input, and flexible, reliable predictions**. Do not treat the items below as work completed by this release.

1. **Multi-industry and multi-company support:** industry-specific schemas and model features; secure tenant separation; persistent customer records and prediction history only after privacy and retention design.
2. **Natural-language customer input:** extract, normalize, validate, and map ordinary-language descriptions into structured, industry-specific fields. Do not silently invent missing information.
3. **Flexible predictions with incomplete information:** distinguish zero, unknown, missing, estimated, and approximate values; communicate limitations and uncertainty; evaluate performance across levels of missingness.

## F. Next Codex instructions

1. Read `docs/V3_POST_IMPLEMENTATION_AUDIT.md` and this handoff.
2. Inspect the current Git state and the actual live application before claiming release status.
3. Finish the deferred V3 readiness decisions: decide whether hosted FastAPI, PostgreSQL, remote MLflow, or AI narration is needed; identify cost/security implications; obtain authorization before creating paid services or adding production secrets.
4. Complete and document remaining V3 integrations and acceptance checks, then produce a V3 completion assessment. Keep the Vercel frontend and existing V2 workflows intact.
5. Begin V4 only after the remaining V3 release decisions are resolved. Preserve the V4 direction above and avoid silently treating model estimates or heuristic recommendations as proven intervention effects.


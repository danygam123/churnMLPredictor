# C.R.A.M. V3 development log

## Initial state

- Checkout: `v2-final-development`, initially at `2c845745` and tracking both
  `origin/main` and `origin/v2-final-development`.
- Existing user/local change preserved: prediction badge style fix in
  `vercel-app/app/page.tsx`.
- Existing production app: Next.js 16 / React 19 frontend with Vercel Python
  serverless APIs, model artifacts and no database.
- Python baseline before V3 changes: **103 passed**; 5,234 warnings.
- Frontend Vitest baseline before V3 changes: **24 passed**.
- Existing live deployment was inspected earlier in the task; no production
  settings, Git remote, or deployment were changed during this work.

## Decisions

- Keep the existing Vercel app, route contracts, model artifacts and 4 MB
  product upload cap.
- Add FastAPI as a local/testable adapter over the existing Python engine. The
  frontend can opt into it with `NEXT_PUBLIC_CRAM_API_BASE_URL`; production
  continues using the current Vercel functions.
- Do not add PostgreSQL or store customer-level monitoring data. The current
  product's stateless/no-retention contract does not require that database.
- Add a real portfolio monitoring calculation against the bundled 80-row
  sample and explicitly disclose that small reference. Labeled metrics appear
  only when both outcome classes are present.
- Add optional MLflow tracking with local SQLite and manual promotion gates.
  Hosted tracking/model serving is not configured.

## Implementation

- Fixed the V2 analytics-summary export response contract and added a regression
  assertion.
- Added FastAPI canonical prediction, batch, CSV, explanation, model, health,
  metrics, and monitoring endpoints plus aliases for the existing Next.js
  `/api/*` calls.
- Added dataset SHA-256 and model artifact content hash identifiers.
- Added portfolio data-quality, feature PSI, prediction-distribution and
  labeled-outcome monitoring with a new frontend page.
- Added local Docker/Compose backend, GitHub Actions validation, optional MLflow
  tracking/registry utilities, and architecture/API/model/security/deployment
  documentation.
- Added cross-platform Python selection to the Playwright server harness and a
  CI browser-integration job. All 13 existing browser journeys passed locally;
  Windows test-server shutdown did not exit cleanly after the last assertion.
- Full local Python suite after changes: **118 passed**. Frontend: **24 passed**;
  typecheck, build, `pip check`, and the API benchmark passed.

## Blockers and limits

- Docker is unavailable in the implementation environment; the image build is
  configured in CI but has not been run locally.
- The training CSVs are not present in `data/raw/`; the model was not retrained.
- Optional MLflow is not installed/configured as a remote service; the tracking
  code and dependency are provided, but a real new training run was not logged.
- No PostgreSQL or hosted backend/monitoring service is configured. No paid
  infrastructure or external hosting changes were made.
- The monitoring reference is a small benchmark sample, not a production or
  full-training baseline. There is no persistent production monitoring history.
- Nothing was committed, pushed, merged or deployed.

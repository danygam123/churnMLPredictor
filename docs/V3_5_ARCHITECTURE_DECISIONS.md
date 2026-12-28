# C.R.A.M. V3.5 Architecture Decisions

**Updated:** 2026-12-26

**Status:** The existing Vercel architecture is the production architecture. V3.5 completes local integration and release verification around it without introducing a second production backend or customer database.

## Current decisions

| Area | Decision | Evidence boundary |
| --- | --- | --- |
| Production application | Keep the existing Next.js application and same-origin Python serverless functions on Vercel. The project root stays vercel-app. | Production settings and model are unchanged by this branch. Existing production routes were smoke-checked with synthetic input. |
| FastAPI | Keep the authenticated FastAPI adapter for local development, Docker, and CI integration checks. | It runs on loopback in local/CI workflows. It is not a separately hosted production API. |
| Customer persistence | No customer database or persistence is part of V3.5. | Uploaded rows and predictions remain in browser session memory. PostgreSQL was removed from the V3.5 objective list. |
| MLflow | Local MLflow with SQLite metadata and local artifacts remains supported. | CI verifies synthetic tracking and registry behavior. Hosted MLflow is optional only if the exact plan is verified as $0 with no payment method and an authorized account is available. It is not a release blocker. No hosted account was created. |
| Dataset and model | Preserve the production champion. Block training and derived-model uploads until the current champion data rights are established. | The project owner identifies Mendeley v1 as the historical C.R.A.M. dataset, and its local file hash matches the published hash. It differs from the current 3,333-row files, whose associated Kaggle metadata reports Unknown; Mendeley privacy and underlying-rights questions also remain. |
| CI and containers | Use the existing standard GitHub Actions workflow for tests and the API container smoke. | The latest recorded run passed all five jobs on its source revision. CI has no production deploy step. |
| Financial boundary | Keep new infrastructure spend at $0. | No payment method, trial, paid plan, external service, or billing setup was created. |

## Production request path

```mermaid
flowchart LR
  Browser[Browser] --> VercelUI[Next.js on Vercel]
  VercelUI --> API[Same-origin Vercel Python functions]
  API --> Engine[Shared C.R.A.M. engine]
  Engine --> Champion[Preserved champion artifact]
```

The deployed product keeps its existing routes and stateless request behavior. It does not send user-uploaded rows to a database or persist them on the server.

## Local integration path

```mermaid
flowchart LR
  Browser[Playwright browser] --> Next[Local Next.js]
  Next --> Handler[Local Vercel handler adapter]
  Handler -->|server-only synthetic token| FastAPI[Authenticated FastAPI on loopback]
  FastAPI --> Engine[Shared C.R.A.M. engine]
  Engine --> Champion[Preserved champion artifact]
  Tracker[Local MLflow verifier] --> SQLite[(Temporary SQLite metadata)]
  Tracker --> Artifacts[(Temporary local artifacts)]
```

The local E2E harness uses synthetic data and cleans up owned services. This tests integration wiring, not a cloud FastAPI deployment or external service availability.

## Dataset rights and artifact boundary

The local provenance verifier checks file hashes, schema, counts, nulls, duplicates, target balance, serving feature definitions, and the known one-cent source-charge differences. It does not establish rights. Both training entry points now stop before reading/downloading data or writing model artifacts while rights are unresolved. The production champion and its metadata remain the fixed comparator.

## Hosted tracking option

DagsHub publishes an Individual $0 plan and an MLflow integration, but current no-card signup requirements and the user's authorized account access were not independently verified. No project or account was provisioned. Local MLflow is sufficient for V3.5 closeout; if the hosted option is considered later, verify plan limits, payment requirements, authentication, privacy, and artifact rights first.

References: [DagsHub pricing](https://dagshub.com/pricing), [DagsHub MLflow integration](https://dagshub.com/docs/integration_guide/mlflow_tracking/), [Kaggle Terms of Use](https://www.kaggle.com/terms), and the [V3.5 dataset provenance report](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md).

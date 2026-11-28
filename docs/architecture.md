# C.R.A.M. V3 architecture

## Current runtime

```mermaid
flowchart LR
  Browser[Next.js 16 / React 19 UI on Vercel]
  VercelAPI[Vercel Python functions]
  LocalUI[Next.js local dev server]
  FastAPI[Local FastAPI API]
  Engine[Shared Python ML and analytics modules]
  Artifacts[Versioned-in-deployment joblib + JSON artifacts]
  Reference[Bundled 80-row benchmark sample]
  MLflow[Optional local MLflow + SQLite registry]

  Browser -->|same-origin /api/*| VercelAPI
  VercelAPI --> Engine
  LocalUI -->|NEXT_PUBLIC_CRAM_API_BASE_URL| FastAPI
  FastAPI --> Engine
  Engine --> Artifacts
  Engine --> Reference
  Training[Offline train.py] --> MLflow
  Training --> Artifacts
```

The Next.js App Router, React client views, CSS design, built-in sample and
existing same-origin Vercel API remain the production product. Vercel Python
functions are stateless and keep uploads in request memory. The existing V2
API modules remain the production adapter and source of truth for model
semantics.

FastAPI is a local, independently testable adapter over those same services. Set
`NEXT_PUBLIC_CRAM_API_BASE_URL=http://127.0.0.1:8000` in the Next.js environment
to run the existing UI against FastAPI. If it is unset, the browser uses the
current relative Vercel routes. FastAPI is not deployed separately in this
change, and the production Vercel project is not modified.

## Request and data lifecycle

CSV is validated by `vercel-app/_engine.py`, normalized by
`vercel-app/ml/preprocessing.py`, then scored by the preserved champion
pipeline. The browser keeps the active dataset in memory for its session. It
sends the current scored view to individual API operations as needed. No
customer rows, identifiers, uploads, or predictions are written to a database
or log.

The V3 monitoring screen computes data quality, population-stability screens,
prediction distributions, and labeled metrics for the current portfolio. Its
comparison reference is the bundled 80-customer benchmark sample. That sample
is deliberately disclosed as a small research reference, not a production
population baseline. There is no longitudinal monitoring history in Vercel.

## Persistence decision

No PostgreSQL database or customer-prediction table is introduced. The V2
privacy contract intentionally avoids retaining user datasets, and the product
has no accounts, jobs, or server-side dataset ownership model. Adding persistent
customer-level records would change that contract without a product need.

Opt-in local MLflow tracking uses a SQLite-backed metadata store and local
artifacts. A remote `MLFLOW_TRACKING_URI` can be configured by a developer, but
no hosted service, credentials, or paid infrastructure are configured here.
Vercel's writable filesystem is not a durable store; production ML model
versions remain artifacts included in a reviewed Vercel deployment.

## Vercel boundary

The current project uses the Vercel Python runtime and conventional file-based
functions. Request size and execution duration remain bounded by the deployed
project settings; C.R.A.M. keeps its existing 4 MB CSV cap and 10,000-row
portfolio limit. The runtime's filesystem is treated as read-only. The
additional monitoring reference is explicitly included in the function bundle.

The separate FastAPI service can run locally or be hosted later, but hosting it
as a long-running service would require selecting an external or separately
configured runtime. Frontend/API routing, HTTPS, service-to-service
authentication, secrets and cost controls must be configured before routing
production traffic to an external backend.

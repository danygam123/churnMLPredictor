# C.R.A.M. V3 architecture

## Production boundary

The production product remains the Next.js application and same-origin Python functions in `vercel-app/`, served by Vercel. Vercel routing, environment settings, and champion model are unchanged. The browser keeps uploaded rows in session memory; the application does not write customer rows, uploads, or prediction records to a database or application log.

## Approved V3.5 local integration

```mermaid
flowchart LR
  Browser[Playwright browser]
  Next[Built Next.js on loopback]
  Handlers[Local Vercel Python handlers]
  Proxy[Server-side auth proxy]
  FastAPI[Authenticated FastAPI on 127.0.0.1:8000]
  Engine[Shared C.R.A.M. engine]
  Model[Unchanged champion artifact]
  MLflow[Local MLflow server]
  SQLite[(SQLite metadata)]
  Files[(Local artifact directory)]

  Browser -->|same-origin| Next
  Browser -->|same-origin API| Handlers
  Handlers --> Proxy --> FastAPI --> Engine --> Model
  Engine -->|benchmark sample| Model
  MLflow --> SQLite
  MLflow --> Files
```

The npm E2E supervisor starts FastAPI, local Vercel Python handler adapters, Next.js, and a browser same-origin proxy. The handler process attaches a synthetic bearer token when forwarding to FastAPI. The browser never receives the token. Authenticated integration testing is local and uses synthetic data; it does not verify deployed networking, cloud auth, or cloud availability.

The proxy stays disabled when `CRAM_FASTAPI_UPSTREAM_URL` is unset. This preserves the Vercel handlers' normal production behavior.

## Persistence and model lifecycle

No customer database is introduced. Optional local MLflow uses SQLite metadata and local filesystem artifacts. Its isolated verifier creates synthetic data under a temporary directory and removes it after graceful shutdown. A separate persistent local server can use `.local/mlflow/`. Model registry aliases are metadata only; production model changes require a reviewed artifact update and Vercel deployment.

## Cost and service boundary

The existing Vercel application remains the canonical production architecture. The FastAPI service is local/CI integration support; it is not deployed as a separate production API. PostgreSQL and customer persistence are outside V3.5 scope. Local MLflow is supported. Hosted MLflow is optional only if the selected plan is verified to remain $0 without a payment method and the account is authorized; it is not a release blocker. See `V3_5_ZERO_COST_ARCHITECTURE.md`.

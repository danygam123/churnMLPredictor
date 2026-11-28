# C.R.A.M. API

## Production Vercel API

The Next.js frontend uses same-origin routes. They remain the deployed
production interface, preserving the V2 contract.

| Path | Method | Request / response |
|---|---|---|
| `/api/score` | POST | `{ "profile": { ...13 supported inputs... }, "thresholds": { ...optional bands... } }` -> score, label, estimated inputs, separate risk band and model artifact id |
| `/api/analyze` | POST | `{ "csv": "...", "thresholds": ... }` -> validated/scored rows, summaries, warnings, dataset SHA-256 and model id |
| `/api/analyze` | POST | `{ "rows": [...scored rows...], "thresholds": ... }` -> current summaries and analytics CSV records |
| `/api/explain` | POST | `{ "profile": { ... } }` -> fixed-reference SHAP explanation |
| `/api/recommend` | POST | `{ "rows": [...] }` -> human-review suggestions |
| `/api/simulate` | POST | `{ "profile": { ... }, "scenarios": [...] }` -> up to three predictive what-if results |
| `/api/analyst` | GET / POST | provider configuration status, or restricted analytics answer |
| `/api/monitor` | POST | `{ "rows": [...], "thresholds": ... }` -> data-quality, PSI and labeled-outcome report |
| `/api/health` | GET | model load readiness |
| `/api/models` | GET | the content-addressed model artifact in the current deployment |
| `/api/models?id=<model-id>` | GET | metadata for the current artifact; unknown ids return 404 |

Uploads remain capped at 4 MB and 10,000 rows. The Vercel function body limit
is respected; C.R.A.M. does not depend on an opt-in larger Vercel payload
setting.

## FastAPI local backend

Start from `vercel-app/`:

```powershell
python -m pip install -r requirements.txt -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

OpenAPI is at `http://127.0.0.1:8000/docs` and the schema is at
`/openapi.json`. The canonical routes are:

| Path | Method | Request / behavior |
|---|---|---|
| `/health` | GET | Loads/checks the serving model and returns 503 if unavailable |
| `/predict` | POST | `{ "profile": { ... }, "thresholds": ... }` -> single score |
| `/predict/batch` | POST | `{ "profiles": [{...}, ...], "thresholds": ... }` -> vectorized scores (max 1,000) |
| `/predict/csv` | POST | `{ "csv": "...", "thresholds": ... }` -> validated batch analysis |
| `/explain` | POST | Single-customer SHAP explanation |
| `/models` | GET | Lists the deployed model artifact |
| `/models/{id}` | GET | Returns metadata for the current model or 404 |
| `/monitor` | POST | Dataset-level quality/drift and labeled performance report |
| `/metrics` | GET | Process-local request counts and latency summary; resets on restart |

FastAPI also exposes `/api/*` aliases for the existing Next.js frontend so
local UI work can use the same API paths as production. The local CORS allowlist
defaults to `localhost:3000` and `127.0.0.1:3000`; override it with
`CRAM_ALLOWED_ORIGINS` only for a known development origin.

## Error and privacy behavior

FastAPI validates profile feature names with Pydantic, applies bounded batch and
body sizes, and returns structured errors. Vercel retains its existing
user-facing messages. API requests do not persist rows or identifiers. API keys
are read only by the server-side Analyst integration. Operational counters are
aggregates, not request-body logs.

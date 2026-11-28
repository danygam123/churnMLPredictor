# Deployment

## Production Vercel application

Vercel's project root remains `vercel-app/`. The existing Next.js frontend and
Python functions remain the production deployment. The Python functions load
the packaged model, serve same-origin `/api/*` routes, and process requests in
memory. The repository's Vercel Git integration remains responsible for
preview/production builds. CI validates readiness but does not deploy, push, or
change Vercel settings.

The current product uses the 4 MB CSV and 10,000-row limits. It does not write
files to persistent Vercel storage or depend on a persistent Python process. An
80-customer benchmark reference is bundled for the new monitoring route.

## Local API and frontend

```powershell
# From repository root
python -m pip install -r requirements.txt
python -m pip install -r requirements-mlops.txt  # optional, only for MLflow

# Terminal 1: local FastAPI backend
Set-Location vercel-app
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Next.js frontend
Set-Location vercel-app
$env:NEXT_PUBLIC_CRAM_API_BASE_URL = "http://127.0.0.1:8000"
npm ci
npm run dev
```

Use `docker compose up --build` from the repository root to run the backend
container locally. It does not containerize or replace the Vercel frontend.

For local Gemini narration, provide `GEMINI_API_KEY` to the FastAPI process
using a local, ignored `.env` or host environment. The key is not a browser
variable. Facts-only mode needs no key.

## Optional MLflow

Install `requirements-mlops.txt`. Training is offline and expects the two
ignored files under `data/raw/`. Track an evaluated run and register it as a
candidate with:

```powershell
Set-Location vercel-app
python -m ml.train --log-mlflow
```

By default the tracking backend is a local SQLite file `mlflow.db` at the
repository root and artifacts are local. To use a remote tracking server,
configure `MLFLOW_TRACKING_URI` in the training environment. Never use uploaded
customer data for experiment tracking.

Registered models are not automatically promoted. After reviewing held-out
results, manually approve and select a version:

```powershell
python -m ml.model_registry --version 2 --alias champion --approve
```

This MLflow alias does not hot-swap the deployed Vercel artifact. Production
model changes require a reviewed artifact change and Vercel deployment.

## Deployment boundary

No separate public FastAPI host, PostgreSQL, MLflow server, observability SaaS,
credentials or paid plan changes were configured. If a long-running/durable
backend becomes necessary, keep the Next.js frontend on Vercel and provision a
separate service only after selecting a host, authentication, storage, and cost
model. Current Vercel Python functions can continue serving the app for bounded
inference and analysis requests.

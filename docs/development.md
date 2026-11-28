# Development guide

## Setup

Use the Python version in `vercel-app/.python-version` (currently 3.14). Install
Python dependencies from the repository root and frontend dependencies from
the Vercel app directory:

```powershell
python -m pip install -r requirements.txt
Set-Location vercel-app
npm ci
```

Run Next.js with the Vercel local function harness described in
`vercel-app/README.md`, or run the independent FastAPI backend at port 8000 and
set `NEXT_PUBLIC_CRAM_API_BASE_URL` in the Next.js process. FastAPI OpenAPI
documentation is served at `/docs`.

## Tests and checks

```powershell
# Repository Python tests (MLflow itself is optional)
python -m pytest -q

# Local FastAPI tests specifically
python -m pytest -q vercel-app/backend/tests

# Frontend
Set-Location vercel-app
npm run test
npm run typecheck
npm run build
npm run test:e2e
```

The E2E server starts the already-built Next.js app; run `npm run build` first.

CI runs Python tests and dependency checks, frontend tests/typecheck/build, and
a Docker image build. No database migrations are configured because the product
does not persist customer or prediction data.

## Model training

Raw training CSVs are intentionally git-ignored. Restore the authorized public
research files as `data/raw/churn-80.csv` and `data/raw/churn-20.csv`, then run
`python -m ml.train`. The code uses the existing stratified train/test split and
training-only cross-validation. Do not use the 80-row public demonstration
sample to train or tune a model.

Run model training from `vercel-app/` so the `ml` package resolves correctly.
Add `--log-mlflow` only after installing the optional `requirements-mlops.txt`:

```powershell
Set-Location vercel-app
python -m ml.train --log-mlflow
```

This registers a candidate; model promotion remains manual.

## Changes and releases

Preserve the Vercel project root and existing `/api/*` contracts. Run CI before
merging. A production Vercel deployment is not performed by the GitHub Actions
workflow and requires the repository's normal reviewed Git/Vercel release
process.

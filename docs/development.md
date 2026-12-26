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

Training is currently blocked because dataset source identity and reuse/model
distribution rights are unresolved. Both `train_model.py` and
`vercel-app/ml/train.py` stop before download, data loading for training, or
artifact writes. Run `python scripts/verify_dataset_provenance.py` for the
read-only local integrity and schema check; that command does not train. Do not
clear the training gate until the documented rights blocker is resolved.

After authoritative rights are established, update the training workflow and
its recorded clearance in a reviewed change. The historical 80-row demo sample
must not be used to train or tune a model.

## Changes and releases

Preserve the Vercel project root and existing `/api/*` contracts. Run CI before
merging. A production Vercel deployment is not performed by the GitHub Actions
workflow and requires the repository's normal reviewed Git/Vercel release
process.

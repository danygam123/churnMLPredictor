# Deployment

## Production Vercel application

The Vercel project root remains `vercel-app/`. The existing Next.js frontend and Python functions remain the production application. The functions load the packaged model, serve same-origin `/api/*` routes, and process requests in memory. CI validates readiness but does not deploy or change Vercel settings.

The local `vercel-app/vercel.json` manifest adds `_fastapi_proxy.py` to the Python function `includeFiles` set because the API handlers import this shared helper. With `CRAM_FASTAPI_UPSTREAM_URL` unset, the helper leaves the existing Vercel handler path in place. If configured, handlers proxy server-side and need `CRAM_FASTAPI_TOKEN`. Per the owner's Vercel dashboard review, Production is `main`, `v2-final-development` is the Preview branch, and no project environment variables are configured; both `CRAM_FASTAPI_UPSTREAM_URL` and `CRAM_FASTAPI_TOKEN` are absent. No Vercel settings or variables were changed.

Although the GitHub Actions workflow does not deploy, Vercel Git integration creates Preview deployments for pushes to `v2-final-development`; the Production branch is `main`. A Preview deployment for this branch has already been observed. Pull Request Preview behavior was not independently tested. The authorized release push may create a new Preview; it must not be promoted or merged to `main`.

## Local authenticated FastAPI integration

Install requirements from the repository root, build Next.js, then use the supervised local integration command:

```powershell
python -m pip install -r requirements.txt -r vercel-app/backend/requirements.txt -r requirements-mlops.txt
python -m pip check
Set-Location vercel-app
npm ci
npm run build
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path ..\.playwright-browsers).Path
npm run test:e2e
```

The E2E supervisor starts the local authenticated FastAPI backend, Vercel Python handler adapters, built Next.js app, and browser proxy. The existing handler proxy forwards API requests server-side to `http://127.0.0.1:8000`. A synthetic local token is kept out of browser configuration. The harness owns and gracefully shuts down all four processes.

For API-only development, from `vercel-app/`:

```powershell
$env:CRAM_REQUIRE_AUTH = "true"
$env:CRAM_API_TOKEN = "replace-with-a-local-random-token"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep any manually created token in the local environment, never source control or `NEXT_PUBLIC_*`. Stop the server with Ctrl+C.

The Docker Compose option is authenticated and loopback-only. Set a random local `CRAM_API_TOKEN` in the shell before `docker compose up --build`; the Compose configuration refuses to start without it and binds only `127.0.0.1:8000`.

## Local MLflow

Install `requirements-mlops.txt`. From the repository root:

```powershell
$Data = Join-Path (Get-Location).Path ".local\mlflow"
New-Item -ItemType Directory -Force -Path (Join-Path $Data "artifacts") | Out-Null
$DataUri = (Resolve-Path $Data).Path.Replace("\", "/")
$Backend = "sqlite:///$DataUri/tracking.db"
$Artifacts = "file:///$DataUri/artifacts"
python -m mlflow server --backend-store-uri $Backend --default-artifact-root $Artifacts --no-serve-artifacts --host 127.0.0.1 --port 5050 --workers 1
```

Keep the persistent data under `.local/mlflow/`, bound to loopback. Stop with Ctrl+C. Run `python scripts/verify_local_mlflow.py` for an isolated synthetic server check that removes its temporary store after graceful shutdown. Do not track real customer uploads or unauthorized training data.

## CI and deferred hosting

The public GitHub repository uses standard `ubuntu-latest` hosted runners to build and run the API image and verify local MLflow. No deployment or registry-push job exists. Cloud Run, Neon, GCS, hosted MLflow, and external FastAPI hosting are deferred under the strict $0 rule. No external account or billing setup is approved.

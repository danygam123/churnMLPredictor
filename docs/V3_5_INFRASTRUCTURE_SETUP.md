# C.R.A.M. V3.5 Local Setup

This guide covers local integration and verification. The production application remains the existing Vercel deployment described in V3_5_ARCHITECTURE.md. These local tools require no new external account, payment method, trial, cloud project, or hosted service.

## Install project dependencies

From the repository root:

```powershell
python -m pip install -r requirements.txt -r vercel-app/backend/requirements.txt -r requirements-mlops.txt
python -m pip check
Set-Location vercel-app
npm ci
npm run build
```

The root training CSVs are not needed for local FastAPI, browser, or MLflow smoke verification. Do not retrain until the dataset permission gate in `V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md` is resolved.

From the repository root, run the read-only integrity check:

```powershell
python scripts/verify_dataset_provenance.py
```

Both historical training entry points are guarded and will stop until rights are established. The optional LightGBM benchmark package is not included in the default requirements; see `requirements-training-lightgbm.txt` for its no-fix advisory and restricted purpose.

## Start the authenticated local API integration

The recommended full-stack command starts FastAPI on loopback, launches the same-origin Python handler proxy and built Next.js app, runs all Playwright journeys, and gracefully stops every owned process:

```powershell
Set-Location vercel-app
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path ..\.playwright-browsers).Path
npm run test:e2e
```

The wrapper uses a synthetic local-only bearer token. The FastAPI process binds to `127.0.0.1`; the Vercel Python handler proxy receives the token in its server environment and forwards same-origin requests to FastAPI. The browser never receives the token. The wrapper uses the built Next.js application; run `npm run build` first after frontend changes.

To run FastAPI by itself for API development, from `vercel-app/`:

```powershell
$env:CRAM_REQUIRE_AUTH = "true"
$env:CRAM_API_TOKEN = "replace-with-a-local-random-token"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep the token local and never place it in a `NEXT_PUBLIC_*` variable. Stop the standalone server with Ctrl+C.

For the backend-only Compose service, bind it to loopback and require a local token as well:

```powershell
$env:CRAM_API_TOKEN = [guid]::NewGuid().ToString("N")
docker compose up --build
```

`compose.yaml` fails closed if `CRAM_API_TOKEN` is missing and publishes only `127.0.0.1:8000`. Use the token in an Authorization header for direct API calls. The supported browser integration remains the authenticated same-origin E2E proxy above; do not expose the token to browser code. When finished, run `docker compose down` and remove the shell token with `Remove-Item Env:CRAM_API_TOKEN`.

## Start persistent local MLflow

Install `requirements-mlops.txt` first. From the repository root in PowerShell:

```powershell
$Data = Join-Path (Get-Location).Path ".local\mlflow"
New-Item -ItemType Directory -Force -Path (Join-Path $Data "artifacts") | Out-Null
$DataUri = (Resolve-Path $Data).Path.Replace("\", "/")
$Backend = "sqlite:///$DataUri/tracking.db"
$Artifacts = "file:///$DataUri/artifacts"
python -m mlflow server --backend-store-uri $Backend --default-artifact-root $Artifacts --no-serve-artifacts --host 127.0.0.1 --port 5050 --workers 1
```

The server binds to loopback. Keep `.local/mlflow/` on local disk for persistence; do not put raw customer uploads, secrets, or unauthorized datasets there. Use `MLFLOW_TRACKING_URI=http://127.0.0.1:5050` in the local training process to select it. Stop the server with Ctrl+C.

The isolated smoke verifier creates a temporary SQLite database, synthetic experiment/run/artifact/dummy model, verifies model registration and alias behavior, gracefully stops its own local server, and removes the test directory:

```powershell
python scripts/verify_local_mlflow.py
```

The local tracking server has no authentication configured. It must stay bound to loopback and must not be exposed to a network. No invalid-token MLflow test applies unless a developer separately enables and reviews local MLflow authentication.

## CI behavior

The repository's public Actions workflow uses standard `ubuntu-latest` runners. Run `52001452126` passed Python, frontend, backend/container, local MLflow, and browser integration jobs on source commit `039db38`. The backend/container job built and smoke-tested the API image. CI has no deployment or image-publishing step. Re-run and record CI against the exact final closeout commit before treating these checks as current.

The CI workflow has no deploy step, but a Git push triggers Vercel Git integration. Per the owner's dashboard review, `main` is Production and `v2-final-development` is the Preview branch; pushes to the target branch create Preview deployments. No project environment variables are configured, including `CRAM_FASTAPI_UPSTREAM_URL` and `CRAM_FASTAPI_TOKEN`. The local `vercel-app/vercel.json` change explicitly requests `_fastapi_proxy.py` in `includeFiles`, because the Vercel Python handlers import it. Vercel's Python runtime includes reachable project files by default, so the explicit glob may be redundant; no Vercel build verified necessity. No live setting was changed.

## Stop and cleanup

- `npm run test:e2e` shuts down its owned Python, FastAPI, Next.js, and proxy processes gracefully.
- Stop a manually started FastAPI or MLflow process with Ctrl+C.
- Delete `.local/mlflow/` only if you no longer need its local experiments, registered model metadata, or artifacts.
- The verifier's temp directory is removed only after successful graceful server shutdown. If shutdown fails, it reports and retains the isolated directory for investigation.

# C.R.A.M. V3.5 Zero-Cost Architecture

## Non-negotiable financial boundary

This milestone must add **$0 infrastructure spending**. It uses no payment method, Google Cloud billing account, trial, paid subscription, usage-based hosted service, purchased runner, or external deployment. No command in the approved workflow provisions billable infrastructure.

## Why the previous cloud design is deferred

Cloud Run, Neon, and GCS require account setup and may lead to billed usage or require billing details. The earlier design is therefore no longer approved for implementation. The seven related infrastructure templates are excluded from the V3.5 Update 2 release and must not be provisioned under this constraint. No Google Cloud, Neon, or other external account is to be created.

## Approved local FastAPI architecture

The live Vercel deployment, dashboard settings, and model are unchanged. The local `vercel-app/vercel.json` manifest is modified to add `_fastapi_proxy.py` to the Python function `includeFiles` glob because the Vercel API handlers import that module. Vercel's Python runtime includes reachable files by default, so the explicit entry may be redundant; it documents the dependency and requests inclusion. No Vercel build was run to establish whether it is necessary. This is a repository deployment-manifest change, not a live Vercel setting change. Per the owner's dashboard review, Production is `main`, `v2-final-development` is Preview, and no project environment variables are configured, including either FastAPI proxy variable. Local integration runs the built Next.js app alongside:

1. FastAPI on loopback with `CRAM_REQUIRE_AUTH=true` and a synthetic test-only bearer token.
2. The existing Python Vercel handlers on loopback. Their server-side helper forwards same-origin requests to FastAPI and attaches the token from the handler process environment.
3. A local support proxy so the browser sees the same origin for Next.js pages and API requests.

The browser does not receive or send the FastAPI token. The added Playwright case asserts this. Test data is synthetic. Auth failures, malformed inputs, body limits, timeout, and upstream-unavailable behavior are covered by local tests. This proves local request wiring only; it does not prove cloud hosting, public network security, or cloud reliability.

The CI Docker image publishes its test port on loopback. `compose.yaml` also binds to `127.0.0.1:8000` and requires `CRAM_API_TOKEN`. Standalone FastAPI development should remain loopback-bound and authenticated when exposed beyond a developer-only process.

## Approved local MLflow architecture

MLflow runs on loopback with SQLite metadata and a local filesystem artifact root. The isolated verifier starts its own temporary local tracking server and tests experiment/run creation, params, metrics, artifact upload/download, model registration/version lookup, and a candidate alias. It then stops the server gracefully and deletes the temporary directory. A developer may separately run a persistent local server under `.local/mlflow/`; never place customer uploads, secrets, or unauthorized datasets there.

Local MLflow has no authentication configured in this design, so it must remain bound to `127.0.0.1`. An invalid-token test does not apply unless local authentication is separately configured. No MLflow alias changes the deployed Vercel model.

## Docker and GitHub Actions

The workstation lacks Docker. The workflow builds and runs the actual API image on `ubuntu-latest`, checking non-root user, environment, health, authentication, prediction, explanation, batch, validation, and shutdown. It also runs the isolated local MLflow verifier. These checks must pass on the exact published release commit; the prior successful base-commit run built the image but did not execute its container smoke test or MLflow job.

The repository is publicly visible. GitHub's current documentation says standard hosted runners are free and unlimited for public repositories. The workflow uses those standard runners, not larger runners. The earlier Actions run for base commit `2959266` only built the image; it did not run the current smoke checks or MLflow verifier. The release handoff records the results for the exact published commit.

## What is verified and what remains

Verified locally: **140 Python tests**, **24 backend tests**, **26 Vitest tests**, TypeScript, Next production build, and three clean **15/15 Windows Playwright runs** through the authenticated local FastAPI proxy using deterministic synthetic sample rows (24.6, 26.9, and 23.1 seconds). The latest E2E run exited 0 and gracefully stopped FastAPI, handler adapters, Next.js, and the browser proxy. MLflow 3.18.0 local server verification passed for experiment/run logging, params/metrics, artifact retrieval, model registration/version lookup, candidate alias, graceful shutdown, and isolated temp data cleanup. `pip check`, YAML and Compose structural validation, Python compilation, Docker context static checks, model Git-diff checks, and `git diff --check` passed. The production build passed on retry after a transient Windows `EPERM`; Docker CLI validation and image build/run remain unavailable because Docker is not installed.

The current-tree Docker and Ubuntu CI results remain pending until Actions passes on the exact release commit; the local workstation has no Docker runtime. Dataset rights remain unresolved; no training ran and the champion remains unchanged. A push to `v2-final-development` triggers a Vercel Preview; Production remains on `main`. Vercel settings and environment variables were not changed.

Intentionally unavailable: hosted FastAPI, hosted MLflow, PostgreSQL, cloud artifact storage, deployed staging integration, and cloud production-style reliability testing.

## If the financial constraint changes

Pause and obtain explicit approval for a new cost/security architecture review. Identify the account owner, recurring and variable costs, billing controls, data region/retention, authentication boundary, secrets, backups, service quotas, and rollback. Confirm whether billing information is required before account creation. Do not activate a trial or resource automatically. The archived templates are historical starting material only and require review before any use.

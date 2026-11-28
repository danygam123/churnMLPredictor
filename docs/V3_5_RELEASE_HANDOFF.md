# C.R.A.M. V3.5 Release Handoff

**Approved mode:** strict $0 local engineering milestone.

**Production:** live Vercel deployment, dashboard settings, and champion model unchanged. The local `vercel-app/vercel.json` manifest has a packaging change described below.

**Date:** 2026-11-28

## Zero-cost decision

Cloud Run, Neon, and GCS are deferred. No payment method, billing account, trial, paid subscription, external account, cloud resource, or Production deployment may be used. The seven deferred infrastructure templates are excluded from V3.5 Update 2.

Approved architecture and rationale: [zero-cost architecture](V3_5_ZERO_COST_ARCHITECTURE.md). Local steps: [setup](V3_5_INFRASTRUCTURE_SETUP.md).

## Vercel configuration boundary

No live Vercel setting or deployment was changed. The owner verified Production branch `main`, Preview branch `v2-final-development`, and that the project has no environment variables; `CRAM_FASTAPI_UPSTREAM_URL` and `CRAM_FASTAPI_TOKEN` are absent. Pushes to the target branch create Preview deployments, and an existing Preview was observed. Pull Request Preview behavior was not independently tested. The local `vercel-app/vercel.json` manifest adds `_fastapi_proxy.py` to the Python function `includeFiles` glob because the API handlers import that shared helper. Vercel's Python runtime includes reachable project files by default, so this explicit entry may be redundant. No Vercel build was run to prove it is required.

The GitHub Actions workflow itself has no deploy step. The owner-confirmed Vercel Git integration uses `main` for Production and `v2-final-development` for Preview. The authorized branch push may generate a new Preview deployment. No merge to `main` or Preview promotion is in scope.

## Verified before this revision

- Python 140 passed, Vitest 26 passed, TypeScript and production Next build passed after the zero-cost changes.
- The revised 15-journey Windows suite now runs through authenticated local FastAPI with deterministic synthetic sample rows; it passed twice (24.6 and 26.9 seconds) with exit 0 and all four owned services stopped gracefully.
- Local MLflow 3.18.0 smoke passed: experiment, params/metrics, artifact download, model registration/version, candidate alias, graceful shutdown, and temp data removal.
- YAML syntax, `pip check`, Python compilation, and `git diff --check` passed.
- Dataset files and hashes are recorded; license/usage rights remain unverified, so no retraining ran and the champion remains unchanged.

Existing Playwright assertions were preserved and the new integration assertion was added.

## Current zero-cost revision status

Final local regression on 2026-11-28: Python **140 passed** (5,562 dependency/runtime warnings); backend **24 passed** (330 warnings); Vitest **26 passed**; TypeScript passed; Next.js production build passed on retry after one transient Windows `EPERM` while creating a prerender directory; the FastAPI-backed Playwright suite passed **15/15 in 23.1 seconds** and exited 0 after stopping all four owned processes. Local MLflow 3.18.0 verification passed and removed its isolated test store. `pip check`, Python compilation, Compose/workflow YAML parsing plus structural assertions, Docker context inclusion/exclusion checks, model Git-diff checks, and `git diff --check` passed. Docker/Compose CLI validation and image execution remain unavailable because Docker is not installed.

- Local authenticated FastAPI E2E mode and auth/timeout/unavailable tests: **verified**, 15/15 twice on Windows using synthetic test data.
- Local MLflow tracking-server verifier: **verified** with MLflow 3.18.0; isolated test directory removed after clean server shutdown.
- Docker CI job: the current workflow builds and runs the API image with container smoke tests; its release result will be recorded after Actions completes on the exact published commit. The earlier base-commit run only built the image and did not execute the smoke checks or local MLflow job.
- Compose now binds to loopback and requires a token; Docker build exclusions now cover local MLflow/database/data/cache, repository docs/data/scripts/tests, agent settings, and generated browser artifacts while preserving runtime files.
- GitHub Actions now references Node 24-compatible v7 action releases to address the deprecation warnings seen on the older base-commit run. Current-tree execution is still pending.
- Repository visibility: public. Standard `ubuntu-latest` GitHub-hosted runners are free and unlimited for public repositories under current GitHub policy. The account-specific usage dashboard could not be inspected (`gh` CLI/auth unavailable). Public Actions history includes a successful base-commit run, not this working-tree revision.
- Windows Playwright teardown: **verified** twice with the revised FastAPI integration suite.
- Live Production deployment and Vercel settings: unchanged. The owner verified Production branch `main`, Preview branch `v2-final-development`, no project environment variables, and absence of both FastAPI proxy variables. The repository's `vercel.json` manifest is modified locally as described above.

## Release verification

The current-tree Docker and GitHub Actions results must pass on the exact published release commit. The authorized push to `v2-final-development` may generate a Preview deployment; verify it remains separate from Production. Do not enable a paid runner, overage billing, or any payment method. The final handoff records the exact commit, workflow results, Docker smoke results, and Preview verification.

## Deferred by design

Hosted FastAPI, hosted MLflow, PostgreSQL, cloud artifact storage, deployed staging integration, cloud IAM, and cloud production-style reliability testing remain unavailable under the current $0 constraint. Future deployment requires a changed financial constraint and a separately approved architecture.

## Dataset gate

Do not retrain until written or published terms for the exact source support download/reuse, modification, model training, and intended model use. Source lineage and hashes do not establish those rights. Preserve the production champion unless a reproducible candidate later demonstrates sufficient improvement.

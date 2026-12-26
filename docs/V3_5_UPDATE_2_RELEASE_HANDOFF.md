# C.R.A.M. V3.5 Update 2 Release Handoff

> Historical handoff for commit `0c060ba` on 2026-11-28. Current V3.5 closeout status and later CI/rights evidence are recorded in `V3_5_RELEASE_HANDOFF.md`, `V3_5_PROGRESS.md`, and `V3_5_TEST_REPORT.md`.

**Release commit:** `0c060ba6899af0039d982757319e8b695f04861e`

**Branch:** `v2-final-development`

**Commit message:** `Release C.R.A.M. V3.5 Update 2`

**Release date:** 2026-11-28

## GitHub Actions

The exact release commit completed GitHub Actions run [46186054969](https://github.com/danygam123/churnMLPredictor/actions/runs/46186054969) with overall conclusion **success**. The job records show:

| Job | Result | Evidence |
|---|---|---|
| `python` | Passed | Full root Python suite and dependency check. |
| `frontend` | Passed | `npm ci`, Vitest, TypeScript, and production build. |
| `backend-and-container` | Passed | Backend tests, actual `docker build -f vercel-app/Dockerfile`, and **Smoke-test the built container**. The smoke step checked non-root execution, `PORT`, auth configuration, health, unauthenticated rejection, prediction, explanation, batch prediction, invalid input redaction, and clean container shutdown/removal. |
| `local-mlflow` | Passed | Installed the MLflow dependencies, checked dependencies, and ran `scripts/verify_local_mlflow.py`. |
| `browser-integration` | Passed | Clean dependency install, Chromium, Next production build, and Playwright E2E suite. |

GitHub's repository record identifies standard `ubuntu-latest` hosted runners. The repository is public; no larger runner, paid service, image registry, or external infrastructure was added. The workflow has read-only repository contents permission and has no deploy job.

## Vercel Preview

Owner-supplied project findings: `main` is the Production branch; pushes to `v2-final-development` produce Preview deployments; there are no project environment variables, including `CRAM_FASTAPI_UPSTREAM_URL` and `CRAM_FASTAPI_TOKEN`. Pull Request Preview behavior has not been independently tested. No dashboard, environment, or Production setting was changed.

For the release SHA, GitHub's Vercel commit status changed to **success** with description “Deployment has completed.” The Vercel Preview feedback check identifies this Preview hostname:

`https://churn-ml-predictor-git-v2-fin-23d28c-dannygam220-2268s-projects.vercel.app`

Direct HTTP verification returned **200** for `/`, confirming the Preview serves the application HTML. Requests to `/api/score` and `/api/explain` returned **401 Protected deployment** from Vercel Authentication. Therefore live API predictions and explanations could not be verified anonymously. No authorized Vercel MCP connection or deployment bypass credential was available, and no account access was attempted. An authorized user must complete function-level Preview checks while signed in through Vercel's approved access path.

This push did not merge to `main` and did not promote or deploy to Production.

## Local regression and infrastructure boundary

On the Windows working tree immediately before publication:

- Python: **140 passed**; FastAPI backend: **24 passed**.
- Vitest: **26 passed**; TypeScript passed; Next.js production build passed on retry after a transient Windows `EPERM`.
- Playwright: **15/15 passed** and exited 0 after all four owned test services reported clean shutdown.
- MLflow 3.18.0 local verification passed, including experiment/run logging, artifact transfer, model registry/version and candidate alias; its isolated temporary store was removed.
- `pip check`, Python compilation, Compose/workflow YAML structure, Docker context exclusion checks, champion artifact/metadata Git comparisons, credential signature scan, and staged diff whitespace check passed.
- Docker was unavailable locally. The actual image build and container runtime smoke were verified by GitHub Actions on the release commit as described above.

The local FastAPI integration and local MLflow are development/test facilities. No hosted FastAPI, hosted MLflow, PostgreSQL, cloud artifact store, or deployed staging backend was provisioned. The strict $0 boundary remains in effect.

## Dataset and model

Dataset lineage and integrity were recorded, but licensing/usage rights for the available raw churn data remain unresolved. No retraining or candidate-model promotion took place. The production champion model and metadata remain byte-for-byte unchanged from the release base.

## Included and excluded files

The release commit contains 47 reviewed paths across the application, authenticated local backend integration, tests, CI, verification scripts, and V3.5 documentation. It excludes all seven templates under `infra/deferred/`, raw customer datasets, ignored local MLflow stores/databases, local secrets, and model files. No unintended files or artifacts were staged.

## Remaining manual check

Sign in through the owner's authorized Vercel Preview access path and verify prediction and explanation responses on the Preview above. Keep the release branch on Preview; do not merge it to `main` or promote it to Production without separate authorization.

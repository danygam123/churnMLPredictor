# C.R.A.M. V3.5 Deployment Guide

## Production boundary

The existing Vercel deployment remains the production application. The Vercel project root is vercel-app, with the Next.js frontend and same-origin Python functions. This closeout work does not require a separate FastAPI host, database, or hosted MLflow service.

Do not change Vercel Production settings or promote a Preview deployment as part of this work. Production promotion requires the user's separate approval.

## Branch and Preview review

The release branch is v2-final-development and the Production branch is main. GitHub Actions validates code and the API container; it does not deploy. Vercel's Git integration creates Preview deployments for branch updates.

For the latest Preview associated with the release branch:

1. Open the Preview URL reported by the Vercel status for the exact pushed commit.
2. Confirm the page loads and the deployed commit matches the release branch head.
3. Run synthetic-only health, model metadata, single-score, explanation, and one-row CSV checks.
4. If Vercel Deployment Protection returns 401, use the account's authorized Vercel access path. Do not add a bypass token to source, browser-visible configuration, or CI.
5. Record the exact URL, commit, route results, and any remaining access blocker in the release handoff.

On 2026-12-27 the [Preview URL reported by the latest Vercel check](https://churn-ml-predictor-git-v2-fin-23d28c-dannygam220-2268s-projects.vercel.app/) loaded without sign-in. Anonymous `GET /api/health` returned `{"status":"ready","model_loaded":true,"model":"HistGradientBoosting (Default)"}`; `GET /api/models` returned the served model metadata; and one synthetic Quick Form submission returned a score. No protection setting or access control was changed. The earlier login/401 observation was from a prior check and is not current for this Preview URL. Repeat these checks against the exact final Preview URL after any new branch push; do not infer Preview results from the Vercel deployment status alone.

## Local setup and checks

From the repository root:

- Install the root, FastAPI backend, and MLflow verification requirements.
- Run the read-only dataset integrity check with python scripts/verify_dataset_provenance.py. It makes no network requests and does not train.
- From vercel-app, run the existing Vitest, type-check, production build, and Playwright E2E commands.
- Run python scripts/verify_local_mlflow.py for isolated synthetic MLflow tracking and registry checks.
- Use standard GitHub Actions to verify the container build and runtime smoke checks.

The local FastAPI service must bind to loopback and require authentication. The browser must not receive the FastAPI token. Do not put secrets in .env.example or NEXT_PUBLIC variables.

## Dataset and training gate

The dataset source and license are not cleared. Both train_model.py and vercel-app/ml/train.py fail before downloading/reading data or writing model artifacts while the rights flag is false. Keep that guard in place until the rights holder and intended training/model distribution rights are established and recorded in the provenance report.

## Optional hosted MLflow

Do not provision hosted MLflow for V3.5 closeout. If a hosted option is considered later, verify the current $0 plan and no-payment-method requirement, use an authorized account, and test only synthetic data before sending any project-derived artifact.

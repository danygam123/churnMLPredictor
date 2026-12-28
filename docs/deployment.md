# Deployment

## Canonical production application

The existing Vercel project remains the production application. Its project root is vercel-app, with the Next.js frontend and same-origin Python functions. Production settings, traffic, and the champion model are outside this V3.5 release branch's deployment scope.

The FastAPI app is a local and CI integration adapter. It is not deployed as a separate production API. The product has no customer database or persistent upload/prediction records; PostgreSQL is outside V3.5 scope. Local MLflow remains available for development and CI. Hosted MLflow is optional only if its plan is verified as $0 with no payment method and authorized account access.

## Branch and Preview path

The release branch is v2-final-development; main is the Production branch. GitHub Actions validates the code and container but does not deploy. Vercel Git integration creates Preview deployments for branch changes.

The Preview URL reported by the latest Vercel check was opened anonymously on 2026-12-27. The app loaded; `GET /api/health` returned JSON with `status: ready` and `model_loaded: true`; `GET /api/models` returned the served HistGradientBoosting model and its artifact hash; and the Quick Form completed one synthetic score request. No Vercel login or protection bypass was used, and no access setting changed. These are Preview smoke checks only; they do not change or verify Production. Do not merge or promote without explicit approval.

## Local integration and verification

Use [V3_5_INFRASTRUCTURE_SETUP.md](V3_5_INFRASTRUCTURE_SETUP.md) for authenticated loopback FastAPI, Next.js, Playwright, and local MLflow setup. Run [scripts/verify_dataset_provenance.py](../scripts/verify_dataset_provenance.py) to check the local research files without downloading or training.

Both training entry points are guarded because dataset and model-use rights are unresolved. No new model artifact should be generated or uploaded while this gate remains blocked.

## Cost and environment

No new billing, paid service, trial, or cloud database is required. The Vercel project remains the existing service. Keep secrets server-side and local-only values out of browser variables. The variables in .env.example are optional development settings; hosted MLflow is not required for V3.5 closeout.

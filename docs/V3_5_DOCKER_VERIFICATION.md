# V3.5 Docker Verification

## Repository and runner eligibility

The GitHub repository `danygam123/churnMLPredictor` is currently public. The CI workflow uses standard `ubuntu-latest` hosted runners, not larger runners. GitHub's current billing documentation says standard hosted runners are free and unlimited for public repositories. The latest visible run succeeded on base commit `2959266`, but that workflow snapshot only built the Docker image; it did not run the current container smoke checks or local MLflow job. The local `gh` CLI is unavailable, so account-specific usage settings could not be inspected.

References: [repository](https://github.com/danygam123/churnMLPredictor), [Actions page](https://github.com/danygam123/churnMLPredictor/actions), [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage), [runner types](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).

## Workflow coverage

The `backend-and-container` job builds the actual `vercel-app/Dockerfile`, starts the image on loopback, and checks:

1. The container runs as UID/GID `10001:10001`, not root.
2. The image exposes the expected `PORT` and requires application authentication.
3. Health becomes ready.
4. Requests without the token are rejected; authenticated single prediction succeeds.
5. Explanation and batch scoring succeed.
6. Invalid fields are rejected without echoing the synthetic marker.
7. The job explicitly stops the container, verifies Docker reports `exited`, and removes it; an exit trap also attempts cleanup if an earlier check fails.

No image is pushed to a registry. The former hosted-MLflow Docker build has been removed from CI; MLflow is now checked as a local service in its own job.

Local Docker hardening: Compose binds FastAPI to `127.0.0.1:8000` and requires `CRAM_API_TOKEN`. The root `.dockerignore` excludes repository datasets, docs, scripts, source test trees, MLflow stores, SQLite databases, Python/pytest caches, generated builds, browser/test artifacts, dependency folders, local agent configuration, and environment files from the build context. The Dockerfile still copies the required `vercel-app/` runtime, API, model, static sample, and dependency files. Docker image build/runtime verification remains pending until the current workflow runs.

## Current result and required action

**At the pre-publication audit, current-tree Docker build/run was NOT YET VERIFIED.** Docker is not installed locally. This record is superseded by the exact release-commit evidence added after GitHub Actions executes. The remote repository is public, so standard Linux runner use is free under GitHub's published policy; no paid runner or overage setting is required for these jobs.

The workflow runs on pushes to `v2-final-development`/`main` and on pull requests; it also has `workflow_dispatch`. The owner confirms `main` is the Vercel Production branch and `v2-final-development` is a Preview branch where pushes have produced Preview deployments. The owner also reports no project environment variables, including both FastAPI proxy variables. Pull Request Preview behavior was not independently tested. Do not enable paid runners, add a payment method, or turn on overage billing. Treat Docker as verified only after the exact release commit's backend-and-container job passes.

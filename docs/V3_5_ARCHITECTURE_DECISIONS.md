# C.R.A.M. V3.5 Architecture Decisions

**Approved architecture:** local-only staging with a strict $0 infrastructure and account-spend limit.

**Date:** 2026-11-28

## Decisions

| Area | Decision | Verification boundary |
|---|---|---|
 | Production | Do not change the live Vercel deployment, dashboard settings, environment variables, or champion model. | The owner reports Production branch `main`, Preview branch `v2-final-development`, and no project environment variables; the two FastAPI proxy variables are absent. No live production changes were made. The local `vercel-app/vercel.json` manifest explicitly requests `_fastapi_proxy.py` via `includeFiles`; handlers import it, and Vercel's Python runtime includes reachable files by default, so the explicit entry may be redundant. No Vercel build verified necessity. |
| FastAPI | Run the existing authenticated FastAPI adapter on `127.0.0.1:8000`. | The local E2E wrapper starts it with a synthetic test-only bearer token. It is not publicly reachable or deployed. |
| Frontend integration | Run the built Next.js app locally. Its same-origin requests pass through the existing Vercel Python handlers, which use `_fastapi_proxy.py` to forward to local FastAPI. | The auth token is only in local server processes. It is not a `NEXT_PUBLIC_*` value or a browser request header. |
| MLflow | Run MLflow 3.18.0 locally with SQLite metadata and a local filesystem artifact directory. | The verification script launches an isolated local server, tests tracking and registry behavior, shuts it down, and removes its temporary data. A developer may separately keep a persistent local data directory. |
| Model registry | Test model registration, version retrieval, and the `candidate` alias locally. | Aliases are local metadata; they do not modify the production artifact or deploy a model. |
| Container validation | Use the existing GitHub Actions workflow on standard `ubuntu-latest` runners to build and run the actual API Docker image. | The repository is publicly visible; GitHub documents standard hosted runners for public repositories as free and unlimited. The current working-tree workflow has not run remotely; the successful base-commit run only built the image. |
| Data | Keep the existing champion; do not retrain until the exact source license/permission supports the intended training and model use. | Hashes and source lineage are recorded separately; they do not establish usage rights. |

## Local request path

```text
Playwright browser -> local same-origin support proxy -> Next.js UI
 -> local Vercel Python handler -> authenticated server-side proxy -> FastAPI :8000
FastAPI -> shared C.R.A.M. engine -> unchanged champion artifact
Training/verification process -> local MLflow server -> SQLite + local filesystem artifacts
```

The E2E harness uses synthetic data and a hard-coded, non-production test token solely between local test processes. It asserts that browser-originated requests do not include an Authorization header. Production code remains configured for the same-origin Vercel functions when no upstream is set. `includeFiles` in `vercel.json` explicitly requests the imported proxy module; Vercel's Python runtime includes reachable files by default, so the explicit entry may be redundant. No Vercel build verified whether it is necessary. The source handler only proxies if `CRAM_FASTAPI_UPSTREAM_URL` is set. The owner reports that no project environment variables are configured and both FastAPI proxy variables are absent.

Vercel Git integration has been confirmed by the owner to use `main` for Production and `v2-final-development` for Preview. Pushes to the target branch create Preview deployments; PR behavior has not been independently tested. This release does not merge to `main` or promote Preview to Production.

## Deferred capabilities

Hosted FastAPI, hosted MLflow, cloud PostgreSQL, cloud artifact storage, deployed staging integration, and cloud-based production-style reliability testing are intentionally deferred. The seven Cloud Run and hosted-MLflow templates from the earlier proposal are excluded from the V3.5 Update 2 release and are not approved deployment steps under the current financial constraint.

Reconsider external deployment only if the user changes the strict financial constraint, authorizes a separate cost/security review, and approves any necessary accounts or billing. No trial, payment method, billing account, or paid service may be used under this decision.

## References

- [GitHub Actions billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [GitHub hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
- [MLflow tracking server](https://mlflow.org/docs/latest/tracking/server/) and [tracking/model registry](https://mlflow.org/docs/latest/tracking)

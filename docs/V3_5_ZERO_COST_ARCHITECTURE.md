# C.R.A.M. V3.5 Zero-Cost Architecture

**Updated:** 2026-12-26 UTC

## Financial boundary

V3.5 adds no infrastructure spend and no billing, payment method, paid trial, or paid external service. The existing Vercel project is already the canonical production application; this work does not create or change a Production deployment.

## Production architecture

The product remains the existing Next.js application in vercel-app with same-origin Python serverless functions on Vercel. The bundled champion artifact is preserved. Requests are stateless with respect to customer data; uploads and resulting predictions remain in browser session memory.

```mermaid
flowchart LR
  Browser[Browser] --> Next[Existing Next.js app on Vercel]
  Next --> Functions[Same-origin Vercel Python functions]
  Functions --> Engine[Shared C.R.A.M. engine]
  Engine --> Champion[Preserved champion artifact]
```

No change to the Vercel Production branch, settings, environment, traffic, or model is part of this V3.5 closeout. The separate FastAPI app is not a production service.

## Local and CI integration

Authenticated FastAPI runs on loopback for local development, Docker checks, and Playwright integration. The local server-side Vercel-handler adapter supplies a synthetic bearer token; the browser does not receive it. Test inputs are synthetic.

Local MLflow uses SQLite metadata and local filesystem artifacts. The isolated verifier runs synthetic tracking, artifact, registry, and alias checks and cleans up its temporary data. Hosted MLflow is optional only after checking that the selected plan is $0, requires no payment method, and is available through authorized account access. No hosted service is needed for V3.5 completion.

The public GitHub repository's standard ubuntu-latest Actions workflow verifies Python, frontend, API/container, local MLflow, and browser integration. It has no deploy or image-publish step.

## Data and model controls

The raw dataset remains local and untracked. The provenance verifier checks recorded hashes, exact schema, counts, missingness, duplicates, target balance, metadata and serving feature definitions, and the known one-cent charge difference. It does not establish dataset rights.

The project owner identifies the Mendeley v1 CSV as the historical original C.R.A.M. source, and the local file hash matches Mendeley's published hash. The separate current 3,333-row champion files have different hashes and schema; the Kaggle listing associated with those files reports license Unknown, with current model-use rights unresolved. The Mendeley file displays CC BY 4.0, but privacy and underlying-rights questions remain. Both training entry points stop before download/read-for-training or artifact writes. No retraining or derived-model upload is allowed while the applicable gates remain blocked. The current production champion is preserved.

## Scope exclusions

PostgreSQL, customer persistence, an external FastAPI host, cloud artifact storage, and a deployed staging stack are outside V3.5. The seven historical templates in infra/deferred remain untouched and are not approved deployment steps.

## Sources

- [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)
- [GitHub Actions billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [DagsHub pricing](https://dagshub.com/pricing) and [MLflow integration](https://dagshub.com/docs/integration_guide/mlflow_tracking/)
- [Kaggle dataset metadata](https://www.kaggle.com/api/v1/datasets/view/becksddf/churn-in-telecoms-dataset)

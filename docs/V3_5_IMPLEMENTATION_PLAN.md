# C.R.A.M. V3.5 Closeout Implementation Plan

**Updated:** 2026-12-27 UTC

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6 on v2-final-development.

**Cost limit:** $0 new infrastructure spend. No payment method, billing, paid trial, or paid service.

## Product and production boundary

Keep the existing Next.js frontend and same-origin Python serverless functions on Vercel as the production architecture. Keep the current champion model. Do not create a separate production FastAPI service or customer database. PostgreSQL is outside V3.5 scope.

## Completed

1. Reviewed the current branch against main and inspected the engineering changes. Preserved the untracked infra directory.
2. Kept authenticated FastAPI as a local and CI integration adapter. Browser tests use synthetic data and a server-side local token.
3. Verified local MLflow synthetic tracking and Docker runtime smoke checks.
4. Fixed available dependency advisories. LightGBM 4.7.0 is optional and separated from default requirements because its advisory has no listed fix. Pillow remains a local Matplotlib dependency with no listed fix; neither package is in the Vercel runtime manifest.
5. Investigated dataset lineage and rights. The project owner identifies Mendeley v1 as the historical original C.R.A.M. dataset; the supplied file's local hash matches the published checksum. Documented its schema and quality findings, CC BY 4.0 attribution, privacy and underlying-rights questions, and incompatibility with the current 3,333-row champion files. The current files' associated Kaggle listing still reports Unknown. The local verifier and both training guards remain in place.
6. Updated the README, model card, historical evaluation notice, architecture, deployment, release, and test docs while keeping production model files unchanged.
7. Committed and pushed the closeout changes to v2-final-development. GitHub Actions run 52007727961 passed all five jobs on the exact commit.

## Preview and PR status

The Vercel Preview URL reported by the latest branch check loaded anonymously on 2026-12-27. `/api/health`, `/api/models`, and one synthetic Quick Form score request succeeded. No Vercel access-control settings were changed. Repeat the smoke on the exact source commit's Preview before release review.

PR #1, [C.R.A.M. V3.5 closeout: provenance gates and release checks](https://github.com/danygam123/churnMLPredictor/pull/1), is open from v2-final-development to main and remains unmerged. Provenance commit `7e64bace9db64c013ac4e766b26be2edd6041b0a` passed both five-job CI runs, and its Preview deployment is Ready with the health/model/synthetic-score smoke passed. Keep the PR unmerged; Production promotion is a separate approval.

## Dataset and model gate

The Mendeley v1 source is identified as the original historical C.R.A.M. dataset by project-owner confirmation, and the attached CSV matches its published bytes by SHA-256. That finding does not trace the current 3,333-row champion files to Mendeley; their hashes/schema differ and no reproducible split or transformation chain is recorded. The Mendeley CC BY 4.0 display does not resolve possible personal-data and underlying-rights concerns in its business/CRM identifiers, name, and location fields. The Kaggle `Unknown` finding remains applicable to the separate current champion files. Keep these scopes distinct in V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md.

Do not retrain, download via the historical training CLI, upload/register a new model artifact, or change the production champion while rights remain unresolved. Revisit this gate only with authoritative permission covering the intended use and trained-weight distribution.

## Hosted MLflow

Use local MLflow for V3.5. A hosted service is optional only if the exact plan is verified as $0 and requires no payment method, the user's account is authorized, and artifact rights are established. No hosted service is needed for release closeout.

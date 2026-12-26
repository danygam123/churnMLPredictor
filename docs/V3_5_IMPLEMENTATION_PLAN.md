# C.R.A.M. V3.5 Closeout Implementation Plan

**Updated:** 2026-12-26 UTC

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6 on v2-final-development.

**Cost limit:** $0 new infrastructure spend. No payment method, billing, paid trial, or paid service.

## Product and production boundary

Keep the existing Next.js frontend and same-origin Python serverless functions on Vercel as the production architecture. Keep the current champion model. Do not create a separate production FastAPI service or customer database. PostgreSQL is outside V3.5 scope.

## Completed

1. Reviewed the current branch against main and inspected the engineering changes. Preserved the untracked infra directory.
2. Kept authenticated FastAPI as a local and CI integration adapter. Browser tests use synthetic data and a server-side local token.
3. Verified local MLflow synthetic tracking and Docker runtime smoke checks.
4. Fixed available dependency advisories. LightGBM 4.7.0 is optional and separated from default requirements because its advisory has no listed fix. Pillow remains a local Matplotlib dependency with no listed fix; neither package is in the Vercel runtime manifest.
5. Investigated dataset lineage and rights. Kaggle reports Unknown. Added a read-only local verifier and guarded both training entry points so download/training and artifact writes stop while rights remain unresolved.
6. Updated the README, model card, historical evaluation notice, architecture, deployment, release, and test docs while keeping production model files unchanged.
7. Committed and pushed the closeout changes to v2-final-development. GitHub Actions run 52007727961 passed all five jobs on the exact commit.

## Preview and PR status

Vercel reports the d1d24be Preview deployment complete. Anonymous requests were intercepted by Deployment Protection: GET / showed the Vercel Login page; GET /api/health and /api/models returned login HTML; a synthetic POST /api/score returned 401. Function-level Preview behavior remains unverified without an authorized Vercel session.

No pull request is open. Prepare a PR from v2-final-development to main with exact CI and Preview findings. Keep it unmerged; Production promotion is a separate approval.

## Dataset and model gate

The Kaggle record reports licenseName Unknown. Historical Google Drive IDs and similarly named BigML links do not establish uploader authority, byte identity, or rights. Keep source identification, hashes, schema/quality checks, lineage evidence, limitations, and the rights blocker in V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md.

Do not retrain, download via the historical training CLI, upload/register a new model artifact, or change the production champion while rights remain unresolved. Revisit this gate only with authoritative permission covering the intended use and trained-weight distribution.

## Hosted MLflow

Use local MLflow for V3.5. A hosted service is optional only if the exact plan is verified as $0 and requires no payment method, the user's account is authorized, and artifact rights are established. No hosted service is needed for release closeout.

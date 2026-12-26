# C.R.A.M. V3.5 Closeout Implementation Plan

**Updated:** 2026-12-26 UTC

**Cost limit:** $0 new infrastructure spend. No payment method, billing, paid trial, or paid service.

## Product and production boundary

Keep the existing Next.js frontend and same-origin Python serverless functions on Vercel as the production architecture. Keep the current champion model. Do not create a separate production FastAPI service or customer database. PostgreSQL is outside V3.5 scope.

## Work already completed

1. Reviewed the current branch against origin/main and inspected the complete engineering changes. Preserved the untracked infra directory.
2. Added an authenticated FastAPI integration adapter for local and CI verification. The browser test uses synthetic data and a server-side local token.
3. Added local MLflow verification and Docker runtime smoke checks. The latest recorded GitHub Actions run passed all five jobs on its exact source revision.
4. Updated npm and available Python dependency fixes. Moved LightGBM 4.7.0 out of the default requirements and into an optional local benchmark file because no fixed release is listed for its advisory. Pillow remains a local Matplotlib dependency with no listed fix; neither package is in the Vercel runtime manifest.
5. Investigated dataset lineage and rights. Kaggle currently reports Unknown. Added a read-only local verifier and guarded both training entry points so training/download and artifact writes stop until rights are documented.
6. Updated the README, model card, historical evaluation notice, architecture decisions, and current release documentation while keeping the production model files unchanged.

## Required closeout steps

1. Run the current Python, frontend, type-check, build, Playwright, MLflow, dependency, and dataset checks. Record exact results and warnings in V3_5_TEST_REPORT.md.
2. Compare the full source diff against main and check that no production champion artifact/metadata, raw dataset, or infra/deferred file is staged or modified.
3. Commit only the reviewed V3.5 files to v2-final-development. Push the branch and confirm CI on the exact commit.
4. Read the Vercel status and inspect the exact Preview. Use only synthetic request bodies. If Deployment Protection blocks function checks, record that accurately; do not add a bypass secret to source or CI.
5. Prepare a pull request from v2-final-development to main, including CI and Preview findings. Keep it unmerged until the user reviews it. Do not promote Preview to Production.

## Dataset and model gate

The Kaggle record reports licenseName Unknown. The historical Google Drive IDs and similarly named BigML links do not establish uploader authority, byte identity, or rights. Keep source identification, hashes, schema/quality checks, lineage evidence, limitations, and the rights blocker in V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md.

Do not retrain, download via the historical training CLI, upload/register a new model artifact, or change the production champion while rights remain unresolved. Revisit this gate only with authoritative permission covering the intended use and trained-weight distribution.

## Hosted MLflow

Use local MLflow for V3.5. A hosted service is optional only if the exact plan is shown to be $0 and require no payment method, the user's account is authorized, and all data/artifact rights are established. No hosted service is needed to finish the release branch.

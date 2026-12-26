# C.R.A.M. V3.5 Release Handoff

**Status:** release candidate prepared on v2-final-development; not merged or promoted to Production.

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6 on v2-final-development.

## Production architecture and cost

The existing Vercel Next.js application and same-origin Python functions remain the canonical production path. No production setting, deployment, traffic, routing, or model was changed. FastAPI is a local/CI adapter. PostgreSQL and durable customer persistence are out of V3.5 scope. Local MLflow is verified and supported; hosted MLflow is optional only if the exact plan is $0 with no payment method and an authorized account is available. No hosted service or billing was provisioned.

## Dataset and model

The local provenance verifier passed hashes, byte lengths, schema, row counts, target balance, null/duplicate checks, serving feature metadata, and the known raw-to-serving charge discrepancy. Kaggle metadata for the candidate dataset reports Unknown; source identity and training/model distribution rights remain unresolved. The older root download/trainer and V2 trainer are both guarded. No remote data was downloaded, no model was retrained, and no derived artifact was written or uploaded. The existing production champion and metadata remain unchanged.

Full evidence and the limitations are in [V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md).

## Tests and security

The current worktree passed Python 140, FastAPI backend 24, Vitest 26, TypeScript, Next production build, dataset verification, local MLflow, compile, npm audit, and pip check. Details, warnings, and the advisory-service scan limitation are in [V3_5_TEST_REPORT.md](V3_5_TEST_REPORT.md).

GitHub Actions run [52007727961](https://github.com/danygam123/churnMLPredictor/actions/runs/52007727961) passed all five jobs on d1d24be: Python, frontend, backend/container, local MLflow, and browser integration. LightGBM 4.7.0 is separated into an optional local benchmark manifest because its advisory has no listed fix. Pillow 13.0.0 remains a local Matplotlib dependency and has a no-fix advisory. Neither is in Vercel runtime requirements.

## Preview and branch review

Vercel reports deployment completion for d1d24be. Anonymous GET / returned Vercel's Login page with HTTP 200. GET /api/health and /api/models returned Vercel Login HTML instead of API JSON, and a synthetic POST /api/score returned 401. Deployment Protection prevents function-level validation without an authorized Vercel access path. A status check alone is not sufficient.

At the last GitHub API check, no pull request was open. The branch is prepared for a PR from v2-final-development to main after exact-commit CI and Preview review. Do not merge or promote to Production without explicit approval.

## Preserved and excluded items

The V3.5 provenance report and verifier remain in the release scope. The production champion and its metadata are unchanged. The raw local CSVs are untracked. The shared untracked infra directory and all seven deferred templates remain untouched and excluded from staging.

# C.R.A.M. V3.5 Release Handoff

**Status:** release candidate prepared on v2-final-development; not merged or promoted to Production.

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6 on v2-final-development.

## Production architecture and cost

The existing Vercel Next.js application and same-origin Python functions remain the canonical production path. No production setting, deployment, traffic, routing, or model was changed. FastAPI is a local/CI adapter. PostgreSQL and durable customer persistence are out of V3.5 scope. Local MLflow is verified and supported; hosted MLflow is optional only if the exact plan is $0 with no payment method and an authorized account is available. No hosted service or billing was provisioned.

## Dataset and model

The local provenance verifier passed hashes, byte lengths, schema, row counts, target balance, null/duplicate checks, serving feature metadata, and the known raw-to-serving charge discrepancy for the current champion files. The project owner identifies Mendeley v1 as the historical original C.R.A.M. dataset; the supplied CSV hash matches its published hash, and its schema/quality review is recorded. Those 8,453-row business-customer data differ from the current 3,333-row champion files and are not connected by a reproducible split or transformation. The Kaggle listing associated with the current champion data still reports `Unknown`; its training/model-distribution rights remain unresolved. Mendeley displays CC BY 4.0, but its populated account-manager-name field and business/CRM/location identifiers leave privacy and underlying-rights questions open. Both training entry points remain guarded. No candidate model was retrained or uploaded, and the production champion and metadata remain unchanged.

Full evidence and the limitations are in [V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md).

## Tests and security

The current worktree passed Python 140, FastAPI backend 24, Vitest 26, TypeScript, Next production build, dataset verification, local MLflow, compile, npm audit, and pip check. Details, warnings, and the advisory-service scan limitation are in [V3_5_TEST_REPORT.md](V3_5_TEST_REPORT.md).

GitHub Actions push run [52157498005](https://github.com/danygam123/churnMLPredictor/actions/runs/52157498005) and PR run [52157502381](https://github.com/danygam123/churnMLPredictor/actions/runs/52157502381) both passed all five jobs on source commit `7e64bace9db64c013ac4e766b26be2edd6041b0a`: Python, frontend, backend/container, local MLflow, and browser integration. LightGBM 4.7.0 is separated into an optional local benchmark manifest because its advisory has no listed fix. Pillow 13.0.0 remains a local Matplotlib dependency and has a no-fix advisory. Neither is in Vercel runtime requirements.

## Preview and branch review

The Vercel deployment for source commit `7e64bace9db64c013ac4e766b26be2edd6041b0a` was marked Ready. The [Preview URL](https://churn-ml-predictor-git-v2-fin-23d28c-dannygam220-2268s-projects.vercel.app/) loaded through its normal public route. `/api/health` returned ready JSON, `/api/models` returned the served model metadata, and one synthetic Quick Form score returned 1.5%. No authentication bypass or access-control change was used. These checks do not change or verify Production.

PR #1, [C.R.A.M. V3.5 closeout: provenance gates and release checks](https://github.com/danygam123/churnMLPredictor/pull/1), is open from v2-final-development to main and remains unmerged. Recheck exact-source CI and Preview if a later runtime-code commit is made. Do not merge or promote to Production without explicit approval.

## Preserved and excluded items

The V3.5 provenance report and verifier remain in the release scope. The production champion and its metadata are unchanged. The raw local CSVs are untracked. The shared untracked infra directory and all seven deferred templates remain untouched and excluded from staging.

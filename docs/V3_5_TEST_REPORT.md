# C.R.A.M. V3.5 Test Report

- **Date:** 2026-12-27 UTC
- **Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6 on v2-final-development.
- **Environment:** Windows; Python 3.14.6 / pytest 9.2.0; Node.js 22.17.0 / npm 10.9.2; Next.js 16.4.6; Playwright 1.65.1.

## Current local worktree checks

| Check | Result | Evidence and limit |
| --- | --- | --- |
| Root Python suite | **PASS — 140 passed** | 5,562 warnings, mainly NumPy/joblib deprecations plus AnyIO/Starlette notices. |
| FastAPI backend suite | **PASS — 24 passed** | 330 dependency/runtime warnings. |
| Vitest | **PASS — 26 passed** | Vite emitted its planned native config-loader warning. |
| TypeScript | **PASS** | npm run typecheck. |
| Next production build | **PASS** | Build succeeded. Next.js warned about a package-lock above the repository root. |
| Dataset provenance verifier | **PASS** | Both recorded SHA-256 hashes, sizes, row counts, exact 20-column schema, null/duplicate counts, target balance, metadata/features, and known charge differences matched. No network or training was used. |
| Mendeley v1 file and content verification | **PASS with unresolved rights** | The local 543,753-byte file SHA-256 exactly matches the published hash. CSV audit found 8,453 rows, 14 columns, zero malformed rows, zero exact duplicate rows, target counts 7,904 No / 549 Yes, missingness recorded in provenance docs, and no negative subscriber counts. The record displays CC BY 4.0; privacy/underlying-rights questions remain open. |
| Training and download guards | **PASS** | python train_model.py --download and python -m ml.train both stopped at the rights gate before download, data loading, fit, or artifact writes. |
| Local MLflow | **PASS** | Synthetic experiment/run, params/metrics, local artifact retrieval, model registry/version, candidate alias, clean server shutdown, and temp cleanup. |
| Python compilation | **PASS** | Root trainer, dataset verifier, and V2 trainer compile. |
| Dependency consistency | **PASS** | pip check found no broken requirements. |
| npm audit | **PASS** | Zero known vulnerabilities. |
| Python advisory findings | **OPEN — two no-fix advisories in local-only dependencies** | pip-audit --local reports [Pillow 13.0.0 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). The optional requirements-training-lightgbm.txt scan reports [LightGBM 4.7.0 / CVE-2026-92786](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5) with no fix listed. LightGBM was removed from the local environment and default requirements; Pillow remains required transitively by local Matplotlib. Neither is in the Vercel runtime manifest. |
| Docker local build | **UNAVAILABLE** | Docker is not installed on this workstation. |
| Git diff whitespace check | **PASS** | git diff --check; only Git line-ending normalization notices were printed. |

## Exact-commit CI

GitHub Actions push run [52157498005](https://github.com/danygam123/churnMLPredictor/actions/runs/52157498005) and PR run [52157502381](https://github.com/danygam123/churnMLPredictor/actions/runs/52157502381) both completed successfully on source commit `7e64bace9db64c013ac4e766b26be2edd6041b0a`. Each run passed all five jobs: Python, frontend, backend/container, local MLflow, and browser integration. PR #1 remains open and unmerged.

## Preview and production boundary

The Vercel deployment associated with source commit `7e64bace9db64c013ac4e766b26be2edd6041b0a` was marked Ready. The [Preview URL](https://churn-ml-predictor-git-v2-fin-23d28c-dannygam220-2268s-projects.vercel.app/) opened through its normal public route without authentication. `GET /api/health` returned ready JSON with the HistGradientBoosting model loaded. `GET /api/models` returned the served model metadata and artifact hash. One default synthetic Quick Form request completed and returned a 1.5% estimate. No authentication bypass or access-control change was used. This verifies these Preview routes only and does not imply that Production was changed or tested.

The production application was previously smoke-checked using synthetic inputs: the UI, health, model metadata, score, explanation, and one-row CSV analysis returned HTTP 200. No Production settings, environment values, routing, or champion artifacts were changed in this closeout.

## Scope limits

- No new remote dataset bytes were downloaded in this audit; the user-supplied local Mendeley CSV was independently hashed and inspected without printing row values. No model was trained or uploaded.
- The project owner identifies the Mendeley file as the historical original C.R.A.M. source. The current 3,333-row champion files have different hashes/schema and no reproducible link to that source; the Kaggle listing associated with those current files reports Unknown.
- Mendeley v1 displays CC BY 4.0 and the local file hash matches. Its `KA_name` field is populated and PID/CRM/location fields exist; personal-data and underlying-rights questions remain open. It is not the current champion training file and is not compatible with its feature pipeline.
- No PostgreSQL/customer persistence or separate FastAPI hosting is part of V3.5.
- Hosted MLflow is optional and was not provisioned. Local MLflow is sufficient for the documented checks.
- A separate full Python requirements manifest audit was stopped while waiting on the external advisory service. The completed local and optional-package audits above show the current known findings.
- Repeat Preview health/model/synthetic-score checks if a later source commit changes runtime code.

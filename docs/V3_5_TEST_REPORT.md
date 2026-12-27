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
| Mendeley replacement metadata | **PARTIAL** | Version 1 lists one CSV, CC BY 4.0, 543,753 bytes, and published SHA-256 `36509d631e29a70e4a6e01c0deef42f47d35c112ea29d94b21b67b0a2e26c523`. File bytes were not obtained, so the hash and content were not independently verified. |
| Training and download guards | **PASS** | python train_model.py --download and python -m ml.train both stopped at the rights gate before download, data loading, fit, or artifact writes. |
| Local MLflow | **PASS** | Synthetic experiment/run, params/metrics, local artifact retrieval, model registry/version, candidate alias, clean server shutdown, and temp cleanup. |
| Python compilation | **PASS** | Root trainer, dataset verifier, and V2 trainer compile. |
| Dependency consistency | **PASS** | pip check found no broken requirements. |
| npm audit | **PASS** | Zero known vulnerabilities. |
| Python advisory findings | **OPEN — two no-fix advisories in local-only dependencies** | pip-audit --local reports [Pillow 13.0.0 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). The optional requirements-training-lightgbm.txt scan reports [LightGBM 4.7.0 / CVE-2026-92786](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5) with no fix listed. LightGBM was removed from the local environment and default requirements; Pillow remains required transitively by local Matplotlib. Neither is in the Vercel runtime manifest. |
| Docker local build | **UNAVAILABLE** | Docker is not installed on this workstation. |
| Git diff whitespace check | **PASS** | git diff --check; only Git line-ending normalization notices were printed. |

## Exact-commit CI

GitHub Actions run [52009305784](https://github.com/danygam123/churnMLPredictor/actions/runs/52009305784) completed successfully on documentation commit ace1e4e. All five jobs passed: Python, frontend, backend/container, local MLflow, and browser integration. The Vercel Preview Comments check also completed successfully with no unresolved feedback. Earlier code-closeout run [52007727961](https://github.com/danygam123/churnMLPredictor/actions/runs/52007727961) passed all five jobs on d1d24be. The current provenance/Preview documentation changes will trigger a new CI run before the pull request is opened.

## Preview and production boundary

On 2026-12-27 the Preview URL reported by the latest Vercel check loaded anonymously. `GET /api/health` returned ready JSON with the HistGradientBoosting model loaded. `GET /api/models` returned the served model metadata and artifact hash. One default synthetic Quick Form request completed and returned a 1.5% estimate. No authentication bypass or access-control change was used. This verifies these Preview routes only and does not imply that Production was changed or tested.

The production application was previously smoke-checked using synthetic inputs: the UI, health, model metadata, score, explanation, and one-row CSV analysis returned HTTP 200. No Production settings, environment values, routing, or champion artifacts were changed in this closeout.

## Scope limits

- No remote dataset bytes were downloaded, and no model was trained or uploaded. Mendeley record/file metadata were read; its published file hash has not been independently checked against downloaded bytes.
- The dataset's Kaggle license remains Unknown; upstream identity and intended-use rights are unresolved.
- The Mendeley v1 record lists one CSV and displays CC BY 4.0, but the file contents, actual schema, data quality, and privacy/underlying-rights questions remain unverified. It is documented as a replacement candidate, not the current dataset.
- No PostgreSQL/customer persistence or separate FastAPI hosting is part of V3.5.
- Hosted MLflow is optional and was not provisioned. Local MLflow is sufficient for the documented checks.
- A separate full Python requirements manifest audit was stopped while waiting on the external advisory service. The completed local and optional-package audits above show the current known findings.
- Repeat Preview health/model/synthetic-score checks against the exact final source commit before release review.

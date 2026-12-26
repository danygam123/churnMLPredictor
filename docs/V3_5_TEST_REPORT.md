# C.R.A.M. V3.5 Test Report

- **Date:** 2026-12-26 UTC
- **Source baseline:** closeout changes were made over v2-final-development source commit 039db38.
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
| Training and download guards | **PASS** | python train_model.py --download and python -m ml.train both stopped at the rights gate before download, data loading, fit, or artifact writes. |
| Local MLflow | **PASS** | Synthetic experiment/run, params/metrics, local artifact retrieval, model registry/version, candidate alias, clean server shutdown, and temp cleanup. |
| Python compilation | **PASS** | Root trainer, dataset verifier, and V2 trainer compile. |
| Dependency consistency | **PASS** | pip check found no broken requirements. |
| npm audit | **PASS** | Zero known vulnerabilities. |
| Python advisory findings | **OPEN — two no-fix advisories in local-only dependencies** | pip-audit --local reports [Pillow 13.0.0 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). The optional requirements-training-lightgbm.txt scan reports [LightGBM 4.7.0 / CVE-2026-92786](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5) with no fix listed. The LightGBM package was removed from the local environment and default requirements; Pillow remains required transitively by local Matplotlib. Neither is in the Vercel runtime manifest. |
| Docker local build | **UNAVAILABLE** | Docker is not installed on this workstation. |
| Git diff whitespace check | **PASS** | git diff --check; only Git line-ending normalization notices were printed. |

## Existing CI and browser evidence

GitHub Actions run [52001452126](https://github.com/danygam123/churnMLPredictor/actions/runs/52001452126) completed all five jobs successfully on source commit 039db38: Python, frontend, backend/container, local MLflow, and browser integration. The container job built and ran its synthetic smoke checks. This run predates the current closeout edits; rerun CI for the exact final commit before release review.

The prior local Playwright run passed 15/15 in 22.4 seconds after npm and Python dependency changes. Playwright was not rerun after the current Python guard/docs edits. The browser integration in the earlier CI run passed; exact final-commit browser evidence is pending.

## Preview and production boundary

The Vercel status for source commit 039db38 reported deployment completion. The previously documented Update 2 Preview returned HTTP 200 for the page, but /api/score and /api/explain returned 401 Protected deployment when called anonymously. No authorized Preview bypass was available in that check. Do not treat the status badge or page response as proof of protected function behavior.

The production application was previously smoke-checked using synthetic inputs: the UI, health, model metadata, score, explanation, and one-row CSV analysis returned HTTP 200. No Production settings, environment values, routing, or champion artifacts were changed in this closeout.

## Scope limits

- No remote dataset content was downloaded, and no model was trained or uploaded.
- The dataset's Kaggle license remains Unknown; upstream identity and intended-use rights are unresolved.
- No PostgreSQL/customer persistence or separate FastAPI hosting is part of V3.5.
- Hosted MLflow is optional and was not provisioned. Local MLflow is sufficient for the documented checks.
- A full Python manifest audit command was interrupted while waiting on the external advisory service. The completed local and optional-package audits above show the current known findings.

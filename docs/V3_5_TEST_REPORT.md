# C.R.A.M. V3.5 Test Report

- **Test date:** 2026-12-26 (UTC)
- **Local source base:** `378a1a3a0081b5579dc54cf845fbcc513d6ea460` plus local npm and Python dependency security updates, the dataset rights addendum, and audit documentation
- **Environment:** Windows; Python 3.14.6 / pytest 9.2.0; Node.js 22.17.0 / npm 10.9.2; Next.js 16.4.6; Playwright 1.65.1.

## Summary

| Check | Result | Evidence / limit |
| --- | --- | --- |
| Root Python suite | **PASS — 140 passed** | `python -m pytest -q`; 5,562 warnings, mainly NumPy/joblib plus AnyIO/Starlette notices. |
| FastAPI backend suite | **PASS — 24 passed** | `python -m pytest -q vercel-app/backend/tests`; 330 warnings. |
| Vitest | **PASS — 26 passed** | Repeated after the dependency fix. Vite emitted a future native config-loader warning. |
| TypeScript | **PASS** | `npm run typecheck`, also after the dependency fix. |
| Next production build | **PASS** | `npm run build`, also after the dependency fix. Next.js warned about a package-lock above the repository; build completed. |
| Windows Playwright | **PASS — 15/15** | Latest run completed in 22.4s after npm and Python updates. All services exited cleanly. Chromium was installed into ignored `node_modules` because the current sandbox did not expose the previous browser cache. |
| MLflow local verifier | **PASS after Python updates** | Synthetic experiment, params/metrics, artifact retrieval, model registry/version, candidate alias; temporary local store removed after clean shutdown. No hosted service was used. |
| Python dependency consistency | **PASS** | `pip check`: no broken requirements. |
| Python dependency audit | **2 open, no-fix advisories** | `pip-audit --local` and exact-pin manifest scans. Vercel runtime, backend, and MLflow direct-pin scans report zero; the installed/root development environment retains LightGBM and Pillow advisories. |
| npm dependency audit | **PASS after remediation** | `npm audit --audit-level=moderate`: zero vulnerabilities after updating PapaParse to 5.7.2 and semver to 7.8.6. |
| Docker build and runtime | **PASS in CI; unavailable locally** | Exact pushed commit `378a1a3` CI built and ran the image. Docker CLI is not installed on this workstation. The unpushed dependency update has not yet run through GitHub Actions. |
| GitHub Actions | **PASS for base SHA** | Run [`46186521646`](https://github.com/danygam123/churnMLPredictor/actions/runs/46186521646) completed `python`, `frontend`, `backend-and-container`, `local-mlflow`, and `browser-integration` successfully on `378a1a3`. |

## Production smoke checks

Using synthetic input only, the publicly deployed Vercel application returned HTTP 200 for the UI, health, model metadata, single scoring, SHAP explanation, and one-row CSV analysis routes. The served model id was `cram-cee7b8ca54ed7074`.

These checks verify existing same-origin Vercel Python functions. They do not verify a separately deployed FastAPI service, PostgreSQL persistence, hosted MLflow, or the requested external infrastructure failure/recovery cases.

## Security findings

The initial npm audit found:

- PapaParse below 5.7.1, affected by high-severity CVE-2026-127056 for quadratic-time parsing of crafted quoted CSV input.
- `semver` 7.0.0 through 7.8.5, affected by a moderate ReDoS advisory.

The project now requires PapaParse `^5.7.2`; the lockfile resolves it to `5.7.2` and `semver` to `7.8.6`. Re-running the npm audit reports zero vulnerabilities. Frontend unit, type, build, and browser tests passed after this update.

The Python manifest scan initially found a critical Certifi trust-store advisory plus findings in AnyIO, GitPython, Pillow, LightGBM, and urllib3. `requirements.txt` now pins AnyIO `4.14.2`, Certifi `2026.11.20`, GitPython `3.2.1`, Pillow `13.0.0`, and urllib3 `2.8.1`; the local tool environment's pip and pypdf were also updated. These updates passed the Python suites and `pip check`.

Two advisories remain with no fixed release listed by the audit source:

- LightGBM `4.7.0`, CVE-2026-92786, can write out of bounds when a crafted text model is loaded for SHAP feature contributions. LightGBM is only in the local training manifest, not the deployed Vercel requirements. The application has no untrusted LightGBM model upload path.
- Pillow `13.0.0`, CVE-2026-137940, can crash in a narrow `ImageMath` integer divide/modulo case with a mode-I image. Repository source does not call Pillow `ImageMath`, and Pillow is absent from the Vercel runtime manifest.

The root local scan therefore remains non-clean. The exact-pin Vercel runtime and backend manifests each report zero known advisories; the direct MLflow pin reports zero. The full installed-environment scan reports only the two findings above.

A limited regular-expression scan for common API-key and private-key signatures found no matches in tracked files. `gitleaks` is unavailable, so no comprehensive secret scan is claimed.

## Warnings and scope limits

- Python suites emit many NumPy/joblib array-shape deprecation warnings, plus AnyIO and Starlette notices. They did not fail tests.
- Playwright logs a joblib physical-core detection warning because `wmic` is unavailable. The latest successful test run still exited 0. One earlier attempt in the current sandbox could not find Chromium; installing it to the ignored project cache and rerunning resolved the environment issue.
- Next.js warns that it detected a lockfile above the repository root and ignored it. Build and E2E succeeded; this warning is not currently a failure.
- The production smoke checks use the current Vercel backend. No deployed FastAPI/DB/MLflow stack is configured, so no end-to-end report for those services is available.

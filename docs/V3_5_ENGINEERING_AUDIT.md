# C.R.A.M. V3.5 Engineering Audit

- **Audit date:** 2026-12-26 (UTC)
- **Validated source:** `v2-final-development` code revision `e11db6e4aab336c8b12f6756e676bd92d528f753`
- **Production branch:** `main` at remote `2959266b55616f4f54bafe2cdbf9cb10fc9dee06`
- **Scope:** repository, Git history, CI, current public production routes, local infrastructure options, and the seven V3.5 objectives.

This is a fresh-state audit. It does not claim that the application is production-ready across the requested external infrastructure. The current application is publicly serving on Vercel; the separate FastAPI service, PostgreSQL, and hosted MLflow remain absent. Local security work patched the frontend CSV parser and vulnerable Python pins in the development/training manifest. GitHub Actions run `52000703559` passed all five jobs on the exact security-update commit `e11db6e`.

## Executive assessment

C.R.A.M. currently runs as a Next.js application with same-origin Python API functions on Vercel. The production API packages and loads the existing HistGradientBoosting champion. A separate FastAPI adapter shares the inference engine for local integration and Docker/CI checks; it is not the production backend. The UI keeps uploaded customer rows in browser state and request memory. There is no application database or account system.

The latest pushed V3.5 Update 2 commit is `378a1a3`. Its GitHub Actions run `46186521646` passed all five jobs, including the actual Docker image build/runtime smoke, local MLflow verification, and browser integration. Current public Production checks also passed: the app, health, model metadata, single-customer score, SHAP explanation, and one-row CSV analysis each returned HTTP 200 using synthetic input. These findings verify the existing Vercel product path. They do not verify a separately hosted FastAPI backend, PostgreSQL, or hosted MLflow.

The seven-objective completion state is **two done, four incomplete/not built, and one blocked by data rights**. External setup also needs an authorized hosting account. The current checkout includes an untracked `infra/deferred/` directory; it was inspected and left intact.

## 1. Current architecture

- **Frontend and production API:** `vercel-app/` contains the Next.js 16 / React 19 product, Python serverless routes, shared scoring engine, model artifacts, and static sample material. Vercel serves both the UI and the same-origin `/api/*` requests.
- **Production model:** Vercel health reports `HistGradientBoosting (Default)` loaded. The served artifact identifier from `/api/models` and successful score/explanation/CSV responses was `cram-cee7b8ca54ed7074`.
- **FastAPI:** `vercel-app/backend/main.py` exposes authenticated FastAPI routes around the same engine. It is used by local integration tests and the container. `CRAM_FASTAPI_UPSTREAM_URL` is unset in production, so Vercel handlers continue to use the bundled implementation. No external FastAPI origin was found or verified.
- **Persistence and privacy:** uploads and scored records stay in browser/request memory. The product has no customer accounts, durable customer store, or application database writes. Adding customer-record persistence would change the documented data-handling contract and needs an explicit data access, retention, and deletion design.
- **MLflow:** the code supports optional MLflow logging. The default/local verifier uses SQLite metadata and local filesystem artifacts. No hosted tracking URI or hosted artifact location is configured. Production inference uses the committed model file; a registry alias alone cannot change the deployed model.
- **Docker and CI:** the root Compose service is local and loopback-only. It requires `CRAM_API_TOKEN`. GitHub Actions builds and runs the API image on an Ubuntu runner; it does not publish the image or deploy a service.
- **Training data:** the ignored local files `data/raw/churn-80.csv` and `data/raw/churn-20.csv` are present. Their SHA-256 hashes match the recorded metadata. The exact dataset license and downstream model-use rights remain unverified; no retraining was performed.
- **Secrets:** `.env.example` documents optional Gemini, local FastAPI proxy, FastAPI auth, and MLflow settings. No environment values were printed. A limited scan for common API-key/private-key signatures found no matches in tracked files; `gitleaks` is unavailable, so this is not a comprehensive secret scan.

## 2. Git and repository state

- The handoff references `49bbfa1`, `2959266`, `0c060ba`, and `378a1a3`; all exist in local history. Their ancestry is `378a1a3` → `0c060ba` → `2959266` → `49bbfa1`.
- The tested security-update source commit is `e11db6e` on `v2-final-development`; run `52000703559` passed all five jobs for that exact SHA. The branch at that source revision was three commits ahead of `origin/main`.
- The local `main` ref is `2c84574`, two commits behind `origin/main` at `2959266`. `origin/main` is also Vercel's documented Production branch.
- The only existing tag is `cram-v2-phase5-complete`; there is no `v3.5.0` tag.
- The public repository currently has no pull requests.
- The worktree was clean of tracked modifications at the initial audit baseline. Commit `e11db6e` contains the npm and Python dependency updates, dataset rights addendum, and initial audit/progress/test documents. A later documentation-only commit records the passing CI result. `infra/deferred/` remains untracked and contains seven historical Cloud Run/hosted-MLflow templates. It was not edited, staged, or removed.
- No merge to `main`, force push, production deployment, or infrastructure provisioning has occurred during this audit.

## 3. Independently verified evidence

### Public production

On 2026-12-26, the following requests reached `https://churn-ml-predictor.vercel.app/`:

| Check | Result |
| --- | --- |
| `GET /` | HTTP 200; C.R.A.M. HTML returned |
| `GET /api/health` | HTTP 200; model loaded |
| `GET /api/models` | HTTP 200; active model identified |
| `POST /api/score` | HTTP 200; synthetic profile scored |
| `POST /api/explain` | HTTP 200; explanation returned for synthetic profile |
| `POST /api/analyze` | HTTP 200; one synthetic CSV row analyzed |

These requests checked the current Vercel functions only. No private or customer data was sent. They did not exercise external hosting, database persistence, hosted MLflow communication, or outage/recovery behavior.

### GitHub Actions on the current release branch

Run [52000703559](https://github.com/danygam123/churnMLPredictor/actions/runs/52000703559) on the exact `e11db6e` SHA completed successfully after the dependency security updates:

| Job | Result |
| --- | --- |
| `python` | Passed |
| `frontend` | Passed |
| `backend-and-container` | Passed; image built, started, health/auth/prediction/explanation/batch/validation checked, then stopped and removed |
| `local-mlflow` | Passed; isolated local tracking verification |
| `browser-integration` | Passed |

### Windows Playwright record

The checkout passed 15/15 on four Windows runs before the latest Python pins: three consecutive runs at 22.2s, 21.4s, and 21.3s, then one at 23.0s after the npm dependency update. A fresh run after the Python security updates passed 15/15 in 22.4s. All successful runs exited 0 and logged graceful shutdown of FastAPI, the handler proxy, Next.js, and the browser proxy. The exact pushed base SHA's Ubuntu browser job also passed. The latest run used Chromium installed into the ignored project `node_modules` cache because this sandbox did not expose the earlier browser cache.

### Fresh local checks and dependency security review

On 2026-12-26, after the dependency changes, root Python passed **140 tests**, FastAPI passed **24**, Playwright passed **15/15**, `pip check` found no broken requirements, and the local MLflow synthetic experiment/artifact/model-registry verifier passed and removed its temporary store. Vitest passed **26**, TypeScript passed, and the Next production build passed after the npm change. Python test warnings were 5,562 for root tests and 330 for backend tests; most originate in dependency deprecations. Non-fatal Next/Vite/Windows process environment warnings are recorded in `V3_5_TEST_REPORT.md`.

The npm audit initially identified high-severity PapaParse CVE-2026-127056 in locked version 5.7.0 and a moderate `semver` ReDoS issue in locked version 7.8.5. `package.json` now requires PapaParse `^5.7.2`; the lockfile pins PapaParse 5.7.2 and `semver` 7.8.6. The final npm audit reported **zero vulnerabilities**.

`pip-audit` was run against the installed environment and each exact-pin manifest. The root development/training manifest now pins AnyIO 4.14.2, Certifi 2026.11.20, GitPython 3.2.1, Pillow 13.0.0, and urllib3 2.8.1. Certifi's earlier pin predated a critical emSign root-certificate removal. The current Vercel runtime and backend manifests each report zero known advisories; the MLflow manifest's direct package pin also reports zero. Two advisories remain in local training/development dependencies with no fixed release listed: LightGBM 4.7.0 (`CVE-2026-92786`, crafted text-model parsing during SHAP feature contributions) and Pillow 13.0.0 (`CVE-2026-137940`, a SIGFPE in a narrow `ImageMath` integer division/modulo case). Repository source does not use Pillow `ImageMath`; neither LightGBM nor Pillow is in the Vercel runtime requirements. These two findings remain open and are not counted as a clean Python audit.

## 4. Seven-objective status

Status definitions: **DONE** means present and supported by current evidence; **INCOMPLETE** means some work is verified but the required outcome is missing; **NOT BUILT** means the requested component is absent; **BLOCKED** means an external or rights decision is required before proceeding.

| # | Objective | Status | Current evidence and remaining work |
| --- | --- | --- | --- |
| 1 | External backend hosting | **INCOMPLETE** | Existing Vercel Python APIs are live and healthy, but FastAPI is only local/CI. Select a no-cost host with a persistent production path, establish account access, deploy, secure the Vercel-to-FastAPI service call, and test restart/recovery. |
| 2 | PostgreSQL | **NOT BUILT** | There is no application database or migration. Decide whether it is for MLflow metadata or customer/analysis records. Do not begin customer persistence without authentication, access, retention, deletion, and privacy decisions. Select a free plan and test persistence/failure behavior. |
| 3 | Hosted MLflow | **INCOMPLETE** | Local MLflow logging, artifacts, registry versions, and candidate aliases are verified. No hosted tracking URI, remote credentials, or persistent hosted artifact store is configured. |
| 4 | Model retraining | **BLOCKED** | The exact Kaggle dataset metadata reports license `Unknown`. UCI Iranian Churn is CC BY 4.0 but has different feature semantics and cannot replace this training data without a V3.5-out-of-scope product/schema change. No candidate was trained; the production champion remains unchanged. |
| 5 | Docker verification | **DONE** | The exact `378a1a3` Ubuntu CI job built and ran the real image and passed its runtime smoke checks. Docker is unavailable on this Windows workstation, so there is no local image build claim. |
| 6 | Production architecture testing | **INCOMPLETE** | Existing Vercel product routes pass live synthetic checks, and local FastAPI proxy E2E passes. No separate hosted FastAPI/PostgreSQL/MLflow staging architecture exists to test end to end. |
| 7 | Playwright Windows teardown | **DONE** | Root cause and graceful supervisor are documented; four fresh Windows runs and current-base-commit Ubuntu browser CI exited successfully. |

## 5. External service research for the $0 constraint

Provider plans were checked on 2026-12-26. Availability is not the same as an account being provisioned or the service being production-suitable.

- **Google Cloud Starter Tier:** Google currently documents no-payment-method, no-billing-account projects for eligible personal Google accounts. Starter Tier includes limited Cloud Run and a PostgreSQL developer service, but normal user-managed Cloud Run and Cloud SQL require a linked billing account. The Starter Tier is available only through supported integration tools; eligibility and access through this workspace are unverified. It is a possible route if Danny's account is eligible and the service limits support this model.
- **Neon Postgres Free:** currently lists $0 with no credit card, 100 compute hours per project each month, 1 GB per project, and 5 GB monthly network transfer. Exceeding compute or transfer suspends that project until reset or upgrade. It is a candidate for a small, low-volume database only if those availability limits are acceptable.
- **DagsHub MLflow:** the Individual plan is $0, supports MLflow-compatible tracking, includes 20 GB storage, and allows up to 100 tracked experiments in private repositories. A DagsHub repository contributor credential is required. It is a candidate for hosted experiment tracking, not a substitute for the separate FastAPI or customer database.
- **Render Free:** Render says not to use its free instances for production. Free web services sleep after 15 idle minutes, have ephemeral filesystems, and free Postgres expires after 30 days without backups. It is excluded as a production choice.
- **Standard user-managed Cloud Run:** the free tier is a spending-based allowance; usage beyond it is billed. Without a no-billing Starter Tier project, this does not meet a hard $0 budget.

No external account, billing setup, project, database, tracking repository, or secret has been created. The Google and DagsHub paths require an authorized account session; their credentials must not be pasted into source files or chat.

## 6. Security and product risks to resolve

1. Public Vercel endpoints currently expose the intended prediction product without a user login. There is no customer identity or persistent tenant boundary. If records are stored later, add an explicit authentication/authorization model before accepting writes.
2. A public FastAPI service must require service authentication and HTTPS, restrict allowed callers/origins as appropriate, limit request rates, protect its token, and avoid exposing administrative/metrics routes. The local proxy already forwards a server-only bearer token when configured.
3. Free quotas can suspend a service or database; this is a user-visible availability risk, not a guaranteed production SLA.
4. Dataset licensing is unresolved. Do not retrain on the current CSVs or upload a derived model to a hosted registry until rights for the intended use are verified.
5. No hosted database or service backup/restore test exists because none is provisioned.
6. The local development/training manifest retains the two no-fix LightGBM and Pillow advisories described above. Current deployment manifests scan clean; track upstream fixes before handling untrusted LightGBM text models or using Pillow `ImageMath` on untrusted mode-I images.

## 7. Recommended next sequence

1. Track the outstanding LightGBM and Pillow advisories and adopt released fixes when available; keep untrusted model files and Pillow `ImageMath` inputs out of the affected paths.
2. Keep Vercel's current same-origin API operational while selecting an eligible no-cost FastAPI host. Confirm the account is eligible without linking paid billing.
3. Decide the database's first production purpose. If it is only operational metadata, keep it isolated from customer rows. If it is customer/analysis history, define identity, consent, retention, deletion, backup, and access rules before adding writes.
4. Configure a private hosted MLflow destination and test it using synthetic data and a synthetic model before sending the production model or research-derived artifacts.
5. Finish the exact dataset rights audit. If rights cannot be demonstrated, select a compatible licensed dataset and document the mapping before training.
6. Deploy only to an isolated staging path first. Test backend connectivity, auth failures, timeouts, persistence, MLflow artifacts, model APIs, and service restart/recovery. Promote or merge only after the release meets the cost and security boundary.
7. Update the deployment, architecture, test, release, environment, and README docs; then prepare the final branch/tag/release after all blockers are resolved.

## Current worktree changes after the audit baseline

- `vercel-app/package.json` and `vercel-app/package-lock.json` require and lock PapaParse `^5.7.2`, with transitive `semver` at `7.8.6`.
- `requirements.txt` pins AnyIO `4.14.2`, Certifi `2026.11.20`, GitPython `3.2.1`, Pillow `13.0.0`, and urllib3 `2.8.1`; the final Python scan still reports the two no-fix LightGBM/Pillow advisories.
- `docs/V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md` now records the official Kaggle `Unknown` license metadata and the incompatible CC BY 4.0 UCI alternative.
- `docs/V3_5_ENGINEERING_AUDIT.md`, `docs/V3_5_PROGRESS.md`, and `docs/V3_5_TEST_REPORT.md` contain current evidence. GitHub Actions run `52000703559` passed all five jobs on `e11db6e`.
- `infra/deferred/` remains untracked and untouched.

## Sources checked

- [Public repository](https://github.com/danygam123/churnMLPredictor)
- [GitHub Actions run for `378a1a3`](https://github.com/danygam123/churnMLPredictor/actions/runs/46186521646)
- [Production app](https://churn-ml-predictor.vercel.app/)
- [Google Cloud Starter Tier](https://docs.cloud.google.com/docs/starter-tier)
- [Google Cloud Run pricing](https://cloud.google.com/run/pricing)
- [Neon plans](https://neon.com/docs/introduction/plans)
- [DagsHub pricing](https://dagshub.com/pricing) and [MLflow integration](https://dagshub.com/docs/integration_guide/mlflow_tracking/)
- [Render free service limitations](https://render.com/docs/free)
- [Certifi emSign CA advisory](https://github.com/advisories/GHSA-6q48-6c7w-9gw2)
- [Pillow ImageMath advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
- [LightGBM crafted model advisory](https://github.com/advisories/GHSA-fhjh-xqqj-cjf5)
- [urllib3 HTTPS proxy advisory](https://github.com/urllib3/urllib3/security/advisories/GHSA-8988-9cw3-xx77)

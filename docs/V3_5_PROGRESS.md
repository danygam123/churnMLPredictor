# C.R.A.M. V3.5 Progress Tracker

- **Updated:** 2026-12-26 (UTC)
- **Working branch:** `v2-final-development`; security-update source revision `e11db6e4aab336c8b12f6756e676bd92d528f753`
- **Production branch:** `origin/main` at `2959266b55616f4f54bafe2cdbf9cb10fc9dee06`

This tracker records the requested V3.5 closeout work. It preserves the existing Vercel product path and the untracked `infra/deferred/` files. The public application is live; the separate FastAPI, PostgreSQL, and hosted MLflow setup is not complete.

## Objective dashboard

| Objective | Status | Completed | Remaining / blocker |
| --- | --- | --- | --- |
| 1. Backend hosting | **INCOMPLETE** | Public Vercel APIs are healthy; local FastAPI adapter and same-origin authenticated proxy are tested. | No separately deployed FastAPI host. Need an eligible free host, account access, service auth, deployment, and recovery checks. |
| 2. PostgreSQL | **NOT BUILT** | Free provider options reviewed. | No database or migration exists. Confirm purpose and safe data model; choose/provision a free service and verify persistence/failure behavior. |
| 3. Hosted MLflow | **INCOMPLETE** | Local MLflow experiment, artifact, registry, and candidate-alias checks pass in CI. | No hosted URI or credentials. DagsHub is a free candidate; configure only after authorized account access. |
| 4. Model retraining | **BLOCKED** | Local dataset files/hashes and source lineage are recorded. | Exact reuse/training/model rights are unverified. No new training or model upload until a compatible license/permission is established. |
| 5. Docker verification | **DONE** | Exact `378a1a3` CI built, started, smoke-tested, stopped, and removed the API image. | Local Docker unavailable; CI is the verified build environment. |
| 6. Production architecture E2E | **INCOMPLETE** | Live Vercel health, metadata, score, explanation, and CSV analysis passed with synthetic input. Local FastAPI E2E is tested. | No separately deployed backend/database/hosted MLflow staging path to exercise. |
| 7. Playwright teardown | **DONE** | Root cause, supervisor fix, repeated Windows 15/15 runs, and current-commit Ubuntu CI are recorded. | No local teardown issue remains. |

## Verified evidence

- GitHub Actions run [`52000703559`](https://github.com/danygam123/churnMLPredictor/actions/runs/52000703559) passed all five jobs on exact commit `e11db6e`: Python, frontend, backend/container, local MLflow, and browser integration.
- Production GET `/` and `/api/health`, `/api/models`, plus synthetic POST requests to `/api/score`, `/api/explain`, and `/api/analyze` returned HTTP 200. Served model id: `cram-cee7b8ca54ed7074`.
- Fresh local rerun after dependency updates: Python 140, FastAPI 24, Vitest 26; TypeScript, build, `pip check`, and local MLflow all passed. Playwright passed 15/15 in 22.4s after the Python and npm dependency updates, with clean shutdown of all services.
- `npm audit` initially found a high-severity PapaParse CSV denial-of-service advisory and a moderate transitive `semver` issue. Updated PapaParse to `5.7.2` (`package.json` now requires `^5.7.2`) and `semver` to `7.8.6`; final npm audit reports zero vulnerabilities.
- `pip-audit` found a critical outdated Certifi trust bundle and advisories in AnyIO, GitPython, Pillow, LightGBM, and urllib3. Fixed available releases in `requirements.txt`; the current Vercel and FastAPI manifests report zero. The installed environment still reports no-fix advisories for local LightGBM 4.7.0 and Pillow 13.0.0, so the Python audit is not fully clear.
- Kaggle's official public metadata for the current training source reports license `Unknown`. The UCI Iranian Churn dataset is CC BY 4.0 but has different feature semantics, so it cannot replace the current dataset without a product/schema change. No dataset was downloaded or used for training.
- `origin/v2-final-development` matches the checkout. `v2-final-development` is two commits ahead of `origin/main`. No V3.5 tag exists and the public repository has no pull requests.
- Only untracked content is `infra/deferred/`; it has been preserved.

## Work completed in this session

1. Inspected repository layout, architecture, application/API contracts, environment configuration, CI, deployment docs, training data provenance, Docker configuration, MLflow wiring, Playwright supervisor, and relevant Git history.
2. Verified the public Production UI and core model endpoints using synthetic input.
3. Verified the current SHA's GitHub Actions job conclusions through GitHub's public API.
4. Compared current free hosting options and documented the quotas, production limits, and account prerequisites in `V3_5_ENGINEERING_AUDIT.md`.
5. Created the current-state audit and this progress tracker before code changes.
6. Reran the current local regression suite and recorded the results in `docs/V3_5_TEST_REPORT.md`.
7. Patched the vulnerable CSV parser and transitive `semver` dependency; the frontend tests, type check, build, browser test, and npm audit all pass with the patch.
8. Queried the current Kaggle metadata and UCI license record without downloading any dataset; recorded the rights blocker and alternative schema mismatch.

## Work sequence

### Phase A — Reconnaissance

- [x] Inspect current branch, relevant milestones, remotes, tags, public pull requests, worktree, and untracked infrastructure files.
- [x] Inspect current architecture, dependencies, routes, data flow, MLflow, Docker, CI, and Playwright.
- [x] Check live production health, model identity, prediction, explanation, and one-row portfolio analysis.
- [x] Create `docs/V3_5_ENGINEERING_AUDIT.md`.
- [x] Create this living tracker.

### Phase B — Local regression and reliability

- [x] Rerun root Python tests and FastAPI tests.
- [x] Rerun Vitest, TypeScript, and Next production build.
- [x] Rerun Playwright repeatedly and confirm Windows exit and all service shutdowns.
- [x] Rerun local MLflow verification using its synthetic temporary store.
- [x] Review npm dependency/security findings, patch the vulnerable dependencies, and inspect existing CI evidence.
- [x] Run `pip-audit` against installed packages and exact-pin manifests; update fixed Python pins and record the two no-fix local training/development findings.

### Phase C — External infrastructure

- [ ] Select a no-cost FastAPI host that supports the service's memory/runtime and does not require paid billing.
- [ ] Configure authenticated backend service access, health, rate limits, and allowed origins.
- [ ] Set up PostgreSQL only after its first use and data-retention boundary are defined.
- [ ] Connect hosted MLflow with credentials kept in the provider's secret store.
- [ ] Verify hosted artifacts and model registry using synthetic data before uploading project-derived artifacts.
- [ ] Deploy to isolated staging and test connection, persistence, failure, restart, and recovery behavior.

### Phase D — Model lifecycle

- [ ] Establish rights for the current dataset or identify a compatible licensed replacement.
- [ ] Reproduce the baseline and evaluate candidates on a fixed held-out test set only after the data gate passes.
- [ ] Keep the existing champion unless a candidate demonstrates documented improvement and passes review.

### Phase E — Final release

- [ ] Run the full integration suite against the hosted staging stack.
- [ ] Update `V3_5_DEPLOYMENT_GUIDE.md`, `V3_5_ARCHITECTURE.md`, `V3_5_TEST_REPORT.md`, and `V3_5_RELEASE_NOTES.md` with verified evidence.
- [ ] Update README and environment documentation to match the final architecture.
- [ ] Merge/push/tag/release only after blockers are resolved and all production checks pass.
- [ ] Confirm final production health and exact deployed commit.

## Current dependencies and decisions

- **Account access:** no Vercel, Google Cloud, Neon, or DagsHub credential/session is available in command-line tools. Google Starter Tier requires an eligible account and supported setup path; DagsHub requires a contributor token for private MLflow runs. No credentials have been requested or written.
- **Cost boundary:** use only services that remain $0 without enabling paid plans or overages. Google user-managed Cloud Run requires billing; the eligible no-billing Starter Tier is not verified for the owner's account. Render's free database expires after 30 days and is not production-suitable. Neon free has finite quotas that can suspend service. DagsHub offers free hosted MLflow with private-run/storage caps.
- **Database purpose:** the product has no current database writes. If the database is intended for customer or analysis history, authentication and privacy/retention requirements must be established before enabling writes.
- **Dataset rights:** Kaggle reports `Unknown` for the exact current source. UCI's CC BY 4.0 Iranian Churn dataset has incompatible feature semantics. No new training or remote model artifact transfer is authorized by the evidence available.
- **Security:** npm audit is clean after the PapaParse/semver update. Fixed Python pins are in `requirements.txt`; deployment manifests audit clean. LightGBM CVE-2026-92786 and Pillow CVE-2026-137940 remain in local development/training dependencies with no fixed release listed. `gitleaks` is unavailable and only a limited signature scan has been performed.
- **Deployment safety:** current production is on `main`; the V3.5 branch is a Preview branch. Do not publish incomplete work to `main`.

## Recent commits and deployments

- `49bbfa1` — V3 engineering improvements.
- `2959266` — V3 release handoff; current remote Production branch base.
- `0c060ba` — V3.5 Update 2 release.
- `378a1a3` — V3.5 Update 2 verification.
- `e11db6e` — tested npm/Python security updates and V3.5 audit; successful CI SHA.
- No `v3.5.0` tag or production promotion exists.

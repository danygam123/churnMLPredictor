# C.R.A.M. V3.5 Progress Tracker

**Updated:** 2026-12-26 UTC

**Release branch:** v2-final-development

**Production base:** origin/main at 2959266b55616f4f54bafe2cdbf9cb10fc9dee06

## Objective dashboard

| Area | Status | Evidence or remaining work |
| --- | --- | --- |
| Production architecture | **Preserved** | Existing Next.js and same-origin Python functions on Vercel remain canonical. Production settings and champion were not changed. |
| Local FastAPI integration | **Verified locally and in CI** | Authenticated loopback adapter is used by E2E and container checks. No separate FastAPI production host is part of V3.5. |
| Customer database | **Out of scope** | No customer persistence is required. PostgreSQL was removed from V3.5 objectives. |
| Local MLflow | **Verified** | Synthetic tracking, artifact, registry, and alias checks pass. Hosted MLflow is optional and not a release blocker. No hosted service was provisioned. |
| Dataset provenance and integrity | **Verified locally; rights blocked** | Recorded hashes, schema, counts, missingness, duplicates, target balance, and feature definitions pass. Kaggle reports Unknown; exact upstream identity and use rights remain unresolved. |
| Retraining and derived-model uploads | **Blocked** | Both training entry points are guarded. The existing production champion and metadata remain unchanged. |
| Docker verification | **Passed in CI** | Exact-source CI run 52001452126 passed the backend/container job. Docker is unavailable locally. |
| Playwright teardown | **Passed** | The prior Windows suite passed 15/15 with clean process shutdown; current-source regression is pending after this closeout edit. |
| Preview and PR | **In progress** | Vercel status is successful on the previously pushed branch head. The latest exact Preview route smoke still needs an authorized Vercel access path; no PR is open. |
| Security findings | **Mostly remediated; two local advisories remain** | Vercel runtime manifests and npm audit are clear. LightGBM moved to an optional local benchmark requirements file; Pillow is still required transitively by local Matplotlib. Both advisories have no listed fix. |

## Confirmed branch and CI evidence

- At the last fetch before these closeout edits, v2-final-development was four commits ahead of origin/main and zero behind. The shared untracked infra directory is preserved and excluded from this work.
- GitHub Actions run [52001452126](https://github.com/danygam123/churnMLPredictor/actions/runs/52001452126) passed the Python, frontend, backend/container, local-MLflow, and browser-integration jobs on source commit 039db38.
- The Vercel status for that source commit reports deployment completion. The prior V3.5 Update 2 Preview served its page with HTTP 200; its API smoke requests returned 401 Protected deployment. That result does not verify the latest branch Preview's API functions.
- No PR was open at the last GitHub API check. No merge to main or production promotion has occurred.

## Current local closeout results

- Root Python: **140 passed**; FastAPI backend: **24 passed**; Vitest: **26 passed**; TypeScript and Next production build passed.
- Dataset verifier passed. Both the legacy download/training command and V2 training CLI were confirmed blocked before data download, training, or artifact writes.
- Local MLflow synthetic verification passed and cleaned up its temporary store. `pip check`, source compilation, npm audit (zero findings), and `git diff --check` passed.
- `pip-audit --local` reports the unresolved Pillow 13.0.0 advisory. The optional LightGBM manifest scan reports its unresolved CVE-2026-92786 advisory. A full root requirements scan waited on the external advisory service and was stopped; the test report records this limitation.
- Current local Playwright was not rerun after these closeout edits. The previous local run passed 15/15, and source commit 039db38 passed the browser CI job. Exact final-commit CI remains required.

## Dataset rights and integrity

The exact Kaggle metadata record returns licenseName Unknown, owner reference becksddf, version 1, last update 2017-09-25, empty description, and empty file list. The historical root training script points at two Google Drive IDs whose HEAD response lengths match the local files. The O'Reilly companion page identifies similarly named BigML-hosted Orange Telecom CSVs, but metadata-only HEAD requests returned 403. None of this establishes a chain of title or a dataset/model-use grant.

The local verifier passed with the recorded SHA-256 hashes and found 3,333 rows, 20 raw columns, 483 churn outcomes, no nulls, and no duplicate rows. It records the known one-cent raw-to-serving charge differences. Training scripts stop before reading/downloading training data or writing model artifacts. No data file was altered or newly fetched.

## Current sequence

1. Finish exact-source browser/CI checks and record the final result and warnings in V3_5_TEST_REPORT.md.
2. Review the complete branch diff and confirm the champion artifacts and untracked infra directory remain untouched.
3. Push the closeout commit to v2-final-development and confirm exact-source CI and Vercel status.
4. Inspect the exact Preview. If Deployment Protection blocks function checks, record the blocker and use only an authorized Vercel account path.
5. Prepare a pull request from v2-final-development to main. The PR remains unmerged; production promotion is a separate approval.

## Cost and scope decisions

- Keep new infrastructure spending at $0. Do not start billing, paid trials, or account provisioning.
- PostgreSQL and durable customer storage are out of V3.5 scope.
- Hosted MLflow is optional only after the current plan is verified to be $0 with no card requirement and authorized account access. Local MLflow is enough for completion.
- The existing champion stays in production. Dataset verification remains a V3.5 requirement even while training is blocked.

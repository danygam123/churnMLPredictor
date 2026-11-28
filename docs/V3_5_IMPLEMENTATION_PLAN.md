# C.R.A.M. V3.5 Zero-Cost Implementation Plan

**Approved constraint:** $0 new infrastructure spend, no payment method, billing account, trial, or paid subscription.

**Production boundary:** keep Vercel settings, traffic, routing, and model unchanged.

The live Vercel deployment/settings were not modified. The local `vercel-app/vercel.json` manifest explicitly requests the imported `_fastapi_proxy.py` helper through Python function `includeFiles`; reachable files are included by Vercel's Python runtime by default, so the entry may be redundant, and no Vercel build checked it. The owner reports Production branch `main`, Preview branch `v2-final-development`, and no project environment variables; both FastAPI proxy variables are absent. Pushes to the target branch create Preview deployments. No settings were modified.

## Work plan

1. **Local FastAPI integration:** use the existing authenticated FastAPI adapter, Next.js build, Vercel Python handler adapters, and server-side proxy. Run all processes on loopback with a synthetic test token. Test health, single prediction, explanation, CSV/batch scoring, monitoring, recommendations, simulation, auth, invalid requests, timeout, unavailable upstream, error redaction, and graceful shutdown.
2. **Local MLflow:** use MLflow 3.18.0 with a local tracking server, SQLite metadata, and local filesystem artifact store. Verify experiment/run logging, params, metrics, artifact retrieval, model registration/version, and alias support using an isolated temp store. Stop gracefully and remove test data.
3. **Docker CI:** run the existing image build/runtime smoke tests on standard GitHub-hosted `ubuntu-latest` runners. Do not use larger or paid runners. The repository is publicly visible; standard hosted runners are free and unlimited for public repositories under GitHub's current policy.
4. **Regression and documentation:** preserve all Playwright assertions and Windows cleanup, rerun Python/frontend/build/browser suites, record exact outcomes, and keep dataset rights unresolved until evidence is supplied.

## External services explicitly deferred

Cloud Run, hosted FastAPI, hosted MLflow, PostgreSQL, GCS, deployed staging, cloud IAM, and cloud-based reliability testing are not part of the approved plan. The seven templates from the earlier cloud proposal are excluded from the V3.5 Update 2 release. Do not provision them unless the user changes the financial constraint and approves a separate plan.

## Current implementation state

- Earlier V3.5 local foundations exist: authenticated FastAPI, a server-side handler proxy, container smoke script, and a graceful Windows Playwright supervisor.
- The updated FastAPI-backed E2E integration is verified locally at 15/15 on two Windows runs; the isolated MLflow verifier is also verified locally and cleans its temporary store.
- The current-tree Docker workflow must pass on the exact release commit before the release is complete. The successful public run on base commit `2959266` only built the image; it did not include current smoke checks or the MLflow verifier.
- Dataset file hashes and lineage are recorded in `V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md`; exact training/model-use rights remain unverified, so do not train.
- Preserve the existing production champion artifact.

## GitHub Actions allowance check

The repository page confirms public visibility. GitHub documents standard runners for public repositories as free and unlimited. The workflow uses standard `ubuntu-latest`, does not publish an image, and has no external deployment step. No `gh` CLI or authenticated session is available to inspect private account dashboards or usage settings. The public Actions history includes a successful run for base commit `2959266`, not this worktree; that snapshot built the image but lacked the current smoke and MLflow steps. Workflow actions were upgraded to Node 24-compatible v7 majors; those updates remain unverified by a current-tree run.

References: [repository](https://github.com/danygam123/churnMLPredictor), [Actions page](https://github.com/danygam123/churnMLPredictor/actions), [GitHub billing/usage](https://docs.github.com/en/actions/concepts/billing-and-usage), and [hosted runner details](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).

## Local validation record

2026-11-28 final pre-release run: Python **140 passed** (5,562 warnings); backend **24 passed** (330 warnings); Vitest **26 passed**; TypeScript passed; Next production build passed on retry after a transient Windows `EPERM`; Playwright passed **15/15 in 23.1 seconds** with clean exit and graceful shutdown of all four services; MLflow 3.18.0 isolated tracking verification passed and cleaned up its temporary data. `pip check`, Python compilation, YAML/Compose structural validation, Docker context static checks, model Git-diff checks, and `git diff --check` passed. Current-tree Docker CI remains pending because this working tree is uncommitted and the workstation has no Docker runtime.

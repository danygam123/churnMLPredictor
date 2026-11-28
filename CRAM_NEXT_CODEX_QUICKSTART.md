# C.R.A.M. V3 — Next Codex Quickstart

C.R.A.M. is the **Customer Retention & Analytics Model**, a telecom churn-risk analysis project. V1 is the existing Streamlit application. V2 adds a tested ML serving pipeline, explanations, portfolio risk intelligence, review-only retention suggestions, and an explicitly hypothetical what-if simulation lab.

## Read first

1. `CRAM_MASTER_ENGINEERING_HANDOFF.md` — verified architecture, history, evidence, Git state, limits, and roadmap.
2. `PHASE_5_FINAL_INDEPENDENT_REVIEW.md` — final independent Phase 4/5 review and preservation comparison.
3. Then check `git status --short`, current diffs, and relevant phase sign-offs before changing anything.

## Current state (2026-11-27)

- Branch: `v2-final-development`, tracking `origin/main` and `origin/v2-final-development` at task start.
- Production source of truth is the existing Next.js 16 / React 19 app in `vercel-app/`, deployed on Vercel with Python serverless functions. Do not replace it with Streamlit.
- V3 local work adds a FastAPI adapter over the existing engine, portfolio monitoring, model artifact identity, optional MLflow tracking, Docker local backend, CI validation, and engineering docs.
- Local verification: Python **118 passed**, frontend **24 passed**, TypeScript and Next.js production build passed, and `pip check` passed. The benchmark is in `docs/benchmark-results.json`.
- All task changes are uncommitted. No model artifacts were retrained; raw training CSVs are absent from `data/raw/`.
- Production Vercel settings, Git remotes, and deployments were not changed.

## Immediate next task

Review `docs/V3_ENGINEERING_IMPLEMENTATION_REPORT.md`, inspect the remaining uncommitted diff, and run the Playwright end-to-end suite if the local Chromium browser is available. For a hosted release, first choose and authorize any external MLflow/backend infrastructure; FastAPI is currently local-only. Do not retrain or alter V1/model artifacts without the required source data and an explicit release plan.

Do not push, merge, deploy, reset, clean, or change Vercel configuration without explicit authorization. Treat simulation deltas and recommendation priorities as model/heuristic outputs, never as proven intervention effects.

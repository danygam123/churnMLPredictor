# C.R.A.M. — Customer Retention and Analytics Model

Telecom customer churn research application. The production experience is
**C.R.A.M. (Customer Retention and Analytics Model)**, a Next.js interface served by the
C.R.A.M. V2 Python engine
as Vercel serverless functions (`https://churn-ml-predictor.vercel.app/`). The
Streamlit interfaces (V1 `app.py` and the Phase 3–7 V2 dashboard) were retired
after the Vercel application reached full feature parity; they remain
recoverable in git history.

## Application features

- **Predict** — guided chat interview or quick form for a single customer,
  with an estimated churn score, a "Likely / less likely" label at the
  production 50% cutoff, a separate V2 risk band, one-at-a-time sensitivity
  signals, and on-demand SHAP explanation from the fixed V2 reference
  population.
- **Portfolio** — CSV upload (Phase 3 validator + Phase 7 precheck: 4 MB /
  10,000 rows on Vercel; a rejected file never replaces the working dataset),
  headline metrics, risk-band distribution, group patterns, and an analytics
  summary export. A de-identified 80-customer sample dataset loads in one
  click.
- **Customers** — searchable, filterable scored table with per-customer detail
  (SHAP contributions, rule-based review suggestions), row hand-off to the
  Simulation Lab, and the customer predictions export.
- **Retention Strategies** — transparent, rule-based review suggestions with
  priority, trigger explanations, and the retention recommendations export.
  These are review prompts for human approval, not proven interventions.
- **Simulation Lab** — up to three what-if scenarios per baseline, each
  evaluated on a fresh copy through the serving predictor (predictive, not
  causal).
- **AI Analyst** — restricted natural-language analytics (Phase 6): eight
  approved functions compute every number in Python; an optional server-side
  Gemini key enables grounded narration that is validated against the computed
  facts (facts-only mode works with no key). Chat history is bounded.
- **Model Performance** — held-out metrics, missing-input sensitivity,
  confusion matrix, the V2 champion's operating-point record (the Phase 1
  cost-optimal threshold ≈ 0.0773 appears here only as an *evaluated operating
  point*; the production binary decision stays at 0.5), calibration, global
  Phase 2 SHAP importance, and the original Random Forest importance.
- **Project Info / Settings** — research scope, supported schema, dataset
  management, session risk-band adjustment, AI provider status, and privacy
  disclosures.

Five CSV export families are supported: customer predictions, per-customer
SHAP explanations, retention recommendations, the portfolio analytics summary,
and global feature importance.

## V4 multi-industry development

The **Industry studio** provides separate schemas, task selection, editable
profiles, deterministic text extraction, model cards, and computed CSV analysis.
The task finder suggests an industry and outcome for review. Follow-up questions
can explain a result, identify missing fields, or apply a correction and rescore.
Dataset follow-ups reuse the current mapping and uploaded file.

| Industry | Available research tasks |
| --- | --- |
| Telecommunications | UCI Iranian Churn research model and the preserved historical champion. The champion's source lineage and reuse rights remain unresolved. The new dataset has a different schema and population. |
| Banking | Historical credit-card attrition classification and UCI term-deposit campaign adoption. The attrition file has no dated prospective cutoff and its original institution is undisclosed. |
| Retail | 90-day repeat purchase and gross completed-purchase revenue forecasts from one historical UK retailer. Revenue excludes costs and is not lifetime value. |
| SaaS | Profile validation, CSV profiling, and descriptive analysis. Prediction is unavailable until a suitable real-world outcome dataset with verified reuse rights is evaluated. |

The registered research models are for historical benchmark exploration. Their
outputs require population-specific validation before operational use. The studio
shows approximate Shapley contributions for registered models and separate
one-at-a-time sensitivities. Both depend on the reference profile. Uploaded
datasets support bounded summaries, distributions, group rates and descriptive
associations. The studio does not send these requests to a language model.

The V4 branch remains **incomplete for release**. See the completion report for
the dataset and release limitations. The public endpoint has no user account or
tenant boundary, so use synthetic or non-sensitive data only.

V4 architecture, data provenance, model cards, privacy boundaries, test steps,
and the current release status are documented in
[`docs/V4_ARCHITECTURE.md`](docs/V4_ARCHITECTURE.md),
[`docs/V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md`](docs/V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md),
[`docs/V4_API_PRIVACY_AND_SECURITY.md`](docs/V4_API_PRIVACY_AND_SECURITY.md),
[`docs/V4_TESTING_DEPLOYMENT_AND_LIMITATIONS.md`](docs/V4_TESTING_DEPLOYMENT_AND_LIMITATIONS.md),
and [`docs/V4_COMPLETION_REPORT.md`](docs/V4_COMPLETION_REPORT.md).

## Repository layout

```
vercel-app/            production application (Vercel Root Directory)
  app/                 Next.js client shell + views
  api/                 Python serverless endpoints (score, explain, analyze,
                       recommend, simulate, analyst)
  _engine.py           shared engine wiring (limits, thresholds, serialization)
  ml/                  the C.R.A.M. V2 engine (preprocessing, predict, explain,
                       risk_intelligence, recommendations, simulation, analyst,
                       evaluate, calibrate, train)
  models/              V2 champion artifacts (HistGradientBoosting pipeline,
                       evaluation record, SHAP reference population, metadata)
  model_metadata.json  V1 Random Forest metadata (protected, byte-identical)
  random_forest_model.joblib / model_features.py   protected V1 artifacts
  public/              sample dataset + global feature importance CSV
assets/                de-identified sample dataset + provenance
data/raw/              raw training data (not tracked)
tests/                 Python test suite (engine + API layer)
docs/                  training output reports
```

## Run the production stack locally

```powershell
cd vercel-app
npm install
npm run build
npm run start          # Next.js on :3000
# The approved zero-cost full-stack check starts authenticated FastAPI,
# server-side Vercel-handler proxy adapters, Next.js, and Playwright locally:
npm run test:e2e
```

## Tests

```powershell
# Python engine + API layer (from the repo root)
.\.venv\Scripts\python.exe -m pytest -q

# Frontend unit tests (Vitest)
cd vercel-app && npm run test

# End-to-end journeys (Playwright; builds and orchestrates the full stack)
cd vercel-app && npm run test:e2e
```

## C.R.A.M. V3 engineering

The V3 architecture and local implementation report are in
[`docs/V3_ENGINEERING_IMPLEMENTATION_REPORT.md`](docs/V3_ENGINEERING_IMPLEMENTATION_REPORT.md).
The independent post-implementation audit, verification results, performance
investigation, and deployment plan are in
[`docs/V3_POST_IMPLEMENTATION_AUDIT.md`](docs/V3_POST_IMPLEMENTATION_AUDIT.md).
Vercel remains the production frontend and serverless API runtime. FastAPI is
used as an authenticated local adapter for development and tests; it is not a
separate production service. V3.5 preserves the deployed Vercel architecture,
uses no customer database, and keeps MLflow local by default. See
[`docs/V3_5_ZERO_COST_ARCHITECTURE.md`](docs/V3_5_ZERO_COST_ARCHITECTURE.md)
for the current design and cost boundary. See the
[`V3_5_ARCHITECTURE.md`](docs/V3_5_ARCHITECTURE.md),
[`V3_5_DEPLOYMENT_GUIDE.md`](docs/V3_5_DEPLOYMENT_GUIDE.md), and
[`V3_5_RELEASE_NOTES.md`](docs/V3_5_RELEASE_NOTES.md) for closeout details.

## AI Analyst configuration

The analyst runs in facts-only mode with no configuration. To enable
language-model narration, set `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) as a
Vercel environment variable. The key is read server-side only, is never
returned to the browser, and requests send only column names, dataset
metadata, and aggregate computed facts — never raw rows or identifiers.

## Dataset provenance and training gate

The local training CSVs have recorded SHA-256 hashes and are checked by
`scripts/verify_dataset_provenance.py`. Activate the project's Python
environment, then run that read-only check from the repository root with:

```powershell
python scripts/verify_dataset_provenance.py
```

The project owner identifies the Mendeley v1 CSV as the original historical
C.R.A.M. dataset; its local SHA-256 matches the published file hash. That
business-customer file is not the 3,333-row dataset behind the current champion:
the hashes, row count, and schema differ, and no reproducible transformation or
split connects them. A Kaggle listing investigated for the current champion
files reports license `Unknown`, so rights for training and distributing new
derived model weights remain unresolved. Do not run a download or retraining
workflow or publish derived artifacts until the applicable rights are
established. The existing production champion and its historical evaluation
remain unchanged. See
[`docs/V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md`](docs/V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md)
for lineage evidence, hash records, quality checks, and the unresolved blocker.

## Prediction semantics

- The binary customer decision stays at the established **0.5** cutoff
  ("Likely / less likely to churn") everywhere in the product.
- V2 **risk bands** (Low / Medium / High) are a separate, session-adjustable
  classification defaulting to the Phase 5 metadata thresholds.
- Unknown numeric inputs are filled using feature medians saved from the
  training data and are disclosed per customer; predictions with several
  unknown details are flagged as less dependable.
- The interface uses 13 customer facts; usage-charge fields are derived from
  minutes using the serving feature builder's per-minute rates. The raw
  research files have a documented one-cent discrepancy in some charge cells;
  see the provenance record.

## Phase history

Phase documents are preserved as the engineering record of the Streamlit-era
work (the engine and its guarantees carry over unchanged into the Vercel
application):

- Phase 1: baseline + cost framework (`PHASE_1_FINAL_SIGNOFF.md`)
- Phase 2: SHAP explanation layer (`PHASE_2_FINAL_SIGNOFF.md`,
  `PHASE_2_PRESERVATION_REPORT.md`)
- Phase 3: risk-intelligence dashboard (`PHASE_3_FINAL_HANDOFF.md`,
  `PHASE_3_FINAL_VERIFICATION.md`)
- Phase 4: retention recommendations (`PHASE_4_FINAL_HANDOFF.md`,
  `PHASE_4_FINAL_SIGNOFF.md`, `PHASE_4_FINAL_VERIFICATION.md`,
  `PHASE_4_INDEPENDENT_AUDIT.md`)
- Phase 5: simulation lab (`PHASE_5_FINAL_HANDOFF.md`,
  `PHASE_5_FINAL_SIGNOFF.md`, `PHASE_5_FINAL_VERIFICATION.md`,
  `PHASE_5_FINAL_INDEPENDENT_REVIEW.md`)
- Phase 6: restricted AI analyst (`PHASE_6_FINAL_HANDOFF.md`,
  `PHASE_6_FINAL_SIGNOFF.md`, `PHASE_6_FINAL_VERIFICATION.md`,
  `PHASE_6_REMEDIATION_REPORT.md`)
- Phase 7: final SaaS experience + migration
  (`PHASE_7_FINAL_HANDOFF.md`, `PHASE_7_FINAL_SIGNOFF.md`,
  `PHASE_7_FINAL_VERIFICATION.md`,
  `CRAM_MASTER_ENGINEERING_HANDOFF.md` §13)

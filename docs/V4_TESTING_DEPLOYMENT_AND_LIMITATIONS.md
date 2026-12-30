# V4 testing, deployment, and limits

## Local checks

From the repository root:

```powershell
venv\Scripts\python.exe -m pytest -q
```

From `vercel-app/`:

```powershell
npm run test
npm run typecheck
npm run build
npm run test:e2e
```

The Python suite covers the existing engine and API plus V4 industry registry,
profile extraction and validation, model loading and inference, dataset
profiling, mapped target/group rates, associations, distributions, leakage
warnings, unsafe sizes, and endpoint error handling. Vitest covers the new
profile-review and unavailable-model states alongside existing UI helpers.
Playwright runs against the built Next.js application with its `/api/*`
handlers proxied to the local Python runtime; the V4 journeys cover a banking
profile score and a mapped CSV group-rate chart.

To rebuild industry models, install the training-only dependencies and run
from the repository root:

```powershell
python -m pip install -r requirements-training-v4.txt
python scripts/train_v4_industry_models.py
```

The raw training files belong in ignored `data/raw/`. They are not checked in.
The training script checks required schema, writes versioned model artifacts
and metadata, and leaves the existing telecom champion untouched.

## Deployment shape

The V4 API uses `vercel-app/api/intelligence.py`. Its Python dependencies
come from the existing production requirements file. `vercel.json` gives the
function a 30-second limit and includes `models/industry/*`. `openpyxl` is
only needed by the local model-training script and is pinned in
`requirements-training-v4.txt`, not in the production dependency set.

Use a branch deployment or an explicit Vercel preview and verify that the
preview URL is not the production alias. Check the registry, one banking
score, one retail score, CSV profiling, a mapped comparison, and an invalid
CSV before any production promotion. Do not add a database or paid service.
Production remains the existing deployment until all release gates pass.

## Limits and open validation work

- Telecom champion training-file lineage and derived-weight reuse rights are
  unresolved. The existing production model is preserved and was not
  retrained.
- Banking is a term-deposit campaign response task, not bank customer
  attrition. The 0.5 operating point has low recall and is not a campaign
  policy recommendation.
- Retail is repeat-purchase prediction for one time-bounded cohort from one
  historical retailer. It does not estimate churn or customer lifetime value.
- SaaS prediction remains unavailable. Synthetic datasets are useful for
  software tests and teaching, but they do not establish general SaaS
  customer-outcome performance.
- There is no external validation, prospective validation, fairness audit,
  or business-impact/causal evaluation for the new models.
- Individual feature displays use reference-profile sensitivity, not SHAP or
  a causal explanation.
- CSV analysis is descriptive. It will not infer the meaning of an unmapped
  target or generate a statistic for an unsupported question.
- The endpoint has size and row/column limits, but the existing free
  serverless runtime is not a general-purpose large-dataset processing
  service. Files over these bounds need to be reduced locally before upload.
- The public endpoint has no authentication or tenant isolation. Do not send
  real customer PII or confidential records.

The current implementation and release-gate evidence are recorded in
[`V4_COMPLETION_REPORT.md`](V4_COMPLETION_REPORT.md). Do not mark a release
complete from a local build alone; provider-confirmed preview and production
deployments are separate evidence.

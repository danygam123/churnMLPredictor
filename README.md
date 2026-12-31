# C.R.A.M. V4

Customer Retention Analysis & Modeling is a chat-first research workspace for telecommunications, banking and financial services, and e-commerce and retail.

## Start here

The landing page opens with a conversational composer, suggested questions, CSV import, and a sample library. Select a sample to open the analytical workspace alongside the chat. Conversations and loaded files remain in the current browser page's memory and are cleared on reload.

## Supported tasks

| Industry | Task | Availability |
| --- | --- | --- |
| Telecommunications | UCI Iranian Churn | Research prediction and explanations |
| Telecommunications | Historical telecom champion | Historical record only, source rights unresolved |
| Banking and financial services | Term-deposit campaign uptake | Research prediction and explanations |
| Banking and financial services | Credit-card attrition | Historical record only, source rights unresolved |
| E-commerce and retail | 90-day repeat purchase | Research prediction and explanations |
| E-commerce and retail | 90-day gross revenue | Research forecast and explanations |

Campaign uptake and attrition are different outcomes. Repeat purchase and gross revenue are different outcomes. The revenue forecast covers 90 days and does not estimate lifetime value or profit.

## Workflows

Describe a customer, choose the matching task when prompted, review the extracted fields, and run the prediction. Correct fields or ask follow-up questions about the result. Missing fields remain visible and the model's fitted preprocessing handles missing inputs where the minimum observed-field requirement is met.

Import a CSV and explicitly select its task, or choose a documented UCI sample. Review column mappings before scoring. The workspace provides data quality, outcome summaries, segment comparisons, distributions, associations, customer predictions, and model information. Dataset prediction batches support up to 1,000 rows. Larger files can still be profiled within the CSV limits.

Local contributions use approximate interventional Shapley values against a fixed reference. Global importance uses held-out permutation importance. One-at-a-time sensitivities are available separately. These describe model behavior and do not establish causal effects.

The analyst uses deterministic parsing and bounded analytical operations. Unsupported questions receive a clear response. No paid language model is required.

## Local development

Use Node.js 22 or newer and the Python version specified in `vercel-app/.python-version`.

```powershell
python -m pip install -r vercel-app/requirements.txt -r vercel-app/backend/requirements.txt
Set-Location vercel-app
npm ci
npm run typecheck
npm run test
npm run build
npm run test:e2e
```

The browser test runner starts the local application and Python handlers. Install the matching Playwright Chromium browser before running it. The test runner accepts a `PYTHON` environment variable for the Python executable. `npm run dev` alone serves the frontend. Vercel's local development environment can also serve the Python functions.

The Vercel project root is `vercel-app`. The existing Preview deployment uses Next.js and Python serverless functions. No additional hosted API, database, paid model provider, or billing activation is required for this implementation. Production requires a separate authorization.

## Research and privacy limits

Use synthetic or appropriately prepared research data. Avoid uploading confidential or sensitive customer data. The current workspace has no verified user or tenant boundary. CSV content is sent to the application for analysis and kept in the browser's page memory while the workspace is open.

Historical test metrics do not establish performance on a new population. See [dataset provenance and model cards](docs/V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md), [architecture](docs/V4_ARCHITECTURE.md), and [testing and deployment](docs/V4_TESTING_DEPLOYMENT_AND_LIMITATIONS.md).

## Local screenshots

![Chat landing](docs/images/v4-chat-landing.png)

![Dataset workspace](docs/images/v4-dataset-workspace.png)

The screenshots show the locally built application. Preview verification status is recorded in the completion report.

[Completion report](docs/V4_COMPLETION_REPORT.md)

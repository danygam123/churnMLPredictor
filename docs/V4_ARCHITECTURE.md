# C.R.A.M. V4 architecture

V4 adds one industry studio to the existing C.R.A.M. application. The studio
uses the existing Next.js frontend, the Vercel Python serverless route shape,
and the same local FastAPI adapter used by the rest of the application. It
does not add a database, a background worker, or a paid provider.

## Request path

```mermaid
flowchart LR
  U[Industry Studio in browser] -->|same-origin JSON| A[/api/intelligence]
  A --> V[Industry registry and validation]
  V --> E[Customer extraction or profile validation]
  V --> M[Industry model adapter]
  V --> D[Bounded CSV analysis]
  M --> T[Preserved telecom champion]
  M --> B[Bank term-deposit research model]
  M --> R[Retail 90-day repeat-purchase model]
  M --> S[SaaS: prediction unavailable]
  D --> O[Structured facts, caveats, and chart data]
  E --> O
  T --> O
  B --> O
  R --> O
  S --> O
  O --> U
```

`vercel-app/ml/industry_registry.py` defines `IndustrySpec` and `FieldSpec`
records. Each industry has an identifier, display name, task list, its own
fields, validation bounds/options, minimum observed-field count, model status,
target wording, and warnings. Banking and retail model cards are loaded from
the JSON files beside their serialized pipelines. The registry reports an
unavailable model as `null`; it does not invent a placeholder probability.

`vercel-app/ml/industry_intelligence.py` implements deterministic customer
text extraction, schema validation, prediction, model-card assembly, CSV
profiling, and the bounded descriptive-analysis operations. It is shared by
the Vercel endpoint and the local FastAPI route. The existing `/api/score`,
guided interview, portfolio, and model-performance flows remain in place.

## Customer profiles and results

Each profile value carries `value`, `status`, and `origin`. The supported
statuses include explicit, approximate, estimated, unknown, invalid, and
contradictory. Invalid and contradictory values block scoring. Missing values
are visible to the caller; the two new model pipelines use their documented
median imputation when enough fields are present. A missing field is not
silently turned into an observed customer fact.

The extraction path uses bounded aliases and deterministic numeric, category,
and yes/no patterns. It is not an LLM extraction call. Extracted fields are
returned for user review and editing before the prediction request.

The shared result contract can include industry, task, prediction,
probability, model and dataset versions, test evaluation metadata, data
completeness, warnings, one-at-a-time reference sensitivities, recommendations,
and execution time. Model probabilities describe the task label in the
training data. They are not confidence in an individual customer, proof of
causality, or evidence that an intervention will work. The visible binary
label uses a fixed 0.5 display threshold; the bank model's low recall at that
threshold is documented in the model card.

For bank and retail models, each feature sensitivity is the change from a
stored reference profile after changing one input at a time. This is not SHAP,
a causal effect, or a substitute for external validation. Telecom explanation
continues to use the existing engine's one-at-a-time sensitivity signals.

## Industry status

| Industry | Registered task | Current status |
| --- | --- | --- |
| Telecommunications | Existing C.R.A.M. churn score | Existing champion and current behavior are preserved. No V4 retraining occurred because the champion's exact source lineage and rights are unresolved. |
| Banking and financial services | UCI campaign term-deposit adoption | Independently evaluated research model. It is not bank attrition, creditworthiness, eligibility, or lending. |
| E-commerce and retail | Repeat purchase in the next 90 days | Independently evaluated research model built from a time-bounded cohort from one historical UK retailer. It is not churn, lifetime value, or a general retail benchmark. |
| SaaS | Subscription, renewal, usage, and expansion review schema | Profile and dataset analysis work; customer prediction is unavailable because no suitable real-customer outcome dataset with verified reuse rights passed evaluation. Synthetic practice data is not presented as industry validation. |

## Dataset analysis

Uploaded CSV text is accepted up to 3.8 MB, 10,000 rows, and 100 columns.
Duplicate or invalid headers are rejected. The profile reports column types,
missingness, duplicates, possible identifiers, and target candidates without
returning sample customer values.

The user can map outcome, positive label, segment, and industry attributes.
The question router supports a dataset summary, one-column distribution,
target rates by segment, and descriptive feature association with a mapped
target. Group comparisons suppress groups with fewer than three rows. Each
operation returns computed facts and actual chart data. Unsupported questions
return `cannot_answer`; they do not trigger arbitrary Python or SQL execution.
Warnings identify invalid mapped values and a target column also mapped as a
feature. Associations are descriptive only.

## Local development and deployment shape

`POST /api/intelligence` uses the Vercel Python handler in production and the
same in-process function through FastAPI in local tests. The Vercel function
has a 30-second limit and explicitly includes `models/industry/*`. The
training-only `openpyxl` pin lives in `requirements-training-v4.txt`; it is
not added to the production Python dependency set.

The browser holds a profile or selected CSV in view state. Requests are
processed in memory and the V4 code does not write request data to an
application database or log request bodies. This is not a claim about the
hosting provider's independent transport or operational handling. Avoid
uploading identifiers or sensitive customer information.

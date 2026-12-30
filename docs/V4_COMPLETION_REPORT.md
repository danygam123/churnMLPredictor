# C.R.A.M. V4 completion and release report

**Report date:** 2026-12-30 UTC; **Branch:** `codex/cram-v4-platform`
**Release classification:** **V4 INCOMPLETE**

## Executive summary

The V4 industry studio, shared industry registry, customer text extraction,
profile validation, banking and retail research models, and bounded CSV
analysis are implemented locally. The existing telecom champion and prior
application flows are preserved. SaaS prediction is explicitly unavailable.
All locally available Python, frontend, type, build, and browser tests passed.

This is not a complete V4 release. The four industries do not yet provide the
full independently validated task coverage requested: the bank model predicts
term-deposit campaign uptake rather than attrition, retail predicts a narrow
90-day repeat-purchase outcome rather than lifetime value, the telecom
champion's exact training-file rights remain unresolved, and SaaS has no
rights-cleared real-world outcome model. The dataset analyst is a grounded,
single-request fixed-operation assistant rather than a multi-turn analyst.
The branch is published with an open, unmerged [V4 pull request
#2](https://github.com/danygam123/churnMLPredictor/pull/2). Its Vercel Preview
is ready and the Industry Studio, registry API, banking scoring, and retail
scoring were observed working with synthetic inputs. Three GitHub Actions
checks were still queued at the last status read; Vercel Preview deployment and
feedback checks succeeded. The existing Production application was not
changed.

## Implemented architecture and behavior

- Added a shared customer-profile envelope with per-value origin and status,
  including explicit, approximate, estimated, unknown, invalid, and
  contradictory values.
- Added a central industry registry with separate field schemas, aliases,
  bounds/options, supported tasks, model state, warnings, and model cards.
- Added one same-origin Vercel API and matching local FastAPI operations for
  registry lookup, extraction, validation, scoring, CSV profile, and bounded
  dataset questions.
- Customer descriptions use deterministic field patterns. The returned
  profile is editable and may include up to three clarifying questions. This
  is not an LLM extraction service.
- CSV questions select fixed summary, distribution, mapped-target group-rate,
  or feature-association operations. Results are computed from the submitted
  file and include chart-ready facts and caveats. Unsupported questions return
  `cannot_answer`; arbitrary code and SQL are not executed.
- Dataset input is limited to UTF-8 CSV, 3.8 MB, 10,000 rows, and 100 columns.
  The JSON request limit is 4.5 MB. Raw rows are not returned in API results.
- Dataset mapping warns when an outcome column is also mapped as a feature.
  Small groups are suppressed. Dataset comparisons are descriptive, not
  causal.
- Model inference checks artifact hashes against metadata. Missing fields,
  approximate values, unsupported industries, and model loading failures have
  explicit status/warning paths.
- Model feature displays are one-at-a-time reference sensitivities, not SHAP
  explanations or causal effects. Recommendations are review prompts, not
  evidence an intervention will work.
- The existing Next.js application keeps its prior pages and adds the
  responsive Industry Studio with profile and dataset workflows.

## Industry-by-industry status

| Industry | Implemented and tested | Remaining validation / scope limit |
| --- | --- | --- |
| Telecommunications | Existing champion and behavior remain available; industry-specific schema and profile extraction are registered. | Exact champion training-file lineage and reuse rights are unresolved. No V4 retraining or artifact replacement was done. |
| Banking | UCI campaign term-deposit adoption model; versioned artifact, registry card, scoring, and reference-profile sensitivities. | This is not bank attrition, creditworthiness, eligibility, lending, or a causal model. Held-out recall at 0.5 is 18.15%; no operating policy is recommended. |
| E-commerce and retail | UCI Online Retail time-window cohort; 90-day repeat-purchase model, metadata, scoring, and sensitivity display. | One historical UK retailer only. Not churn or lifetime value; no external or prospective validation. |
| SaaS | SaaS schema, profile extraction, validation, CSV profiling, and descriptive dataset questions. Unavailable prediction state is surfaced. | No suitable rights-cleared real-world customer-outcome dataset was verified, so no predictive model is shipped. Synthetic practice data is not treated as validation. |

## Dataset provenance and model results

The two new models use the UCI Bank Marketing and UCI Online Retail datasets,
both documented as CC BY 4.0 with publisher, source URL, DOI, access date,
source hash, target definition, missingness, preprocessing, split, artifact
hash, and attribution in
[`V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md`](V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md).
Raw datasets are ignored under `data/raw/` and are not committed.

- **Banking:** 45,211 source records; 7 campaign fields; stratified 60/20/20
  split; model selection by validation PR-AUC; test PR-AUC 0.3799 versus a
  0.1170 positive-prevalence baseline; ROC-AUC 0.7577; recall 0.1815 at 0.5.
- **Retail:** 541,909 source rows, reduced to 2,787 eligible customers for a
  one-customer-per-row time-window target; 60/20/20 customer-level split;
  test PR-AUC 0.8295 versus 0.6183 prevalence baseline; ROC-AUC 0.7300;
  recall 0.7507 at 0.5.
- **Telecommunications:** existing model retained; no new artifact or claim
  about its unresolved source lineage.
- **SaaS:** no customer-level prediction artifact.

Model metadata includes deterministic seed, split sizes, candidate selection,
metrics, calibration bins, test permutation importance, reference profile,
source hash, and artifact hash. The complete numeric metrics are in the
provenance report.

## Missing-data, extraction, and analyst limits

Profile extraction marks missing inputs and does not turn them into observed
facts. Invalid or contradictory values block scoring; approximate and
estimated values remain identified and receive an uncertainty caveat. Bank
and retail pipelines use documented train-fitted median imputation when
enough profile fields are present. That does not quantify per-customer input
uncertainty or establish external performance.

Dataset analysis reports missingness and permits explicit outcome, positive
label, group, and industry-field mapping. Its text router is deterministic
and single-turn. It executes actual bounded pandas operations and returns
grounded results, but it does not maintain conversational follow-up context,
select arbitrary tools, or provide an LLM analyst. No generated text is
presented as a statistical result.

## Security and privacy

- V4 validates industry fields, request types, CSV headers, dimensions,
  mappings, and size limits. Errors avoid echoing submitted values.
- Uploads are processed in memory by the app code; no V4 customer-data
  database or raw-body logging was added. Hosting-provider operational
  handling is outside that application-level claim.
- The endpoint has no authentication or tenant isolation. Do not upload real
  customer PII or confidential records.
- The full installed local dependency audit found Pillow 13.0.0 with
  moderate CVE-2026-137940 and no patched version listed by the advisory.
  The issue is in image math on crafted TIFF data; V4 accepts CSV and does not
  call that API. Pillow is not directly pinned in the Vercel requirements.
  Direct pinned production requirements showed no known vulnerabilities, but
  a full transitive audit did not complete, so production dependency closure
  remains to be checked. This advisory is recorded, not silently waived.
- `npm audit --audit-level=high` and `npm audit --omit=dev
  --audit-level=high` each reported zero vulnerabilities. `pip check` found no
  broken installed requirements.

See [`V4_API_PRIVACY_AND_SECURITY.md`](V4_API_PRIVACY_AND_SECURITY.md) for
request contracts and specific boundaries.

## Verification results

| Check | Result |
| --- | --- |
| Full Python suite | 155 passed. Existing deprecation/runtime warnings remain; no failures. |
| V4 backend API tests | 15 passed (included in the full Python suite). |
| Frontend unit tests | 28 passed across 4 files. |
| TypeScript | `npm run typecheck` passed. |
| Production frontend build | `npm run build` passed. |
| Browser E2E | 17 passed, including banking profile scoring, mapped CSV group rates, and existing settings flow. |
| Reproducible model training | Both new artifacts rebuilt; metrics and artifact hashes remained stable. |
| Python requirements health | `pip check` passed. Direct production and training requirement audit with dependency resolution disabled reported no known vulnerabilities. |
| npm dependency audit | Full and production-only audits reported zero vulnerabilities. |
| Performance smoke | Local 10,000-row profile max 65.2 ms; mapped target/group query max 49.5 ms. Bank and retail inference medians were 35.4 ms and 13.8 ms across 10 calls; first bank call included lazy loading. These are local observations, not a Vercel SLA. |
| Diff formatting | `git diff --check` passed. |

The full Python dependency-resolution audit for the Vercel requirements did
not complete within the run window and was interrupted. No result is claimed
for that check.

## Documentation and integration

V4 architecture, provenance/model cards, API/privacy/security, test and
deployment limits, and this report are documented. The root README links to
those reports. `requirements-training-v4.txt` keeps `openpyxl` in the local
training environment and out of the Vercel direct requirements. `.gitignore`
now ignores all `data/raw/` training files.

The working branch is `codex/cram-v4-platform`, based on the repository's
local development history. It is pushed to `origin` and has the open, unmerged
[C.R.A.M. V4 pull request #2](https://github.com/danygam123/churnMLPredictor/pull/2).
The Vercel Preview URL observed for the branch is
<https://churn-ml-predictor-git-codex-d3042f-dannygam220-2268s-projects.vercel.app/>.
Its Industry Studio registry and API loaded, and synthetic banking and retail
profiles returned the expected model results. On the last GitHub status read,
the Python, frontend, and local-MLflow Actions jobs were queued; the Vercel
Preview deployment and Vercel Preview Comments checks had succeeded. Remote CI
is therefore not yet complete. Production remains the existing application at
<https://churn-ml-predictor.vercel.app/>; no V4 Production deployment was
attempted. The working tree also contains a user-owned, untracked
`infra/deferred/` tree. It is intentionally excluded from this V4 change.

## Release-gate assessment

| Requirement | Status | Evidence / reason |
| --- | --- | --- |
| Unified hybrid architecture and shared customer representation | Implemented locally | Registry, profile envelope, API, and result contract are in the V4 Python modules. |
| Industry registry and separate schemas | Implemented locally | Four industry specs and validation metadata; covered by Python and UI tests. |
| Telecom intelligence | Preserved, rights gate open | Existing champion remains; no V4 retraining because lineage and reuse rights are unresolved. |
| Banking intelligence | Partially implemented | Validated product-adoption research model; no attrition model. |
| Retail intelligence | Partially implemented | Validated repeat-purchase model; no lifetime-value model. |
| SaaS intelligence | Partially implemented | Profile and descriptive analysis work; predictive model unavailable pending suitable data. |
| Dataset rights and provenance | Implemented for new datasets | UCI provenance and CC BY 4.0 attribution are documented. Telecom lineage remains unresolved. |
| Industry feature engineering and independent model validation | Partial | Two new models independently evaluated; telecom is preserved; SaaS has no model. |
| Natural-language profile extraction and correction | Implemented locally | Deterministic extraction, editable values, statuses, and clarifying questions. |
| Missing-data and approximation handling | Implemented with limits | Missingness/statuses are explicit; approximate values are flagged; model imputation is documented. |
| Dataset upload, mapping, statistics, and charts | Implemented locally | Bounded CSV profile and fixed computed operations; unit and E2E covered. |
| Conversational analyst with real tool execution | Partial | Fixed-operation, grounded single-turn analyst works; no multi-turn context or flexible conversational tool selection. |
| Explainability and recommendations | Partial | Reference sensitivities and qualified review prompts; not causal and not available as every requested industry technique. |
| Model and dataset version management | Implemented for new artifacts | Model IDs/versions, source metadata, metrics, and artifact hashes. No V4 telecom artifact. |
| Frontend integration and responsive layout | Implemented and Preview verified | Industry Studio, registry API, and synthetic banking and retail scoring were observed in the Vercel Preview. |
| Unit and integration tests | Passed locally | Python and Vitest results above. |
| End-to-end tests | Passed locally | 17 Playwright journeys passed against local app/API harness. |
| Security validation | Partial | Request boundaries and dependency checks documented; moderate Pillow advisory has no fix listed; full Vercel transitive audit incomplete; no auth/tenant boundary. |
| Performance validation | Local smoke only | Bounded local measurements; no deployed Preview runtime measurement. |
| Documentation | Implemented locally | README and five V4 reports, including this report. |
| Git integration and dedicated V4 PR | Complete, unmerged | Branch is pushed and [PR #2](https://github.com/danygam123/churnMLPredictor/pull/2) is open. Three GitHub Actions checks remained queued at the last status read. |
| Verified V4 Preview | Verified | Vercel Preview loaded; registry, banking score, and retail score were exercised with synthetic inputs. |
| Production publication | Not complete | Must remain gated; existing Production was not modified. |

## Next release gates

1. Resolve telecom champion training-file lineage and reuse rights or replace
   it only with a separately validated compatible model.
2. Verify an appropriate real-world SaaS outcome dataset and train/evaluate a
   model, or keep SaaS prediction unavailable until one is available.
3. Add validated bank attrition and retail lifetime-value workflows if those
   required objectives remain in scope; the present models make different,
   explicitly named predictions.
4. Run and record a complete resolved production dependency audit and recheck
   CVE-2026-137940 for an upstream fix.
5. Finish and review remote CI on the open V4 pull request.
6. Reassess every release gate against the Preview. Production may only be
   considered after the product, dataset-rights, security, budget, and
   deployment gates are satisfied.

**Final classification: V4 INCOMPLETE.** The V4 PR is open and the Preview has
been verified, but key industry targets, complete dependency verification,
and remote CI remain outstanding. Production publication is still gated.

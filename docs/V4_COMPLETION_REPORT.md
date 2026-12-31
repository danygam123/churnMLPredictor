# C.R.A.M. V4 completion and release report

**Classification** — **V4 INCOMPLETE**

The V4 branch contains the Industry Studio and the additional research tasks described below. Production remains unchanged. The original telecom champion has unresolved lineage, the card attrition source lacks a documented prospective cutoff and original institution, and SaaS prediction remains unavailable. The requested security verification has not been completed for this pass. These open gates prevent a Production release.

## Scope and prior implementation

The original V4 request called for four industry workflows, grounded conversational analysis, explainability, documented datasets, tests and a zero-cost release. The starting branch already had a shared registry, editable profiles, deterministic extraction, a single-turn CSV analyst, the existing telecom champion, a bank campaign adoption model and a retail repeat-purchase model. SaaS had descriptive tools and an unavailable prediction status.

## Changes in this pass

- Added separate telecom churn and bank card attrition research models. The original champion and campaign task remain available.
- Added a 90-day gross retail revenue forecast and retained the repeat-purchase task. The forecast is not a lifetime-value estimate.
- Added task selection and a description-based task finder. The API and interface carry the selected task through profile extraction, scoring and dataset analysis.
- Added customer follow-ups for explanations, missing fields and corrections. Dataset follow-ups reuse the current mapping and data for supported questions.
- Added approximate interventional Shapley contributions against a fixed reference, alongside the existing one-at-a-time sensitivities and global permutation importance.
- Added pinned source hashes and a temporary-directory rebuild comparison. Raw source files remain outside Git.

## Industry results

The full source records and artifact hashes are in the [provenance report](V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md). These are historical test results from distinct datasets. They do not establish performance on a new population.

| Task | Test rows | PR-AUC | Prior PR-AUC | ROC-AUC | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| UCI telecom churn | 630 | 0.8948 | 0.1571 | 0.9785 | 0.7692 | 0.9091 |
| Card attrition | 2,026 | 0.9245 | 0.1604 | 0.9823 | 0.8418 | 0.8677 |
| Deposit uptake | 9,043 | 0.3799 | 0.1170 | 0.7577 | 0.6076 | 0.1815 |
| Repeat purchase | 558 | 0.8295 | 0.6183 | 0.7300 | 0.7464 | 0.7507 |

The retail revenue model achieved MAE £779.44 and RMSE £5,022.62 on 558 customers, compared with median baseline MAE £1,061.44 and RMSE £6,522.48. Its test R² was 0.3971. Large values contribute to the high RMSE.

The UCI telecom model and historical champion use different features and populations. A same-customer comparison is unavailable. The bank card file is labeled CC0 by its Kaggle uploader, who attributes it to Analyttica LEAPS. Its original institution, underlying source terms and observation dates remain undisclosed. SaaS lacks a verified real-world outcome dataset with documented reuse rights. No SaaS predictive artifact was created.

## Analysis behavior

The studio extracts supported attributes with deterministic patterns, marks approximate and missing values, and asks for clarification when needed. Users can edit values before scoring. Follow-ups can recompute a model with an explicitly supplied correction. Dataset questions use bounded operations for summaries, distributions, group rates and associations. Unsupported questions return an explicit status. A reference explanation and a model scenario cannot establish an intervention effect.

The application processes CSV text for the request and keeps the selected file and recent conversation in browser state. Avoid real customer PII and confidential records. The public endpoint has no verified user or tenant boundary.

## Verification

- Functional Python run passed 156 tests with 7 excluded.
- Frontend unit tests passed 29 tests. TypeScript and the production build passed.
- Rebuild comparison reproduced the selected candidates and numeric test metrics for all five registered models. The three new artifact hashes matched. The two previously published artifacts retained their original bytes, while their rebuilt hashes differed.
- Chromium passed 17 functional journeys, including the new telecom, banking, retail and SaaS paths. Two journeys were excluded from this local run.
- Commit `fa7a63e` completed the GitHub checks for Python, frontend, browser integration, backend and container, local MLflow and Vercel Preview Comments. Vercel reported a successful deployment.
- An unauthenticated visit to the [branch Preview](https://churn-ml-predictor-git-codex-d3042f-dannygam220-2268s-projects.vercel.app/) reached the Vercel login page. The connected browser session failed, so the new Preview's application flows were not verified there. Local browser results do not establish live behavior.

## Release status

The existing [PR #2](https://github.com/danygam123/churnMLPredictor/pull/2) remains open on `codex/cram-v4-platform`. The user-owned `infra/deferred/` directory remains excluded. Production has not been deployed. Release requires the remaining dataset and verification gates to be resolved. An authorized Vercel session is needed to verify the new Preview's application flows.

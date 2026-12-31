# C.R.A.M. V4 completion report

## Classification

**V4 INCOMPLETE**

The chat-first product and three-industry workflows are implemented and locally verified. The historical telecom champion and credit-card attrition artifacts remain excluded because their source rights could not be established. The requested security and dependency verification is incomplete. Production remains unchanged.

## Product changes

### Research workspace redesign

The workspace uses a restrained ink palette, a teal accent, and a consistent spacing and type scale. The landing view pairs the workspace introduction with a labeled held-out benchmark and its 0–1 scale. The benchmark is read from the model registry and omitted if unavailable. The visual refinement draws on [Unslop by Damir Sokolovsky](https://heydamir.design/unslop), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Prediction cards lead with the model output. The dataset overview leads with the record count and groups supporting quality measures beneath it. The chat, sample library, CSV import, and analytical panels remain available on desktop and mobile.

Local browser screenshots show the [desktop workspace](images/v4-illuminated-workspace.png), [mobile workspace](images/v4-illuminated-mobile.png), and [dataset tools](images/v4-glass-dataset.png). They were captured from the local build.

The visual update passed TypeScript, the production build, 28 frontend tests, and six local Chromium journeys.

The landing page centers on the analyst composer, suggested questions, CSV import, and a documented sample library. A session conversation list lets users return to earlier work while the page remains open.

Individual analysis routes a request to a task, extracts a reviewable profile, and calls the registered model. Users can correct fields, recompute, and ask contextual follow-ups. Missing values remain visible. Model preprocessing handles missing inputs when a task has enough observed fields.

The dataset workspace keeps chat available alongside quality, mapping, exploration, customer prediction, and model information panels. Compatible rows can be scored and opened for local explanations. Dataset questions use bounded analytical operations. Revenue summaries use GBP units.

## Industry and model status

| Industry | Task | Status |
| --- | --- | --- |
| Telecommunications | UCI Iranian Churn | Served research model |
| Telecommunications | Historical champion | Excluded from serving and training |
| Banking and financial services | Term-deposit campaign uptake | Served research model |
| Banking and financial services | Credit-card attrition | Historical record only |
| E-commerce and retail | 90-day repeat purchase | Served research model |
| E-commerce and retail | 90-day gross revenue | Served research forecast |

The historical deployable artifacts and related example rows were removed from the application and retained in a local backup outside the committed files. The original historical records remain in Git history. No historical artifact is retrained or promoted by the V4 training script.

## Data and explanations

The three UCI sources state CC BY 4.0. The sample extracts include attribution and source links. The [provenance report](V4_DATASET_PROVENANCE_AND_MODEL_CARDS.md) records source evidence, limitations, and held-out metrics.

The legacy telecom feature names resemble a BigML example. The exact training lineage and reuse terms remain unverified. The card upload is labeled CC0 by its uploader and attributed to Analyttica LEAPS. The original institution, underlying terms, and observation timeline remain unverified.

Local feature contributions use approximate interventional Shapley values against a fixed reference. The model panel shows held-out permutation importance and performance metrics. One-at-a-time sensitivities are shown separately. These calculations describe model behavior and do not establish causal effects.

## Local verification

- 25 selected Python functional tests passed, with four tests in the selected files excluded by the functional selection.
- 25 selected frontend tests passed.
- TypeScript and the Next.js production build passed.
- Six Chromium journeys passed, including desktop, mobile, sample workflows, CSV import, scoring, and explanations.
- Four UCI models were rebuilt in a temporary directory. Candidate selection and numeric metrics matched for all four. Two serialized artifact hashes matched exactly and two differed across environments.
- A further selected Python run passed 47 tests, with 53 historical tests skipped and 10 deselected. The withdrawn V2 champion and sample are required by those historical tests. Their exclusions are recorded in the test setup. Current V4 model and workspace coverage remains active.

The requested security and dependency verification was not completed. The local results do not establish that the full requested verification gate passed.

## Preview and release

The implementation is on [PR #2](https://github.com/danygam123/churnMLPredictor/pull/2), on branch `codex/cram-v4-platform`. The product implementation is commit `dace6a2` and the historical test update is commit `33cddbc`.

The [CI run for `33cddbc`](https://github.com/danygam123/churnMLPredictor/actions/runs/53028401667) passed frontend and local MLflow checks. The Python test step failed, so the backend/container and browser jobs were skipped. The public job page requires sign-in to view the detailed log, and the public annotation only reports exit code 1. The complete CI gate remains unverified.

Vercel reported [deployment ready](https://vercel.com/dannygam220-2268s-projects/churn-ml-predictor/B9jx49AR7ELMR8MZAYh4S4D4JDv9) for [the Preview](https://churn-ml-predictor-git-codex-d3042f-dannygam220-2268s-projects.vercel.app). An unauthenticated request redirected to Vercel sign-in. The live application journeys therefore remain unverified.

The screenshots below show the locally built application. They do not establish live Preview behavior.

![Local chat landing](images/v4-chat-landing.png)

![Local dataset workspace](images/v4-dataset-workspace.png)

If Preview requires sign-in, open the deployment link while signed in to an authorized Vercel account. Confirm the landing page and mobile layout, open each sample, review its mapping, score a compatible row, expand its local contributions, and ask a follow-up. Import a synthetic CSV and check a segment comparison. Record the deployment commit and results.

Production was not deployed or changed. PR #2 remains open for review. The user-owned `infra/deferred/` files remain untouched. No paid service, trial, billing activation, or additional hosted API was introduced.

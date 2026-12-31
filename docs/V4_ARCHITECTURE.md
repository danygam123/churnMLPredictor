# V4 architecture

## Workspace

The landing page opens the analyst composer. The user can start a conversation, select a documented sample, or import a CSV. The in-page session list retains conversation state while the page is open. Loading a dataset starts a separate conversation when the current one already contains messages.

The contextual dataset panel contains overview and quality information, column mapping, exploration tools, compatible customer predictions, and model information. Selecting a scored row opens its individual prediction and explanation in chat. The panel remains accessible from the workspace header on desktop and mobile.

## Analytical operations

The Next.js client sends explicit actions to `/api/intelligence`. The Python registry binds each task to its own industry, feature schema, outcome definition, and model metadata. The deterministic extractor marks missing, approximate, invalid, and contradictory values. Users can correct the profile before scoring.

Dataset queries perform bounded calculations over the selected CSV and mapping. The available operations cover summaries, missingness, distributions, group outcomes, and associations. Customer batch predictions require a compatible registered task and distinct mapped input columns. Rows with invalid or insufficient inputs are skipped and counted. The batch limit is 1,000 rows.

## Explanations

Individual explanations use 16 paired feature orders and one fixed reference profile. The approximate Shapley contributions add to the difference between the reference and model output. Separate one-at-a-time sensitivities compare one feature against the reference. Held-out permutation importance summarizes global model behavior. All three methods depend on the model and reference data and do not establish causation.

## Model boundaries

The four served tasks use documented UCI sources. The historical telecom champion and credit-card attrition model are excluded from serving and training because their underlying source rights remain unresolved. Their historical evaluation records are described in the provenance report. No cross-task score comparison is implied.

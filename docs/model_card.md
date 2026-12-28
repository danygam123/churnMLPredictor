# C.R.A.M. churn model card

## Purpose and intended use

The model estimates churn probability for a record shaped like the telecom
research dataset described below. It is for research and demonstration of ML
engineering and review prioritization. It is not an automated customer decision
system. The dataset's rights are unresolved; this card is not a rights or use
clearance.

## Data and inputs

The existing V2 champion is a HistGradientBoosting pipeline trained on 3,333
records from the current local split files. A Kaggle listing investigated for
those files reports license `Unknown`; their source/use rights and lineage
remain unresolved. The project owner identifies the Mendeley v1 business
customer CSV as the original historical C.R.A.M. dataset, and its file hash is
verified, but its different schema and row count do not trace it to the
current champion. Rights for new training and derived-model distribution have
not been established. The champion uses 13 customer details: account
length, two plan indicators, voicemail messages, call minutes/calls across day,
evening and night, international minutes/calls, and customer-service calls.
Usage charges are derived by the preserved preprocessing pipeline.

## Model and decision semantics

The serving artifact is `vercel-app/models/champion_churn_model.joblib`; its
metadata is `vercel-app/models/model_metadata.json`. The separate held-out
evaluation artifact is `champion_model_evaluation.joblib`. The model is
uncalibrated because the prior calibration comparison did not justify applying
a calibration transform. The binary label uses 0.50. Risk bands are separate
and session-adjustable. The identifier returned by `/models` is a SHA-256
content hash of the served joblib artifact.

The recorded metadata lists 3,333 records, 483 churn outcomes and a 14.49% churn
rate. Historical held-out results in the metadata/report should be interpreted
as evaluation on this dataset only, not as evidence of transfer to another
population. The V3 work does not retrain or alter protected model artifacts.

## Explanations and decision support

Local SHAP explanations use the existing fixed reference population and explain
model behavior, not causation. Retention rules are transparent hypotheses for
human review. What-if simulation recalculates model predictions on modified
inputs; it does not estimate the causal effect of an intervention.

## Monitoring limits

The current session can be evaluated on labeled uploaded data when both outcome
classes are present. Precision, recall, F1, ROC-AUC, PR-AUC, Brier score and the
confusion matrix are computed at 0.50. Without new labels, accuracy change
cannot be inferred. Feature PSI is a screening signal against an 80-row bundled
benchmark sample, not a formal production drift baseline; its 0.10/0.25 watch
levels are heuristics.

## Limitations

- Current champion files have unresolved upstream lineage and rights. The
  separately identified Mendeley historical source has unresolved personal
  data and underlying-rights questions and is not the champion's training file.
- The raw charge columns differ from the serving charge formulas by one cent in
  a documented subset of cells. See the V3.5 provenance report.
- A score can be less dependable when several inputs are missing or invalid.
- The sample reference is small.
- There is no ground-truth feedback pipeline or durable production monitoring
  history.
- Probabilities, rule priorities, SHAP attributions and scenario deltas do not
  prove that a retention action works.
- Do not use the output as the sole reason to contact, price, or treat a real
  customer.

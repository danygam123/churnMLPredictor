# C.R.A.M. V4 architecture

Industry Studio extends the existing Next.js application and Python handlers. The registry in `vercel-app/ml/industry_registry.py` defines each task, its fields, outcome, model card and limits. The same task identifier travels through extraction, validation, prediction and CSV analysis. The existing telecom champion remains available as a separate task.

`vercel-app/ml/industry_intelligence.py` implements deterministic field extraction, validation, scoring and bounded analysis. A task finder suggests matching tasks and asks the user to choose when a description is ambiguous. The user can edit any extracted field. Missing values remain marked, and invalid or contradictory values prevent scoring. Approximate values retain their status.

Registered models return either a class probability or a 90-day revenue estimate. Individual explanations use 16 paired feature orders against a fixed reference to approximate interventional Shapley contributions. Contributions sum to the difference between reference and output. The studio also displays one-at-a-time sensitivities separately. Global permutation importance describes changes in held-out performance. All three depend on the model and data and cannot establish causation.

Customer follow-ups can explain the output, list missing details, or apply a stated correction and rescore. Dataset follow-ups retain the current mapping and recent turns in browser memory. The router supports summaries, distributions, group rates and target associations. Unsupported questions return a clear status. It uses no language-model service.

The application accepts CSV text up to 3.8 MB, 10,000 rows and 100 columns. The studio flags possible identifiers and target leakage. Group rates omit groups with fewer than three known outcomes. Dataset analysis returns aggregate results. Model cards link to the source records and show held-out evaluation.

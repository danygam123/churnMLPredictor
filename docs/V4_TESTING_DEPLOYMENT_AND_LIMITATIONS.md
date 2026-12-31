# V4 testing and deployment

## Local checks

Run the frontend unit tests, TypeScript checks, production build, and browser journeys from `vercel-app`. The browser runner starts the actual Next.js application and Python intelligence handler. Functional tests cover task routing, profile corrections, sample selection, CSV import, dataset queries, scoring, explanations, and mobile navigation.

Run the V4 Python tests from the repository root. The workspace tests compare batch and individual predictions for each documented sample and check the additive explanation values.

Training reproducibility can be checked with `python scripts/verify_v4_training_reproducibility.py` after placing the documented UCI files under `data/raw`. The script uses a temporary output directory and compares selected candidates and numeric metrics. Serialized hashes may differ across environments. The historical models are excluded from training.

## Deployment

The existing Vercel project uses `vercel-app` as its root. The existing V4 branch and PR #2 are the review route. No Production deployment or merge is authorized for this assignment.

A successful Vercel deployment status establishes that a deployment completed. The application still needs verification in an authorized browser session if Preview access requires sign-in. See the completion report for the current commit and verification status.

## Limits

The requested security and dependency review has not been completed in this pass. No production security certification is claimed. Avoid uploading confidential or sensitive customer data. The workspace has no verified user or tenant boundary.

The application provides deterministic analytical responses and does not require a paid model API. No paid services, trials, billing activation, or new hosted API were introduced.

# V4 development and deployment

Install the Python dependencies from `requirements.txt`. Training also needs `requirements-training-v4.txt` and the source files documented in the provenance report. In `vercel-app`, run `npm ci`, `npm run typecheck`, `npm test` and `npm run build`. The Python suite uses `python -m pytest -q` from the repository root. The local browser harness runs with `npm run test:e2e` from `vercel-app` and accepts a `PYTHON` environment variable pointing to the Python executable.

The Vercel project uses `vercel-app` as its root. The Python handlers and model files live under that directory. The local FastAPI adapter supports development and browser testing. The application uses the existing Vercel deployment and requires no new paid service for Industry Studio.

The branch and its Preview are for research review. Production requires the user’s release gates to pass. The unresolved telecom champion lineage, the undisclosed origin and timing of the card dataset, and unavailable SaaS prediction remain relevant to that decision. See the completion report for the current verification status.

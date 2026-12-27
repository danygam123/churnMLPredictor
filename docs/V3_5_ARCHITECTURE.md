# C.R.A.M. V3.5 Architecture

**Production:** the existing Vercel project remains canonical. Its Next.js frontend and same-origin Python serverless functions serve the product.

**Local integration:** authenticated FastAPI is a loopback development and CI adapter. The Playwright workflow exercises the existing frontend and Vercel handler code through that local adapter. FastAPI is not separately hosted for production.

**Persistence:** the product is stateless with respect to uploaded customer rows and predictions. PostgreSQL and customer persistence are outside V3.5 scope.

**Experiment tracking:** local MLflow with SQLite metadata and local artifacts is supported and verified with synthetic data. Hosted tracking is optional only if its plan is confirmed to cost $0 and require no payment method, and the account is authorized. Local MLflow is sufficient for this release.

**Model lifecycle:** keep the current production champion. The owner-confirmed historical Mendeley source file is locally hash-verified, but it differs from the current 3,333-row champion files and is not traced to them. The Kaggle listing associated with the current files reports license Unknown; their lineage/model-use rights remain unresolved. Personal-data and underlying-rights questions also remain for the Mendeley file. The training CLIs are blocked. No new training or derived artifact upload is allowed while these gates remain unresolved.

See [V3_5_ARCHITECTURE_DECISIONS.md](V3_5_ARCHITECTURE_DECISIONS.md), [V3_5_ZERO_COST_ARCHITECTURE.md](V3_5_ZERO_COST_ARCHITECTURE.md), and [V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md](V3_5_DATASET_PROVENANCE_AND_MODEL_EVALUATION.md) for details.

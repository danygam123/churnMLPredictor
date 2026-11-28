# Security and privacy

## Data handling

Uploads and scored rows are held in browser state and request memory. C.R.A.M.
does not write customer rows, customer identifiers, or prediction records to a
database, local disk, or application logs. Session clear removes the browser
dataset. A SHA-256 upload fingerprint is returned for reproducibility; it is
not a storage key and cannot restore the upload. It is a stable unsalted digest,
so someone who already has a candidate copy of the same CSV can compare hashes.
Treat the fingerprint as potentially identifying metadata and avoid publishing
it alongside a private dataset.

The monitoring request reuses the current rows, compares aggregate feature
distributions with the bundled sample and returns only counts, PSI values,
distribution summaries and labeled metrics. The code does not retain those
rows after the request ends.

## Secrets and external providers

Gemini credentials use `GEMINI_API_KEY` or `GOOGLE_API_KEY` on the server side
only. Without a key, the restricted Analyst continues in facts-only mode.
`NEXT_PUBLIC_*` is reserved for public browser configuration; never put a key
or password in a variable with that prefix. Do not commit `.env`, `.env.local`,
or remote MLflow credentials.

## Request protections

- CSV uploads are limited to 4 MB and 10,000 rows on the Vercel app.
- FastAPI request bodies are capped at 4.5 MB; profile batches are capped at
  1,000 records and monitoring portfolios at 10,000.
- Pydantic rejects unsupported profile field names.
- FastAPI CORS defaults to local development origins only.
- API errors do not include customer records or tracebacks.

Vercel's function size, body, memory and duration settings still apply. The
application keeps its lower product-level upload cap and does not depend on
larger request-body beta settings.

## Authentication and deployment

The product is stateless and has no customer accounts or per-user server-side
data. The local FastAPI process binds to `127.0.0.1` in its documented command.
The Docker example exposes port 8000 for local development only. If FastAPI is
later exposed to the public internet, configure HTTPS, service authentication,
rate limiting, access control, and a durable secret store before routing user
traffic. No such external infrastructure is created here.

## Dependencies

The root Python requirements and frontend package lock are pinned. CI runs
`pip check`, `npm ci`, unit/integration tests, type checking, and production
builds. Docker builds are validated in GitHub Actions; Docker was unavailable
in the implementation environment, so no local image build is claimed.

# V4 API, privacy, and security notes

## Endpoints

`GET /api/intelligence` returns the industry registry, field schemas, current
model statuses, dataset definitions, model cards, and model warnings.

`POST /api/intelligence` accepts one JSON object with an `action` and, where
needed, an `industry`:

| Action | Inputs | Output |
| --- | --- | --- |
| `registry` | `{"action":"registry"}` | Same registry payload as GET. |
| `extract` | `industry`, `description` | Field-keyed profile with value status and origin, field validation, warnings, and up to three clarifying questions. |
| `validate` | `industry`, `profile` | Normalized profile, field statuses, observed/missing counts, and warnings. Unknown field names are rejected. |
| `predict` | `industry`, `profile` | A scored, insufficient-information, needs-correction, or unavailable result. No fabricated probability is returned for unavailable or invalid cases. |
| `dataset_profile` | `industry`, `csv` | Row/column counts, detected types, missingness, duplicate rows, identifier flags, target candidates, and suggested field mappings. It does not return source row values. |
| `dataset_query` | `industry`, `csv`, `mapping`, `question` | `facts_only` or `cannot_answer`, function name, computed facts, chart payload, caveats, and a SHA-256 fingerprint of the uploaded CSV. |

The Vercel function uses `Cache-Control: no-store`. Vercel and FastAPI limit
the JSON request body to 4.5 MB; CSV text is limited to 3.8 MB, 10,000 rows,
and 100 columns. The Python handler returns 400 for malformed or invalid
inputs, 413 for an oversized body, 503 when a registered model cannot be
loaded, and a generic 500 message for unexpected failures. The local FastAPI
adapter uses the same operation functions and translates validation errors to
HTTP responses.

## Input and file handling

- Only UTF-8 CSV text is accepted by dataset tools. Empty files, NUL bytes,
  malformed or duplicate column names, excessive dimensions, and stale column
  mappings are rejected.
- Customer fields are checked against registered types, category options, and
  numeric ranges. Unsupported keys are rejected; error responses do not echo
  the submitted values.
- CSV questions route only to fixed operations: summary, distribution,
  segment rate, or descriptive feature association. User text is never
  executed as Python or SQL.
- The response identifies possible high-cardinality IDs. Associations and
  aggregate rates remain descriptive. Segment groups below three rows are
  omitted from group-rate output.
- Mapping a target column as a feature returns a target-leakage caveat. The
  uploaded-dataset route does not score rows with those mappings.
- The new extraction is deterministic and has no provider call. CSV content
  is not sent to the existing Gemini analyst.

## Retention and secrets

The V4 code keeps a selected CSV in browser view state and parses request data
in memory. It does not write V4 request bodies or dataset rows to an
application database or log request-body values. It returns aggregate
information only, and no customer identifiers or raw sample rows are added
to the response. Dataset fingerprints are hashes, not reversible encryption.

The application does not ask for or configure a new secret for V4. The
separate existing AI Analyst may still use its server-side Gemini key; the key
is not required for V4 and is not exposed by the V4 registry. Hosting-provider
transport and operational processing remain governed by the provider's own
terms, so avoid uploading real personal, financial, or otherwise sensitive
customer records.

## Known security boundaries

- The public Vercel handler has no user authentication or tenant boundary. Do
  not treat the analysis endpoint as a private customer-data service.
- Memory-only application handling does not prove that every hosting-layer
  diagnostic system has zero request metadata retention. This implementation
  avoids logging raw bodies and should not receive PII.
- Limits reduce risk and cost but do not guarantee a strict CPU timeout for
  pandas operations. The Vercel function ceiling is 30 seconds. Requests that
  exceed the available runtime may fail at the platform boundary.
- `joblib` artifacts are trusted repository artifacts and are hash-checked
  against their adjacent metadata before loading. Do not load user-provided
  serialized models.
- No dedicated software-composition or dynamic security scanner has been
  configured for this change. Dependency checks and the available test suite
  are recorded in the V4 completion report; the absence of a scanner is not
  represented as a clean security audit.

## Dependency advisory observed during V4 verification

The installed local research environment contains Pillow 13.0.0 through its
Matplotlib dependency. `pip-audit` reports CVE-2026-137940, a moderate
availability issue in Pillow `ImageMath` integer division/modulo for crafted
mode-`I` TIFF pixels. The published GitHub advisory lists no patched version
at the time of this report. V4 accepts CSV text only and does not call Pillow
or `ImageMath`; the affected operation is outside the app's request path.
Pillow is not directly pinned in `vercel-app/requirements.txt`. The direct
production requirement audit found no known vulnerability, but a full
transitive resolver audit did not finish in the available run, so production
dependency closure is not claimed as fully audited. Recheck this advisory and
the resolved deployment dependency tree before release.

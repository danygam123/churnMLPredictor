# C.R.A.M. V3.5 Engineering Audit

**Updated:** 2026-12-27 UTC

## Executive finding

The current V3.5 branch preserves the existing Vercel production application and champion. The added FastAPI service is for local/CI integration, PostgreSQL is out of scope, and local MLflow is supported. The project owner identifies the Mendeley v1 CSV as the historical original C.R.A.M. dataset; its local bytes match the published file hash. Those bytes do not match or trace to the current 3,333-row champion files, whose associated Kaggle listing reports Unknown. The Mendeley file's personal-data and underlying-rights review remains open. Dataset verification stays in V3.5; training and derived-model uploads remain blocked.

## Architecture and data flow

- Production remains the existing Next.js interface and same-origin Python serverless functions under vercel-app on Vercel.
- Authenticated FastAPI runs on loopback in local E2E and CI. It is not a separate hosted production API.
- The application has no customer database or persistence for uploaded rows/predictions. PostgreSQL is outside V3.5 scope.
- Local MLflow uses SQLite metadata and local artifacts and passes synthetic tracking/registry checks. Hosted MLflow is optional only if its exact current plan is verified as $0 with no payment method and authorized account access. No hosted account was provisioned.
- The seven historical templates under infra/deferred remain untracked and untouched.

## Dataset provenance and rights

The local CSVs are split across two historical Google Drive IDs referenced in root train_model.py. Metadata-only HEAD responses returned the same byte lengths as the local files. The Kaggle record becksddf/churn-in-telecoms-dataset reports licenseName Unknown and has an empty description and file list. Its reported totalBytes does not match the combined uncompressed local sizes, and there are no per-file source hashes. The O'Reilly companion page links to similarly named BigML S3 files; HEAD requests returned 403. These links describe candidate lineage but do not prove identity or grant rights. Kaggle Terms and Community Guidelines do not resolve the uploader's authority or the underlying dataset rights.

The local verifier passed the recorded SHA-256 hashes, sizes, schema, row counts, target counts, no-null/no-duplicate checks, serving features, and metadata consistency. It also records source charge values that are one cent above serving formula values in 84 day, 62 evening, 58 night, and 13 international charge cells. The cause is not established. Local checks prove integrity and internal consistency only.

The Mendeley version-1 file listing reports one CSV, 543,753 bytes, and published SHA-256 `36509d631e29a70e4a6e01c0deef42f47d35c112ea29d94b21b67b0a2e26c523`. The local CSV has the same size and hash. It contains 8,453 rows and 14 columns, no exact duplicate rows, target counts of 7,904 No and 549 Yes, and missing values concentrated in inactive/suspended subscriber counts. It has repeated PID values and a populated `KA_name` field; no record values were copied to documentation. Its business-customer fields do not match the existing 13 consumer inputs or the serving preprocessing pipeline. The separate 3,333-row current champion files have different hashes and schema, with no reproducible lineage from Mendeley.

Both model-training entry points are now guarded. The legacy root download flag and V2 trainer stop before downloading/reading training data, fitting a model, or writing artifacts. No new dataset was fetched. The production champion and its metadata remain unchanged.

## Dependency security review

- npm audit reports zero known vulnerabilities after the PapaParse and semver fixes.
- Available Python fixes for AnyIO, Certifi, GitPython, and urllib3 are pinned in the default environment.
- LightGBM 4.7.0 has no fixed version listed for CVE-2026-92786. It was removed from requirements.txt and the local environment. The historical benchmark remains available through the optional requirements-training-lightgbm.txt file, which records the advisory and trusted-input limitation.
- Pillow 13.0.0 has no fixed version listed for CVE-2026-137940. It remains a local transitive Matplotlib dependency. Repository source does not call Pillow ImageMath. Pillow and LightGBM are absent from the Vercel runtime requirements.
- The current local audit reports Pillow; the optional manifest audit reports LightGBM. A separate comprehensive root manifest scan was interrupted while waiting on the advisory service. `pip check` passes.

## Verification

The current Windows worktree passed root Python (140), FastAPI backend (24), Vitest (26), TypeScript, Next build, dataset verification, compile, local MLflow, npm audit, and pip check. The Python suites produced 5,562 and 330 warnings respectively, mostly dependency/runtime deprecations. Details and scope limits are in [V3_5_TEST_REPORT.md](V3_5_TEST_REPORT.md).

GitHub Actions push run [52157498005](https://github.com/danygam123/churnMLPredictor/actions/runs/52157498005) and PR run [52157502381](https://github.com/danygam123/churnMLPredictor/actions/runs/52157502381) passed all five jobs each on source commit `7e64bace9db64c013ac4e766b26be2edd6041b0a`. PR #1 remains open and unmerged. The earlier Windows Playwright run passed 15/15.

## Vercel Preview and production

The Vercel deployment for commit `7e64bace9db64c013ac4e766b26be2edd6041b0a` was marked Ready. The [Preview URL](https://churn-ml-predictor-git-v2-fin-23d28c-dannygam220-2268s-projects.vercel.app/) loaded anonymously; `/api/health` returned ready JSON, `/api/models` returned the serving model metadata, and one synthetic Quick Form submission returned a 1.5% estimate. No Vercel access-control setting changed. This verifies those Preview paths only; Production settings, traffic, and model files were not changed.

## Release boundary

- Keep new infrastructure spending at $0.
- Do not create a separate FastAPI host, PostgreSQL database, or customer persistence layer.
- Do not train or upload/register derived model artifacts until rights are established.
- Record Mendeley v1 as the owner-confirmed historical C.R.A.M. source and preserve its exact hash. Keep it separate from the current champion's untraced 3,333-row data; resolve personal-data and underlying-rights questions before any separately approved research pipeline.
- Repeat the Preview health/model/score smoke if a later runtime-code commit is made.
- Keep PR #1 from v2-final-development to main open and unmerged until separately approved; production promotion is separate.

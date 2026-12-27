# C.R.A.M. V3.5 Engineering Audit

**Updated:** 2026-12-27 UTC

## Executive finding

The current V3.5 branch preserves the existing Vercel production application and champion. The added FastAPI service is for local/CI integration, PostgreSQL is out of scope, and local MLflow is supported. The original 3,333-row source remains unidentified; Kaggle metadata reports Unknown. The Mendeley v1 dataset is documented separately as a replacement candidate, not as the original. Its record/file metadata show CC BY 4.0, but actual bytes, content, privacy, and underlying-rights review remain open. Dataset verification stays in V3.5; training and derived-model uploads remain blocked.

## Architecture and data flow

- Production remains the existing Next.js interface and same-origin Python serverless functions under vercel-app on Vercel.
- Authenticated FastAPI runs on loopback in local E2E and CI. It is not a separate hosted production API.
- The application has no customer database or persistence for uploaded rows/predictions. PostgreSQL is outside V3.5 scope.
- Local MLflow uses SQLite metadata and local artifacts and passes synthetic tracking/registry checks. Hosted MLflow is optional only if its exact current plan is verified as $0 with no payment method and authorized account access. No hosted account was provisioned.
- The seven historical templates under infra/deferred remain untracked and untouched.

## Dataset provenance and rights

The local CSVs are split across two historical Google Drive IDs referenced in root train_model.py. Metadata-only HEAD responses returned the same byte lengths as the local files. The Kaggle record becksddf/churn-in-telecoms-dataset reports licenseName Unknown and has an empty description and file list. Its reported totalBytes does not match the combined uncompressed local sizes, and there are no per-file source hashes. The O'Reilly companion page links to similarly named BigML S3 files; HEAD requests returned 403. These links describe candidate lineage but do not prove identity or grant rights. Kaggle Terms and Community Guidelines do not resolve the uploader's authority or the underlying dataset rights.

The local verifier passed the recorded SHA-256 hashes, sizes, schema, row counts, target counts, no-null/no-duplicate checks, serving features, and metadata consistency. It also records source charge values that are one cent above serving formula values in 84 day, 62 evening, 58 night, and 13 international charge cells. The cause is not established. Local checks prove integrity and internal consistency only.

The Mendeley version-1 file listing reports one CSV, 543,753 bytes, and published SHA-256 `36509d631e29a70e4a6e01c0deef42f47d35c112ea29d94b21b67b0a2e26c523`. The CSV bytes were not obtained, so this checksum was not independently verified and no Mendeley row/schema/quality report is available. Its documented business-customer fields do not match the existing 13 consumer inputs; it is not a drop-in candidate.

Both model-training entry points are now guarded. The legacy root download flag and V2 trainer stop before downloading/reading training data, fitting a model, or writing artifacts. No new dataset was fetched. The production champion and its metadata remain unchanged.

## Dependency security review

- npm audit reports zero known vulnerabilities after the PapaParse and semver fixes.
- Available Python fixes for AnyIO, Certifi, GitPython, and urllib3 are pinned in the default environment.
- LightGBM 4.7.0 has no fixed version listed for CVE-2026-92786. It was removed from requirements.txt and the local environment. The historical benchmark remains available through the optional requirements-training-lightgbm.txt file, which records the advisory and trusted-input limitation.
- Pillow 13.0.0 has no fixed version listed for CVE-2026-137940. It remains a local transitive Matplotlib dependency. Repository source does not call Pillow ImageMath. Pillow and LightGBM are absent from the Vercel runtime requirements.
- The current local audit reports Pillow; the optional manifest audit reports LightGBM. A separate comprehensive root manifest scan was interrupted while waiting on the advisory service. `pip check` passes.

## Verification

The current Windows worktree passed root Python (140), FastAPI backend (24), Vitest (26), TypeScript, Next build, dataset verification, compile, local MLflow, npm audit, and pip check. The Python suites produced 5,562 and 330 warnings respectively, mostly dependency/runtime deprecations. Details and scope limits are in [V3_5_TEST_REPORT.md](V3_5_TEST_REPORT.md).

GitHub Actions run [52009305784](https://github.com/danygam123/churnMLPredictor/actions/runs/52009305784) passed all five jobs on documentation commit ace1e4e: Python, frontend, backend/container, local MLflow, and browser integration. The additional provenance and Preview documentation changes will receive a new run before PR creation. The earlier Windows Playwright run passed 15/15.

## Vercel Preview and production

The Preview URL in the latest Vercel check was opened anonymously on 2026-12-27. The app loaded; `/api/health` returned ready JSON, `/api/models` returned the serving model metadata, and one synthetic Quick Form submission completed. No Vercel access-control setting changed. This verifies those Preview paths only; Production settings, traffic, and model files were not changed.

## Release boundary

- Keep new infrastructure spending at $0.
- Do not create a separate FastAPI host, PostgreSQL database, or customer persistence layer.
- Do not train or upload/register derived model artifacts until rights are established.
- Keep Mendeley v1 separate from the unidentified original; verify downloaded bytes and privacy/rights before considering its own research pipeline.
- Inspect the Preview URL for the final source commit after the docs update and confirm the same health/model/score smoke paths.
- Prepare a PR from v2-final-development to main. Keep it unmerged until reviewed; production promotion is separate.

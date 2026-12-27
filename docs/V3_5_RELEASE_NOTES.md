# C.R.A.M. V3.5 Release Notes

**Status:** engineering closeout candidate; not merged or promoted to Production.

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6.

## Included in the release branch

- Preserve the existing Next.js and Vercel Python production path.
- Keep authenticated FastAPI as local/CI integration support and local MLflow as the default tracking workflow.
- Remove PostgreSQL and separate backend hosting from V3.5 requirements.
- Record dataset lineage, source references, local SHA-256 hashes, schema/count checks, license evidence, feature discrepancies, and the unresolved rights blocker.
- Record the Mendeley v1 CSV as the owner-confirmed historical original C.R.A.M. dataset; independently verify its local SHA-256 against the published hash; document its actual schema, row/target counts, missingness, duplicate checks, feature mismatch, CC BY 4.0 attribution, and unresolved personal-data/underlying-rights questions. Keep it distinct from the current 3,333-row champion training files.
- Add a local read-only dataset verifier. Block both training entry points from downloading, reading for training, or writing derived model artifacts until rights are resolved.
- Keep the existing production champion and metadata unchanged.
- Update npm/Python dependency findings and CI evidence. LightGBM is an optional local benchmark dependency; Pillow remains a local Matplotlib dependency with an unresolved no-fix advisory. Neither appears in the Vercel runtime manifest.
- Document the Preview health, model-metadata, and synthetic scoring smoke evidence.

## Verification record

GitHub Actions run 52007727961 passed all five jobs on d1d24be: Python, frontend, backend/container, local MLflow, and browser integration. Local Python/backend/frontend/build, provenance, local MLflow, compile, npm audit, and pip check results are recorded in V3_5_TEST_REPORT.md.

On 2026-12-27 the Preview URL reported by the latest Vercel check was accessible anonymously. Health, model metadata, and one synthetic score request succeeded. No Vercel settings or Production deployment changed.

## Remaining release review

- Repeat the synthetic API smoke on the exact final source commit's Preview.
- Keep existing PR #1 from v2-final-development to main open and unmerged until reviewed.
- Keep dataset retraining blocked unless authoritative rights are established.
- Do not merge to main or promote Preview to Production without explicit approval.

# C.R.A.M. V3.5 Release Notes

**Status:** engineering closeout candidate; not merged or promoted to Production.

**Closeout commit:** d1d24be4df9a3de709cfc862abb025cf3093a7e6.

## Included in the release branch

- Preserve the existing Next.js and Vercel Python production path.
- Keep authenticated FastAPI as local/CI integration support and local MLflow as the default tracking workflow.
- Remove PostgreSQL and separate backend hosting from V3.5 requirements.
- Record dataset lineage, source references, local SHA-256 hashes, schema/count checks, license evidence, feature discrepancies, and the unresolved rights blocker.
- Add a local read-only dataset verifier. Block both training entry points from downloading, reading for training, or writing derived model artifacts until rights are resolved.
- Keep the existing production champion and metadata unchanged.
- Update npm/Python dependency findings and CI evidence. LightGBM is an optional local benchmark dependency; Pillow remains a local Matplotlib dependency with an unresolved no-fix advisory. Neither appears in the Vercel runtime manifest.
- Document the exact Vercel Preview deployment and its Deployment Protection limitation.

## Verification record

GitHub Actions run 52007727961 passed all five jobs on d1d24be: Python, frontend, backend/container, local MLflow, and browser integration. Local Python/backend/frontend/build, provenance, local MLflow, compile, npm audit, and pip check results are recorded in V3_5_TEST_REPORT.md.

The Vercel status reports deployment completion. Anonymous Preview function checks were blocked by Vercel Login/401 responses; they are not counted as API passes.

## Remaining release review

- Complete a synthetic API smoke through an authorized Vercel Preview access path.
- Create/review a pull request from v2-final-development to main. Keep it unmerged until reviewed.
- Keep dataset retraining blocked unless authoritative rights are established.
- Do not merge to main or promote Preview to Production without explicit approval.

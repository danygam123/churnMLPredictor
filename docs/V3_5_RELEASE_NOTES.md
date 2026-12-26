# C.R.A.M. V3.5 Release Notes

**Status:** engineering closeout candidate; not merged or promoted to Production.

## Included in the release branch

- Preserve the existing Next.js and Vercel Python production path.
- Keep authenticated FastAPI as local/CI integration support and local MLflow as the default tracking workflow.
- Remove PostgreSQL and separate backend hosting from V3.5 requirements.
- Record dataset lineage, source references, local SHA-256 hashes, schema/count checks, license evidence, and the unresolved rights blocker.
- Add a local read-only dataset verifier. Block both training entry points from downloading, reading for training, or writing derived model artifacts until rights are resolved.
- Keep the existing production champion and metadata unchanged.
- Update npm/Python dependency findings and CI evidence. LightGBM is an optional local benchmark dependency; Pillow remains a local Matplotlib dependency with an unresolved no-fix advisory. Neither appears in the Vercel runtime manifest.
- Document the existing Vercel Preview and its Deployment Protection limitation.

## Verification record

The previous exact-source CI run completed five jobs successfully. The local provenance verifier and current Python/frontend checks have passed against the closeout worktree. Results and limits are recorded in V3_5_TEST_REPORT.md. Exact final-commit CI remains pending.

## Remaining release review

- Complete a synthetic API smoke against the exact Preview commit through an authorized Vercel path; the previous Preview API routes returned 401 when tested anonymously.
- Review the prepared pull request and its checks before any merge decision.
- Keep dataset retraining blocked unless authoritative rights are established.
- Do not merge to main or promote Preview to Production without explicit approval.

# Task 5.1q scoring-gate preservation

- Canonical scoring digest before and after: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`.
- `src/eval/retrieval_runner.py` SHA-256 before and after: `ac2d0070b9ca04e7991cc114db332f8a3002091efc4b7dbb039b322c2ba03b75`.
- The builder refuses to run if the scoring digest differs.
- The candidate classification remains `CANDIDATE_HELDOUT`; approvals are null and freeze status is owner-pending.
- Scored mode with the successor dataset and no approval record still raises `scored mode blocked: no approval record`.
- Protected classifications, wrong digests/spec/index, unknown authorization, ineligible/quarantined rows, and unsafe outputs retain the existing fail-closed path.
- No provider/generation dependency or index-write call was introduced.

The scoring specification, proposed thresholds, matching rules, metadata limitations, filter-saturation warning, and pending owner status are unchanged. This task created preparation metadata only.

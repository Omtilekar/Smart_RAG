# Runner authorization tests

The scored execution path remains disabled. Even a synthetically complete record reaches the final refusal: `all gates recorded, but scored execution is not implemented in Task 5.1o`.

A future record must bind all of the following:

- authorization schema `retrieval_run_authorization_5_1q_v1` and mode `scored`;
- explicit owner scored-run approval and acceptance of the automated-only policy;
- frozen thresholds and matching rules;
- externally supplied trusted dataset digest matching both dataset and record;
- externally authenticated approval-record digest;
- scoring version `retrieval_scoring_5_1q_v1` and digest `c48cc6b...dcaf`;
- production index identity `158e6b...501`;
- at least one row that independently passes `AUTOMATED_DEV_ELIGIBLE` checks;
- exclusion reasons for quarantined rows.

Tests reject missing approval, missing external trust, dataset mismatch, scoring-spec mismatch, index mismatch, unknown/protected classification, and missing eligibility. Default preparation performs no retrieval. Candidate-heldout mechanics retrieval remains prohibited. Provider/generation modules and index write methods remain absent from the runner; the live factory opens and validates the production table but exposes no write operation.

No approval token or trusted digest was created by this task. The owner template is inert until authenticated outside the runner boundary.

Verification used the repository `.venv`: 43 focused and 281 related tests passed. The system Python was not used for final regression because it lacks the repository's `duckdb` and `lancedb` dependencies.

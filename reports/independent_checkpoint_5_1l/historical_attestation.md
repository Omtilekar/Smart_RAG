# Historical attestation

- Primary tree: `verify_group5_5_1g_candidate.py` reports B7u5 PASS and B7v PASS. "Current 5.1g" FAILs, which is expected (the retired legacy identity); not a new regression.
- Hash snapshots of the 5.1i and 5.1j reports, `reports/versioned_candidate`, `results/group3_b7u5*`, `group3_b7v*` and `group5_5_1a*` are identical to the pre-commit snapshots taken in 5.1k. Those snapshots were made by the same session, so they only show no change between the two points. No tracked `results/` file is modified relative to HEAD.
- **Clean checkout:** B7u5 PASS, B7v FAIL. B7v needs 13 local-only (untracked/ignored) evidence files, including `results/group3_b7i_doctor.log`, `group3_b7v_preflight.jsonl`, and the b7r/b7s/b7u3/b7u3a/b7u4/b7u4a/b7u5 ledgers and traces, plus exact worktree bytes of `tests/test_prompt_cache.py` and `tests/test_query_understanding.py`. Full historical attestation therefore requires the original working directory.
- `results/group5_5_1a_checkpoint_verification.json` is untracked, local only.
- No historical hash was altered or fabricated.

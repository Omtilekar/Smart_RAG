# Checkpoint validation

| Check | Observed in 5.1j |
|---|---|
| `python scripts/verify_group5_5_1i_candidate.py --expected-digest d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b` | PASS at parent HEAD, with author-generated digest. |
| `python -m pytest tests/test_group5_5_1i_candidate.py tests/test_b7t_proposal_policy.py -q --tb=short -p no:cacheprovider` | 94 passed, 1 warning. |
| 17 security-focused modules listed in the [5.1i results](../candidate_integrity_5_1i/regression_results.md) | 1,226 passed, 1 warning. |
| `python scripts/dev.py doctor` | Required foundation checks PASS; optional data/CUDA available. |
| `python scripts/verify_group5_5_1g_candidate.py` | Historical B7u5 PASS and B7v PASS; current 5.1g deliberately FAILS as superseded and unanchored; overall exit 1. |
| `python scripts/dev.py test --portable` with offline flags and pytest `-q --tb=short -p no:cacheprovider -rs` | 5,631 passed, 2 skipped, 39 deselected, 1 warning in 76.34 s. |
| Isolated reconstructed worktree, verifier before/after staging exact boundary | Before PASS; after **FAIL** on six newly tracked paths. |
| `test_missing_anchor_and_wrong_git_head_rejected` | 1 passed; its synthetic descendant commit is deliberately rejected. |

The preflight test counts match the 5.1i receipts. The full portable skip reasons remain opt-in real browser and real index tests. The 39 deselected cases include the expensive MS MARCO GPU/data test. The old 5.1g current-candidate failure is intentional; the new staged-tracking failure blocks this checkpoint. Post-commit tests were not run because no checkpoint was created.

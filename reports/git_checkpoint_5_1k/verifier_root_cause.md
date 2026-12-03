# Verifier root cause (Task 5.1k)

Source: `original_git_state_reproduction.json` (isolated clone, primary repo untouched).

- Six approved files (`scripts/verify_group5_5_1{g,i}_candidate.py`, `tests/test_group5_5_1{g,i}_candidate.py`, `reports/versioned_candidate/5_1f_repair.patch`, `reports/versioned_candidate/group5_5_1g_candidate_v1.json`) were `??` before staging and `A ` after. The 5.1i verifier printed `Git tracked state changed: <path>` for each and exited 1. Cause: it treated "untracked" as part of candidate identity, so legitimate staging was indistinguishable from tampering.
- The 5.1i verifier also pinned HEAD to the parent `8cce38c...`, so any checkpoint commit would fail by construction.
- Correction (`scripts/verify_group5_5_1k_candidate.py`): identity comes from an externally supplied spec digest plus Git objects (index blobs / HEAD tree), per mode. Tracking is no longer a rejection criterion; the path set, modes, bytes and parent are.

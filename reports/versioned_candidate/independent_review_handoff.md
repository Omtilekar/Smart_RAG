# Independent review handoff — provisional 5.1g candidate

**Status: PENDING — INDEPENDENT SIGN-OFF NOT OBTAINED.** The isolated validation and this handoff are author-side work only. B7v's original sign-off fields and network-release NO GO remain unchanged.

Review the [failure classification](three_failure_classification.md), [candidate boundary](candidate_boundary.md), [manifest](group5_5_1g_candidate_v1.json), [preflight inventory](preflight.json), [final Git status](final_git_status.txt), [integrity record](integrity.json), [5.1f repair patch](5_1f_repair.patch), [live portable result](final_portable_pytest.txt), and [isolated portable result](final_isolated_portable_pytest.txt). The old B7u5 manifest still freezes 62 file hashes; 5.1a commit content reconstructs all 62 up to its recorded CRLF/LF normalization. The old B7v BOM still refers to the earlier candidate, including 33 prompt paths now deliberately deleted from the live tree. Neither historical record was rewritten.

Reviewer checks:

1. Confirm the three-file patch represents all and only the authorized 5.1f repair, with no unrelated dirty runtime/config changes.
2. Inspect `scripts/verify_group5_5_1g_candidate.py` and the three new/updated verification tests. Confirm that historical B7u5/B7v checks keep the old frozen hashes, the current-candidate check detects tampering, and missing local-only historical bytes do not produce a false pass.
3. Check that the 5.1f negative tests still prevent free-text authority, unauthorized retrieval/generation, and guard bypass; do not treat 69 passing developer-authored tests as independent security validation.
4. Decide how the 13 Git-excluded historical evidence files should be handled in a portable historical attestation. Do not call a Git-only checkout fully reproducible while those files are absent.
5. Reproduce the candidate targeted and portable commands from the isolated checkout; compare its seven explicit historical-evidence/data skips with the live dirty-tree run before signing. Run `.venv/Scripts/python.exe scripts/verify_group5_5_1g_candidate.py` in the live workspace; all three sections should pass if its local-only historical bytes are still present.

**Checkpoint state:** versioned working-tree candidate manifest and verifier, with all live portable tests green. No staged files, candidate commit, push, tag, or release approval. The 5.1g prompt is truncated in Section 8; the owner instructed us to proceed with the available sections and preserve Git history. An independent reviewer meeting the B7v handoff's eligibility rule (outside this agent workflow) has not signed. A durable Git checkpoint and any release decision remain separate owner actions.

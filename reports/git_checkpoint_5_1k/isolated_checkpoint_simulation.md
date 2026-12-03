# Isolated checkpoint simulation

Clone `.tmp/checkpoint_5_1k_candidate_sim` (git-ignored); data from `candidate_simulation.json`.

- 18 paths staged, staged set exact. Provisional verify: PASS. Staged verify: PASS.
- Secret-pattern scan: 0 hits (no dedicated scanner available; bounded regex scan only).
- `git diff --cached --check`: **exit 2, 40 trailing-whitespace diagnostics** (see staged_content_audit.md).
- Simulation commit `74b7dce4149dd07bf74a96769a47d1a377060ef9`, parent `8cce38c...`, tree `88abbc2d...` (clone only, not authoritative). Committed verify: PASS.
- Primary repo: branch `main`, HEAD `8cce38c...`, index empty, no commit.

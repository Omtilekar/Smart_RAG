# Independent review handoff

Reconstruct: clone parent `8cce38c...`, apply `candidate-package/candidate_files.patch`, then run
`python scripts/verify_group5_5_1k_candidate.py --mode provisional|staged|committed --spec reports/git_checkpoint_5_1k/candidate_specification.json --package reports/git_checkpoint_5_1k/candidate-package/candidate_files.patch --expected-digest <digest from the reviewer's own channel> [--expected-commit <sha>]`.

Trust: the digest is provisional and not independently authenticated; Git identity proves bytes, not human approval. Remaining risks: scope expansion (2 paths), whitespace policy, no dedicated secret scanner. No human sign-off is claimed.

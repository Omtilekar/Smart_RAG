# Verifier security review

Read `scripts/verify_group5_5_1k_candidate.py` directly. In committed mode, content, mode and the changed-file set come from Git objects (`HEAD` tree, `diff-tree HEAD^ HEAD`), not from the working tree. Tests: 41 passed. Extra negative tests ran in a disposable clone (`.tmp/c51l_neg_a`); the primary was never modified.

| Case | Observed |
|---|---|
| Wrong version / wrong parent in spec (re-digested) | rejected: identity or parent changed |
| Wrong external digest | rejected |
| Wrong expected commit | rejected |
| Removed entry, path replacement, traversal, duplicate (re-digested) | rejected: path set/order mismatch |
| Tampered package | rejected |
| Modified source bytes (commit on top) | rejected: content mismatch |
| Extra committed file; wrong parent (intermediate commit) | rejected: parent / changed-set mismatch |
| Unapproved deletion; mode 100755; symlink blob | rejected |
| Dirty working tree only | accepted (by design, Git objects are authoritative) |
| Baseline | accepted |

Symlink/junction escape in the working tree is covered by the repository's own test (junction on Windows).

## Residual limitations
- Item 14 (incorrect historical checkpoint identity) is not a verifier feature; historical checks are done by `verify_group5_5_1g_candidate.py`.
- The verifier lives inside the candidate. It must be run from a trusted copy, and the digest and commit must be supplied from outside.
- The path set and parent are hard-coded in the verifier, so they are only as trustworthy as the reviewed verifier source.
- This first pass of my mutation helper wrote CRLF and was rejected for the wrong reason; it was fixed and re-run, and the table above is from the corrected run.

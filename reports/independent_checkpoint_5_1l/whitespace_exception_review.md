# Whitespace exception review

`git diff --check 11513fe^ 11513fe` (committed objects) exits 2 with exactly **40** diagnostics:

- 32 in `reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch`.
- 8 in `reports/versioned_candidate/5_1f_repair.patch` (7 trailing space, 1 blank line at EOF).

The paths, lines and types are identical to the reviewed list from the 5.1k pass. No other diagnostics. The flagged lines are blank context lines of unified diffs and nested patch payloads, i.e. literal patch content.

The patch applies cleanly to the parent (`git apply --check` OK), and the resulting tree equals `88abbc2d…`. No `.gitattributes` is committed. The only whitespace-related Git config is the system `core.autocrlf=true`; nothing was weakened. No patch file was modified.

Caveat: the 40-item list was approved by the owner on the basis of my own 5.1k review, so the list's origin is not independent.

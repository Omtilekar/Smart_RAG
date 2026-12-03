# Verifier modes

All modes: spec must be canonical JSON whose SHA-256 equals the externally supplied `--expected-digest`; candidate id and parent must match; reconstruction package hash must match; path sets and order must equal the hard-coded SCOPE/CONFIGS; mode `100644`, LF-normalized SHA-256 per file; unsafe/symlink/junction paths rejected.

- **provisional**: HEAD == parent; index empty; files read from the working tree; tracked state allowed only if it matches the baseline tree.
- **staged**: HEAD == parent; `git diff --cached` names == SCOPE exactly; blobs read from the index (`:path`), mode checked via `ls-files --stage`.
- **committed**: HEAD parents == [parent]; `diff-tree` changed set == SCOPE; blobs/modes read from the `HEAD` tree (working tree ignored); optional `--expected-commit` supplied externally. HEAD need not equal the old parent.

No SHA of the future commit is embedded in candidate content.

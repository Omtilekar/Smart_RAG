# Clean-checkout reconstruction

- `.tmp/c51l_clean_a`: clone, checkout of `11513fea…`. Tree `88abbc2d…`, 0 dirty paths. Committed-mode verifier PASS (external digest and commit supplied). Focused tests (B7t + 5.1g/5.1i/5.1k): 116 passed. No undeclared dirty-tree source files were needed.
- `.tmp/c51l_recon_a`: checkout of the parent `8cce38c…`, `git apply` of the 5.1k package, staged all. `write-tree` = `88abbc2de439102a7f6174f1d744bd770dd5664a`, 18 paths: identical to the commit.
- The spec and package are not in the commit; they were supplied from `reports/git_checkpoint_5_1k/` (untracked).
- Not in Git (full runtime reproducibility is **not** claimed): production vector index, DuckDB database, `.env`/secrets, and the 13 local-only B7v evidence files.
- Disposable clones are in the git-ignored `.tmp/` and can be removed by the owner.

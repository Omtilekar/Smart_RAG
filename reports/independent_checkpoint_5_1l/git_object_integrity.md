# Git object integrity

Inspected with `git cat-file`, `rev-parse`, `diff-tree`, `ls-tree`; not taken from prior reports.

- Branch `main`; HEAD == `11513fea…`; the commit exists locally (`cat-file -t` = commit).
- Parent `8cce38c45f5b70fa015a4a99106b5807a7408470`, tree `88abbc2de439102a7f6174f1d744bd770dd5664a`: match.
- `diff-tree --no-renames`: 13 A, 5 M, 0 D. All modes `100644`.
- The expected 18 were rebuilt from `candidate_boundary.md` (16 rows) + `verify_group5_5_1k_candidate.py` + `test_group5_5_1k_candidate.py`; the set equals the committed set.
- No `.env`, DuckDB, lance, sqlite, key or pem paths in the tree. No `.gitattributes`. No new tags. No prompts in the commit.
- Each of the 18 committed blobs: `git hash-object` equals the committed object id; no CRLF in the blobs.
- The commit SHA is not embedded in any committed file.
- Primary: index empty; HEAD unchanged by this review. Working tree retains the pre-existing unrelated dirty paths (111 deleted, 11 modified, ~51 untracked entries); none staged.
- Limitation: `candidate_boundary.md` is itself an untracked local report (its authority is the 5.1i task record plus the owner's chat decision).

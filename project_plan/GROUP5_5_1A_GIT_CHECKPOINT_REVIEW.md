# Task 5.1a — Reviewed, Path-Specific Git Checkpoint

**Verdict: GO (local engineering only; no independent validation; no network release).**
One local commit on `main`, no push, no tag. The commit SHA is recorded in `results/group5_5_1a_checkpoint_verification.json`, because a committed file cannot contain its own commit id.

## Before state
- Branch `main`, HEAD `62e23fb7796fdb0da30fcf645055686732532e38`, 0 staged, 0 unmerged, no extra worktree touched (`RAG-router` untouched), no hooks, no `.gitattributes`/submodules/LFS.
- Dirty tree: 69 tracked deletions, 18 tracked modifications, 319 untracked (`-uall` count incl. `.archify/`).
- `core.autocrlf=true` (repo convention): CRLF worktree files are stored as LF blobs. 166 payload files have CRLF; the verifier accepts blob == exact bytes or blob == LF-normalised bytes and records which.

## What is committed
287 Option G paths (B7v BOM `commit_plan`) + 21 disclosed post-BOM additions − 13 git-ignored = **295 committed paths** (279 new, 16 modified; 37.2 MB).
Groups: evidence 72, test 44, script 42, report 41, task prompt 33, config 22, live code 18, ui 3; additions: B7v closure 10, Phase 5.1 6, Phase 5.1a 4 (the review, manifest, builder, prompt).
Every path, hash, size, classification, rationale and provenance reference is in `results/group5_5_1a_reviewed_checkpoint_manifest.json`.

## Exceptions and owner decisions
1. **13 paths are NOT versioned** (git-ignored by `results/*`, which un-ignores only csv/json/md): 9 `.jsonl` ledgers/traces/preflight and 4 `.log` files. Owner decision: exclude and label honestly. Hashes are recorded in the manifest (`ignored_not_versioned`). The B7v BOM calls them "untracked" because its ignore check mishandled line endings; the BOM is frozen and was not edited. The commit is therefore **295 of 308, not complete**.
2. **Eight files over 1 MB are included** by owner decision (catalogue 9.96 MB, inventory 3.67 MB, six frozen result/manifest JSONs).
3. The B7u5 62-file freeze: 21 files are in the payload; the other 41 are unchanged tracked files already in HEAD. Worktree bytes match the freeze (0 differences). Scorecard hash starts `92d432fc` (ok).
4. 10 of the 198 B7u1a snapshot files differ in the worktree from the B7u1a snapshot; those files were legitimately changed by later tasks (the snapshot is historical and not used as an authority for the current tree).

## Security review
Regex scan of the exact payload bytes plus an in-memory comparison against every secret-named value in the local `.env` (no value printed or stored): 0 `.env` leaks. Three pattern hits were adjudicated as fixed fake canaries in leak tests (`scripts/validate_group3_b7s_independent.py:950`, `tests/test_b7n_output_integrity.py:28`, `tests/test_b7u3_execution_request_boundary.py:194`); the real `OPENROUTER_API_KEY` is in none of them. One "email" is the test host `evil.invalid`. 55 files mention host paths (repo root `C:/Om/Codes/RAG`, sibling `RAG-router`, fake `owner`/`user` homes); no private data. Limitation: pattern scanning, not proof of absence; no offline third-party scanner.
A first version of the `.env` check flagged 27 files because it compared non-secret values such as the provider name; it was narrowed to secret-named variables and the real key was confirmed absent.

## Never staged
`.env.example`, `Progress.md`, `.archify/`, `CLEANUP_ANALYSIS.md`, architecture images, the 69 historical deletions, all other unrelated dirty paths (111 listed with reasons under `excluded` in the manifest), `data/`, indexes, `artifacts/`, caches, logs.

## Regression gates (run before staging, offline, no cache writes)
- `python scripts/dev.py doctor`: required checks PASS.
- `python scripts/verify_group3_b7v_handoff.py`: bom, candidate, json, disposition, gates, docs all PASS.
- Full suite `python -m pytest tests -q -p no:cacheprovider -rf`: **39 failed, 5592 passed, 3 skipped** (14 min). 38 failures are exactly the known `tests/test_b7t_proposal_policy.py` IDs (kept visible, not edited). The 39th, `tests/test_msmarco_harness.py::test_local_mini_benchmark_end_to_end`, failed under full-suite load and **passes in isolation (27 passed)**; this is the load flake already disclosed in the Task 5.1 baseline. Skips differ from the historical 4 by one (the variable Ollama-dependent skip). Not green; no new failing IDs.
- No runtime source, test or frozen artifact was edited by this task; protected TEST budget 0/3; no network, paid, AWS, install, model-load or index-write operations.

## Method
`scripts/build_group5_5_1a_checkpoint.py` (`manifest` → `stage` → `commit` → `verify`): stages each manifest path with `git add -- <path>`, audits the index against the manifest (path set, status letters, blob hashes, secrets, forbidden locations, no deletions), and un-stages only its own paths on any drift.

## Reconstruction and rollback
- Reconstruct: `git show <commit>:<path>` for any path; the commit versions code, config, tests and documents only.
- **Not versioned and required at runtime:** the 10,487,096-row LanceDB index (identity `158e6b06…8501`), `data/xbrl.duckdb`, `.env`, protected/private data, and the 13 ignored evidence files above. Reproducibility from Git alone is therefore partial.
- Rollback: `git reset --soft HEAD~1` would undo the commit leaving the working tree intact (not run by this task).

## Risks and blockers
38 known B7t failures remain; msmarco flake under load; `core.autocrlf` means CRLF files are stored as LF; no independent evaluation has been performed (Phase 5.2); not a release. Next separately approved tasks, not started: Phase 5.2 and 5.3.

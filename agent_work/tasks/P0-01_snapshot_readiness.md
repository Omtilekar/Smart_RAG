# P0-01 — Make the working tree safe and self-contained to snapshot

Phase: 0 · Branch: `recovery` (lead commits once on PASS) · Runs where: Codex sandbox (the lead
re-runs the clean-copy check outside the sandbox during review)
Network: none

## Goal
The repo has about 690 dirty paths, and the running code imports 5 modules that exist only as
untracked files (`src/api/calculation_intent.py`, `src/generation/semantic_cache.py`,
`src/retrieval/{lexical,scoped_lexical,query_scope}.py`). So HEAD can't reproduce the system.
Before anything else, the lead will commit one **pre-recovery snapshot**. Your job is to make that
snapshot safe (no secrets, no TEST data, no junk) and **provably self-contained** (the portable
suite passes from a clean copy of exactly the files that will be committed). You don't commit.
The lead does.

## Do
1. **Inventory.** Take every path from `git status --porcelain=v1 -uall` (modified, deleted,
   untracked) and write `agent_work/reports/P0-01.manifest.tsv` with the columns
   `git_status  class  bytes  path  reason`, where `class` is one of:
   - `COMMIT`: `src/`, `tests/`, `scripts/`, `configs/`, `eval_datasets/` (DEV probes only),
     `project_plan/*.{md,d2,svg}`, `reports/**` files ≤ 1 MB, `AGENTS.md`, `CLAUDE.md`,
     `agent_work/**` except `agent_work/runs/`, every modified tracked file, and the deletions under
     `prompts/` plus `project_plan/task_4.A_production_dense_retriever_integration.md` (owner
     decision D7: accept them).
   - `IGNORE`: tool or cache dirs (`.archify/`, `agent_work/runs/`, …), a stray
     `package-lock.json` (there's no `package.json`), and machine-generated files > 1 MB that no
     code or test references (grep for the filename to check).
   - `ASK`: anything you're unsure about, including images > 1 MB. Give a one-line reason.
2. **.gitignore.** Add patterns for every `IGNORE` row under a header comment
   `# agent loop / pre-recovery hygiene (P0-01)`. Use the narrowest pattern that works.
3. **Secret scan** of the *contents* of every `COMMIT` file (text files only) with these patterns:
   `sk-[A-Za-z0-9_-]{20,}`, `sk-or-v1-`, `hf_[A-Za-z0-9]{30,}`, `AKIA[0-9A-Z]{16}`,
   `-----BEGIN [A-Z ]*PRIVATE KEY-----`, `(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*["'][^"']{12,}["']`.
   Report each hit as `path:line  pattern-name  verdict` (real / test-canary / false-positive).
   **Never print the matched value.**
4. **TEST-leak check.**
   - No `COMMIT` path may sit under `artifacts/` or `data/`.
   - List every `tests/` or `scripts/` file that references `phase_2_4_test` or `eval.duckdb`, and
     say whether it goes through `src/eval/test_access.py`.
   - Do not open the TEST files themselves (AGENTS.md rule 2).
5. **Clean-copy check tool.** Write `agent_work/tools/clean_copy_check.py`:
   - **Inputs:** the manifest and `--dest <dir>`.
   - **File set:** tracked files that aren't deleted, plus untracked `COMMIT` rows.
   - **Steps:** copy that set to `--dest`. From `--dest`, verify that `import src` resolves *inside*
     `--dest` (print `src.__file__` and fail if it points at the real repo; check the `.venv` for a
     `.pth` or editable install that would leak the real repo onto `sys.path`). Then run the
     portable suite there with the repo's `.venv` interpreter and print the pytest summary line.
   - **Exit code:** non-zero on any failure.
   Run it with a `--dest` outside the repo (for example under `%TEMP%`). If the sandbox blocks that,
   mark the AC NOT MET with the exact error. The lead will run it.
6. **Superseded headers.** Add this as the first line of `project_report.md` and of
   `project_plan/RECOVERY_PLAN.md`:
   `> **SUPERSEDED 2026-12-01** by project_plan/COMPLETION_PLAN.md. Kept for history; its figures are stale.`

7. **`.env.example`** (tracked and modified) is `COMMIT`, under the AGENTS.md rule 1 exception: copy
   and pattern-scan it programmatically, and never display its contents or diff. In the report's
   "Open questions", add: *"Owner: review `git diff .env.example` yourself before approving the commit."*

## Lead rulings after round 3 (these override anything above that conflicts)
- **R1 Clean copy uses junctions for frozen data.** `data/` and `artifacts/` are outside git on purpose.
  In `clean_copy_check.py`, after copying, create Windows directory junctions
  `<dest>/data → <repo>/data` and `<dest>/artifacts → <repo>/artifacts`
  (`cmd /c mklink /J`, no admin needed). Safety, mandatory:
  - the tool never deletes anything, anywhere: no `rmtree`, no cleanup step;
  - `--dest` must not exist yet (fail if it does), so use a fresh timestamped folder each run;
  - print the two junction targets.
  The copy still has to import `src` from itself (`src.__file__` inside `--dest`).
- **R2 AC7 means your own edits.** Pre-existing uncommitted tracked changes from earlier work are
  expected. Verify your edits as the delta between the round-start and round-end `git diff --stat`.
- **R3 ASK dispositions:**
  - `IGNORE`: the 3 unreferenced `CLEANUP_REPORTS/` logs (`cache_deletion_events.jsonl`,
    `cleanup_cache_preflight.json`, `cleanup_deleted_cache_manifest.json`) and the 3 PNGs in
    `project_plan/` (renders: the `.d2`/`.svg` sources are committed; the ChatGPT image isn't
    project source).
  - `COMMIT`: `CLEANUP_ANALYSIS.md` and the remaining `CLEANUP_REPORTS/*` (small history),
    `reports/rag_quality_retrieval_ablation_5_1w/slice_inventory.json` (3 scripts reference it),
    and `results/group5_5_1a_checkpoint_verification.json`.
- **R4 Known issues logged for later; don't fix them now:**
  - some "portable" tests need `artifacts/` at import time;
  - several scripts touch TEST or `eval.duckdb` without going through `test_access.py`.
  Both are handled when the gate tests are retired (P3) and TEST is regenerated (P6).

## Lead ruling after round 4
- **R5 One sanctioned test write under `artifacts/`.** This is the exact output path AGENTS.md rule 4
  requires before anything may be written there. `tests/test_storage.py::test_ensure_dir_explicit_creation_and_idempotency`
  creates the empty directory `artifacts/chunks/pytest_ensure_dir_smoke`, then removes it with a
  non-recursive `Path.rmdir()`, which cannot remove a non-empty directory. Its parent `artifacts/chunks/`
  already exists, so nothing else is created. The lead authorizes that one path, both in the repo
  and through the R1 junction. Do not edit or skip the test (rule 6). Making it use a temporary root
  is logged for P3.
- **Guard, mandatory for every suite run (repo and clean copy):**
  1. Before the run, record a names-only listing of `artifacts/` to depth 2 and of `data/` to depth 1.
     Names only: never open, hash or stat files, and never descend into `artifacts/eval/` contents
     (rule 2).
  2. After the run, record the same listing and diff the two.
  3. Report "listing identical" or the exact diff.
  If anything other than a transient `pytest_ensure_dir_smoke` differs, STOP and report it. Don't
  clean it up yourself.

## Lead ruling after round 5
- **R6 AC5 is accepted on the lead's own re-run.** Result: 6581 passed, `src` imported from the copy,
  listing identical. Exactly 7 environment-only failures or errors remain:
  - 5 need `.git`: `test_b7u5_technical_audit::test_the_working_tree_still_matches_the_frozen_candidate`,
    `test_dev_test_split::test_test_file_path_is_gitignored`,
    `test_evaluation_run_logging::TestGitProvenance::test_real_current_git_state_resolves`, and the 3
    `test_b7v_handoff` errors.
  - 2 fail because the junction resolves to the real repo: `test_config::test_storage_root_default_is_repo_relative`
    and `test_rag_quality_5_1o::test_output_directory_safety`.
  Don't re-run the clean copy and don't change the tool further. After the commit, the lead
  re-checks with a `git clone` of the snapshot, which does have `.git`. There, only the 2 junction
  tests are expected to fail.
- **Remaining for you:** AC6 (repo suite, with the R5 guard). Then go to STAGE 4.

## Don't
- Run any mutating git command, or delete or move any file (AGENTS.md rule 3).
- Edit anything under `src/` or `tests/`, or "fix" stale doc contents. That's later work.
- Restore `prompts/`.

## Acceptance criteria
- [ ] AC1 The manifest has one row per `git status --porcelain=v1 -uall` path as it was *before*
      your `.gitignore` edit (state both counts). No path is unclassified.
- [ ] AC2 Every secret-scan hit is adjudicated, with zero `real` secrets in the COMMIT set.
- [ ] AC3 No COMMIT path is under `artifacts/` or `data/`, and no COMMIT file is over 5 MB.
      Report the total COMMIT bytes.
- [ ] AC4 The TEST-reference list is complete, and each entry says whether it goes through
      `test_access.py`.
- [ ] AC5 The clean-copy check shows `src.__file__` inside the copy, and the portable suite has
      0 failures there.
- [ ] AC6 The portable suite has 0 failures in the repo (baseline: 6591 passed, 2 skipped,
      7 xfailed).
- [ ] AC7 The `.gitignore` diff and the two header lines are the only edits to pre-existing files.
- [ ] AC8 ASK items are listed in the report's "Open questions", with a recommendation for each.

## Verification commands
```
git status --porcelain=v1 -uall | Measure-Object -Line        # before and after the .gitignore edit
.venv\Scripts\python.exe agent_work\tools\clean_copy_check.py --manifest agent_work\reports\P0-01.manifest.tsv --dest $env:TEMP\sec_rag_p0_clean
.venv\Scripts\python.exe -m pytest -m "not local_data and not gpu and not model and not generation_api and not ollama" -q -p no:cacheprovider
git diff --stat
```

## Deliverables
- `agent_work/reports/P0-01.manifest.tsv`, `agent_work/tools/clean_copy_check.py`, `.gitignore` edit,
  2 header lines
- report: `agent_work/reports/P0-01.r1.md`

## What the lead does after PASS (not you)
Create branch `recovery`, stage exactly the COMMIT set, commit "pre-recovery snapshot", tag
`pre-recovery`. Then re-run the clean-copy check against the committed tree.

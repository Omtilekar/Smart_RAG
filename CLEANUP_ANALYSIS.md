# Repository Cleanup / Simplification Analysis

Date: 2026-09-17
Scope: read-only survey of `C:\Om\Codes\RAG` across 9 angles (duplicated/complex
code, dead source files, redundant scripts, redundant config, duplicated
prompts/docs, files that should be gitignored, unnecessary abstractions,
obsolete compatibility code, unneeded dependencies). Nothing was edited,
deleted, renamed, or moved as part of this analysis.

Protected from removal consideration per instructions: `Progress.md`,
`project_plan/`, `results/`, frozen evaluation data (`data/`, `artifacts/`),
artifact manifests, full-corpus build metadata, `tests/`, Docker/Terraform
deployment prep (`Dockerfile`, `.dockerignore`, `requirements-cpu.txt`,
`infra/terraform/*`), protected TEST data, frozen Phase 3 experiment records
(`scripts/run_phase3_*.py` and their configs).

## Note on repository state

A commit `a12d413` ("Checkpoint project artifacts before code simplification",
author Omtilekar, 2026-09-17 00:19:26 -0400) landed between the prior session
and this analysis, committing `phase3_loop_supervisor.ps1`, both
`prompts/phase3/`/`prompts/phase_3/` directories, and the two
`prompts/phase_4/task_4.11_*.md` files that were previously untracked. This
was not made by Claude during this session. Working tree is clean as of this
writing. This changes what counts as "tracked" for findings #1-#2 below.

## SAFE CLEANUP

None found. Every candidate traced back turned out to be either live code, a
documented transitive dependency, or a frozen historical/reproducibility
artifact.

## REQUIRES REVIEW

### 1. `prompts/phase3/` vs `prompts/phase_3/` — inconsistent naming, one exact duplicate

- Paths: `prompts/phase3/` (7 files: task_3.1-3.5, task_3.99_autonomous,
  task_3.99_controlled) vs `prompts/phase_3/` (1 file: task_3.99_autonomous
  only)
- `prompts/phase3/task_3.99_phase3_autonomous_execution_loop.md` and
  `prompts/phase_3/task_3.99_phase3_autonomous_execution_loop.md` are
  **byte-identical** (1108 lines each)
- Every other phase directory uses the underscore convention
  (`phase_0_Foundation`, `phase_1_make_it_work_end_to_end`, `phase_4`) —
  `phase3` (no underscore) is the outlier
- Reference found: `project_plan/PHASE3_EXIT_AUDIT.md:3` cites
  `prompts/phase_3/task_3.99_...` (the underscore path) as authoritative
- Tracked by git: both, yes
- Risk: LOW (docs only, no code imports either path)
- Impact if consolidated: none on behavior — pure documentation
- Verify safely: after consolidating, re-grep
  `grep -rn "prompts/phase" src scripts tests project_plan` to confirm no
  reference breaks (already run — only the one PHASE3_EXIT_AUDIT.md citation
  is path-sensitive, and it already points at the underscore form)
- **Recommendation**: move the 6 unique files from `phase3/` into `phase_3/`,
  delete the now-fully-duplicate `phase3/` directory. A rename/consolidate,
  not a destructive delete.

### 2. `phase3_loop_supervisor.ps1` (repo root) — personal tooling artifact, now tracked

- Why it looks unnecessary: a Claude-Code session automation script
  (polls/resumes an autonomous prompt loop), not a project deliverable — same
  category as `claude_settings_local_phase3.json`, except that one stayed
  correctly untracked
- References: none anywhere else in the repo
- Tracked by git: **yes** (swept in by commit `a12d413`)
- Risk: LOW — cannot affect app behavior, never invoked by tests/scripts/docs
- Impact: none
- Verify: `git rm --cached` + `.gitignore` entry, then confirm
  `scripts/dev.py test --portable` and `doctor` still pass
- **Recommendation**: untrack it and add a `.gitignore` rule (or move to a
  `tools/local/` directory to keep it working-tree-only). Depends on whether
  you still use this supervisor loop.

### 3. `claude_settings_local_phase3.json` (repo root) — ignored, but only locally

- Currently excluded via `.git/info/exclude` (a per-clone, unshared ignore
  mechanism), not the committed `.gitignore`
- Tracked: no (correctly untracked)
- Risk: LOW
- Impact: none on behavior — a portability nit (a fresh clone won't inherit
  this exclusion)
- **Recommendation** (optional): move this pattern into the real
  `.gitignore` if the exclusion should survive a fresh clone.

## DO NOT TOUCH (investigated, confirmed fine)

- **Dead/unreferenced src modules**: checked all 75 `src/**/*.py` modules for
  zero external references — none found. An initial grep pass produced false
  "only-test-referenced" hits for `dev_test_split.py`, `msmarco_harness.py`,
  and 6 `phase3_*.py` eval modules — verified each is actually imported by
  its corresponding `scripts/run_*`/`scripts/build_*` script; not dead.
- **`scripts/*.py` (39 one-off scripts)**: all referenced 2+ times in
  `project_plan/*.md`; 16 lack a dedicated script-level test but their
  underlying logic modules are fully unit-tested — a test-coverage note, not
  redundancy. All are reproducibility/pipeline-build or frozen-experiment
  scripts per the protection list.
- **`configs/phase_3_2_chunk_{A2,B1,B2,C1}.json`**: showed zero live code
  references, but these are **frozen output records** written by
  `scripts/run_phase3_chunking_ablation.py`
  (`config_out = ... f"phase_3_2_chunk_{candidate.row_id}.json"`), documenting
  exactly what config produced each Task 3.2 ablation candidate.
  `chunk_A1.json` alone is read back (it won). Not redundant — historical
  experiment provenance.
- **All other `configs/*.json`, `configs/eval_tags.yaml`**: each actively
  read by code.
- **"legacy"/"deprecated" comments** in `src/artifacts/versioning.py`,
  `src/chunk/fixed_window.py`, `src/config.py`, `src/logging_utils.py`,
  `src/index/lancedb_*.py`: all are either active code with defensive
  documentation (explaining why a *non*-deprecated LanceDB API is used) or
  already-justified deliberate decisions from earlier tasks. No dead code
  paths.
- **`src/api/service.py`'s two private single-call-site helpers**
  (`_resolved_single_cik_and_year`, `_try_structured_xbrl_route`): considered
  as unnecessary-abstraction candidates; kept because they're independently
  unit-tested and improve readability of `handle_query()`.
- **`requirements.txt` / `-dev.txt` / `-gpu.txt` / `-cpu.txt`**: every
  declared package confirmed imported or invoked as a CLI process (including
  `uvicorn`, `docling-parse` — the latter a documented transitive dependency
  of `docling-slim`, already explained in `requirements.txt`'s own comment).
- **Protected per instructions, not investigated for removal**:
  `Progress.md`, `project_plan/`, `results/`, `data/`, `artifacts/`, `tests/`,
  `Dockerfile`/`.dockerignore`/`requirements-cpu.txt`/`infra/terraform/`,
  protected TEST data, `scripts/run_phase3_*.py`.

## Status

Nothing acted on. Awaiting a decision on the 3 REQUIRES REVIEW items before
any change is made.

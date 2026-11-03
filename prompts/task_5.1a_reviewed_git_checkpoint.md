# Task 5.1a — Reviewed, Path-Specific Git Checkpoint for Group 3 / Phase 5 Baseline

## Role and objective
You are Claude Code working in `C:\Om\Codes\RAG`. Establish a **local, reproducible, reviewed Git checkpoint** for the existing Group 3 candidate and Phase 5.1 planning artifacts, without changing runtime behavior. This task is **repository hygiene only**. The user has approved Option G *conditionally*: a local reviewed commit after precise file-by-file review. **No push or tag**. If a safety precondition fails, STOP and report rather than improvise.

The report from Task 5.1 states: branch `main`, HEAD `62e23fb7...` is not the actual candidate; dirty state at that time was 69 tracked deletions, 18 tracked modifications, 311 untracked files; the candidate is described by B7u5's 62-file freeze digest `28ad9cbd4f62cae9b8160d3e857f87ba1921fe78578eb303abdf5bd4670a8fc6`, and B7v's 616-file BOM digest beginning `2af6175f`. Task 5.1 proposes **287 files in eight groups** for Option G. These are starting evidence, **not an automatically trusted staging list**. Verify against the actual repository and reports; counts may change. The B7v regression baseline is **38 failed, 5,585 passed, 4 skipped**, with all failures in `tests/test_b7t_proposal_policy.py`. Preserve this historical baseline; don't call the suite green.

## Approval boundary
**Allowed:** inspect Git status/history and reports; calculate and compare hashes; make a path-specific staging manifest; inspect diffs; stage only individually approved paths; create **one local commit** after all checks pass; create new checkpoint report/manifest files, carefully include them in the reviewed set if appropriate. Do not presume the user approved a push, tag, history rewrite, checkout, restore, reset, clean, worktree prune, package install, model/data download, or edits to existing source/tests. If your plan would require any of these, STOP.

**Never stage or commit:** `.env.example`, `Progress.md`, any secret, credential, `.env*`, local config with keys, `data/`, indexes/vector data, `artifacts/`, caches, logs, screenshots, temporary backups, unrelated historical prompt deletions (69 tracked D), other unrelated deleted/modified/untracked files, or the separate `RAG-router` worktree. Do **not** use `git add -A`, `git add .`, directory-wide add, blanket `git commit -a`, or automated git clean. A filename containing `config` is not automatically safe—review content.

Protected TEST budget stays **0/3**; no paid or live-provider calls, AWS, network deployment, index/SQL writes, model loads, or independent-review claims. This task must not alter the default legacy route, security boundary, workbench, inventory, generator, evaluation thresholds, or frozen B7 artifacts.

## Phase 0 — preflight (read only)
1. Confirm repository root, branch, HEAD, status porcelain v1/v2, staged state, worktrees, configured hooks, `.gitignore`, `.gitattributes`, and relevant `GIT_CONVENTIONS.md`. Abort if HEAD changed unexpectedly, the wrong worktree is in use, or existing staged changes are present (unless you can prove they belong wholly to this checkpoint and obtain fresh approval). Do not enter or change `RAG-router`.
2. Read actual `project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md`, `project_plan/GROUP5_BASELINE_AND_RISK_REGISTER.md`, `configs/group5_scorecard_v1.json`, `results/group5_5_1_baseline_evidence.json`, `scripts/collect_group5_baseline.py`, the B7v closure report/BOM, B7u5 freeze manifest and the B7u1a checkpoint manifest. Locate Option G's exact 287 paths in eight groups, rather than inventing an approximation. Record absent or conflicting paths.
3. Hash all relevant manifests and immutable artifacts; verify B7v six-check verifier, 62-file candidate freeze and 198-file B7u1a snapshot if available. Verify working-tree candidate bytes against the applicable freeze, distinguishing a frozen 62-file subset from a larger 287-file checkpoint.
4. Capture the full **before** Git state, including status and file hashes. Inventory ignored/untracked-sensitive locations without opening or copying secret content unnecessarily.
5. Verify a clean-enough staging index and check for unmerged paths, Git LFS pointer/data traps, submodules, symlinks outside repo, Windows case-insensitive path collisions, large binaries and malicious hook behavior. Never disable protections silently. Run hooks only if they are audited and safe to run offline; if not, STOP and explain.

## Phase 1 — deterministic reviewed allow-list (no Git writes yet)
1. Build a machine-readable `results/group5_5_1a_reviewed_checkpoint_manifest.json` and a human-readable `project_plan/GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md` containing **every proposed path**, originating eight-group label, tracked/untracked status, SHA-256, size, classification (source, test, script, config, plan, results), inclusion rationale, and relevant hash/provenance references. Use stable sorted paths and normalized relative paths. Never represent an excluded path as committed.
2. Reconcile the proposed 287 paths with the current repo. If the set differs, disclose every difference and its reason. **Do not silently broaden** the checkpoint to bring in new unrelated files. If a required candidate file is missing, has conflicting hashes, or falls under the exclusion list, STOP and request a decision rather than creating a partial-but-labelled-complete commit.
3. For every tracked modification, inspect its diff against HEAD. For every untracked inclusion, inspect full contents or a safe bounded equivalent and classify it. Check for unintended generated data, secrets, personal data, credentials, host-specific absolute paths, excessive file size, executable scripts with unexpected network/write behavior, and inclusion of protected evaluation material.
4. Perform a secret scan on the **exact candidate staging payload**, not only filenames. Include patterns for tokens, private keys, passwords, API headers, connection strings and accidental `.env` dumps; redact any findings in reports. If a scanner is unavailable, perform conservative in-repo inspection and record limitations. Any plausible secret or user-private content is a **STOP**, not an invitation to auto-redact project source.
5. Preserve all known failures and exposed evaluation provenance. Do not edit, skip, xfail, rename or delete `tests/test_b7t_proposal_policy.py` or other historical failures. Ensure no protected TEST datasets, blind sets or unauthorized third-party assets are included.
6. Produce a complete dry-run stage list and expected status changes, and explain excluded dirty paths. For each path record whether it is new, modified, or unchanged relative to HEAD. No staging yet.

## Phase 2 — guarded local checkpoint commit
Only if all Phase 0/1 gates pass and Option G's approved scope can be honored:
1. Reconfirm Git branch, HEAD, clean staging area, frozen file hashes and expected 287-file set (or an explicitly justified strict subset that still reproduces the candidate; if not, STOP for owner approval).
2. Stage **exact approved paths individually** using `git add -- <exact-path>` or an equivalently safe manifest-driven mechanism with correct path escaping. Never stage deletions merely because they appear in `git status`.
3. Inspect `git diff --cached --name-status`, `git diff --cached --stat` and content diff for every staged path. Validate the staged path set exactly equals the approved allow-list; compare staged blob bytes to preflight hashes. Recheck secrets against staged content. Confirm `.env.example`, `Progress.md`, all 69 historical deletions, ignored artifacts/data/indexes, and unrelated files are not staged.
4. Confirm that no pending file edit occurred during checks. If any path drifted, unstage **only paths staged by this task** using `git restore --staged -- <exact-path>` after recording the attempt; do not reset the worktree. Rebuild the review and STOP.
5. Create exactly one **local commit** using a clear message such as `chore(group3): checkpoint local workbench candidate for phase 5` (adjust if repo conventions require). Do not amend previous commits, tag, push or trigger remote operations. If hooks or commit failure occurs, preserve the state and report, do not bypass hooks or retry blindly.
6. Verify the new commit's full SHA, parent, tree, diff/name-status and content hashes; run checks to ensure the selected candidate reconstructs from the commit. If important ignored data is required at runtime, explicitly document it as a separate external, *not versioned*, dependency, not reproducibility from Git alone.
7. Confirm all unrelated dirty changes remain as before; the commit should not make unrelated deletions disappear or update the old worktree. Explain that a successful commit versions code/config/tests/documents but not the 10,487,096-vector local index or protected/private data.

## Phase 3 — regression and integrity gates
- Run `python scripts/dev.py doctor` in the existing environment, offline. At minimum run the B7v handoff verifier and focused contract/request-boundary/workbench tests. If practical run the same portable suite expression as B7v using no cache writes and offline environment variables; never silently treat a partially run suite as a full regression. Report exact commands, pass/fail/skip counts and **full failing test IDs**.
- Compare to **38 known B7t failures**. New failing IDs or changed frozen hashes => NO GO, preserve evidence. Passing B7t tests should be explained, not assumed. The variable Ollama skip may legitimately differ; record exactly why.
- Verify unchanged index/config hashes, B7u1a snapshot, B7u5 outputs, Phase 5 scorecard hash (expected prefix `92d432fc`), no protected TEST access, and no runtime source changes during the task.
- Verify zero remote calls, paid usage, installation, index writes and unrelated staged files. If a hook performed an unapproved operation, disclose and do not mark the task clean.

## Required outputs
- `project_plan/GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md`: before/after state, eight-group inventory, exceptions, security review, staged diff summary, rollback/reconstruction recipe, risks, known dirty paths, and explicit verdict.
- `results/group5_5_1a_reviewed_checkpoint_manifest.json`: stable sorted allow-list, source hashes, exclusions, checked freeze IDs, commit SHA if completed, and reproducibility caveats.
- `results/group5_5_1a_checkpoint_verification.json`: verified commit/tree/candidate hashes, command outputs/counts, regression disposition and invariants. No secrets or copied private artifacts.
- Optional tiny offline verifier script/test, only if necessary and itself explicitly reviewed and included in staged scope. Do not create a large new test system or change behavior.
- A concise completion report to the owner: `GO` if one local commit is verified with all constraints; `CONDITIONAL GO` if a safe manifest exists but a checkpoint cannot be completed; `NO GO` for integrity, secret, staged-scope, regression, or authorization failures. State **local engineering only** and **no independent validation / no network release** in every verdict.

## STOP gates and escalation
STOP immediately for a missing approved path list, mismatch in candidate freeze, unexpected Git staging/commit effects, plausible secret, unavailable safety-critical report, unsafe hook, unapproved large asset, protected test file, new unauthorized backend operation, unexpected regression, or need for a destructive Git action. Do not forge a release-ready state or silently accept a smaller implementation. Preserve the evidence and ask for the narrowest specific approval required.

## Acceptance checklist
- [ ] Exact branch/HEAD and dirty state recorded; other worktree untouched.
- [ ] Approved path allow-list reconciled and reviewed file by file; exclusions enforced.
- [ ] No secrets, data, index files, frozen TEST, unrelated deletions, `.env.example`, or `Progress.md` staged.
- [ ] Local commit exists **only if all gates passed**, verified by SHA/tree/staged-scope audit; no push or tag.
- [ ] Candidate, checkpoint and frozen-evidence hashes match; runtime unchanged.
- [ ] Known 38 failing tests kept visible and no new regression failures introduced.
- [ ] Explicit operational limitations and independent-release blockers remain documented.

The **next** separately approved tasks are Phase 5.2 (independent evaluation preparation, no collection yet) and Phase 5.3 (offline bounded proposals). Do not start either as part of this checkpoint.

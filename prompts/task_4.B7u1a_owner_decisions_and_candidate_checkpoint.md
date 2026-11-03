# Task 4.B7u1a — Record Owner Decisions and Preserve B7 Candidate Checkpoint

## Role and authorization
You are Claude Code working in `C:\Om\Codes\RAG`. This is a bounded **decision-recording and reproducibility checkpoint** task, not B7u2/B7u3 implementation, not a production release. The project owner has approved the **eight recommendations listed below** by saying “okay go ahead” after reviewing the B7u1 findings. Record those decisions faithfully as approved policy defaults; do not interpret approval as permission for human recruitment, purchases, live network exposure, model training, or wholesale Git operations.

Do not ask the owner to repeat already approved decisions. If a concrete technical obstacle prevents safe completion, document it and stop that part without widening scope.

## Authoritative context to read and reconcile
Read the actual working-tree code and these files if present:
- `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`
- `project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md`
- `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`
- `project_plan/GROUP3_B7U1_PREFLIGHT_AND_CURRENT_STATE.md`
- `project_plan/GROUP3_B7U1_PILOT_PREPARATION.md`
- `project_plan/GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md`
- `prompts/task_4.B7u1_product_contract_and_independent_pilot.md`
- `prompts/task_4.B7u2_catalogue_provenance_and_coverage.md`
- `prompts/task_4.B7u3_execution_request_boundary.md`
- `prompts/task_4.B7u4_explicit_task_workbench_and_answer_contract.md`
- `prompts/task_4.B7u5_blind_evaluation_and_browser_audit.md`
- `prompts/task_4.B7u6_bounded_parser_comparison.md`
- `project_plan/GIT_CONVENTIONS.md`, `Progress.md`, and the relevant current source/tests.

Actual source and fresh measurements take precedence over historical reports. The last observed branch was `main` at `62e23fb`; **do not assume it is still so**. Last observed worktree contained 69 tracked deletions, 14 tracked modifications, substantial untracked B7 work, and an unrelated `RAG-router` worktree. Respect every pre-existing change.

## Approved owner decisions (record explicitly, with date and provenance)
1. **Interaction**: Option A — an explicit, reviewed filing-task workbench — is the bounded initial product milestone. Natural-language first-turn financial Q&A remains a *separate future product objective*, not promised by A, not silently dropped, and not implemented now.
2. **Exposure**: single-user **loopback-only** development; no LAN/public/shared deployment. No binding to `0.0.0.0` for the new workbench. Networking exposure requires separate authenticated-ingress and threat review.
3. **Output policy (prospective)**: punctuation-only and emoji-only output is unusable and should not yield `answered`. Substantive dense responses require useful content and at least one valid in-scope citation; uncited insufficiency should be an explicit abstention. Preserve a legitimate short numeric exact-fact answer with accession/unit evidence, and do not assume citation-ID validity proves factual entailment. This task records policy; it **does not edit the generator**.
4. **Supported scope**: one verified CIK, 10-K, explicitly chosen four-digit FY in the relevant supported window; explicitly selected any-available-year narrative if already supported by contract; one enabled exact XBRL tag or bounded literal-topic narrative task. No fabricated comparison, arithmetic, multi-year/multi-company fan-out, quarter/form, or present-day interpretation. Explain unsupported requests rather than silently narrowing them. Keep distinct windows (dense FY1993–2020; structured FY2016–2020), exact scope, no unscoped or structured-to-dense fallback.
5. **Annotation**: approve **planning and preparation** for the proposed 240-request independently double-labeled pilot. No participant recruitment/contact, raw-question collection, spending, external service, annotation execution, or blind evaluation until consent/retention, independent reviewers/custodian, permissions, and resource plan are separately approved. Six developer-added rules in `src/eval/natural_schema.py` require external review first.
6. **Legacy route**: keep default legacy `/query` unchanged and strictly local-only for now. Its exposure risk must be explicitly included in B7u3 security assessment; if *either* execution route is exposed beyond loopback, both require appropriate request-boundary controls or the unsafe route must be disabled. This task does not alter routing modes.
7. **Checkpoint**: establish a reviewed and reproducible **non-destructive snapshot** of the current B7 candidate before future edits. Prefer manifest + SHA-256 plus isolated backup copies under a git-ignored checkpoint/scratch directory. Do **not** stage, commit, tag, push, reset, clean, restore, or move anything; Git commit/tag requires distinct explicit authorization and is not inferred from “checkpoint.” Include untracked candidate files and their bytes, not just HEAD-relative differences.
8. **38 failing B7t tests**: preserve original tests and raw verdict. Treat them as 38 known, unresolved baseline failures **only if reproduced at task start**; do not xfail, skip, delete, weaken, change gate thresholds, or claim an all-green suite. Any new failure is a regression. B7t remains unimplemented until proven otherwise.

## Deliverables and procedure

### A. Read-only preflight
1. Record branch, HEAD, `git status --short` (including untracked), `git worktree list`, ignored paths, and safe available disk space. Never enter or repair the old worktree.
2. Read the B7u1 product contract and gap assessment. Confirm existing approvals are still blank before setting them; retain the proposed-versus-approved distinction for unselected Options B/C and unrestricted Q&A.
3. Identify exact B7 candidate file inventory from live call graph, B7u reports and `git status`: source, UI, API, tests, configuration, and any relevant untracked files. **Do not blindly include all 187 untracked files**. List each inclusion and exclusion rationale. Avoid .env secrets, model weights, indices, user data and unrelated screenshots. Inspect for secrets before copying any candidate file.
4. Capture SHA-256 for protected reference files (`.env.example`, `Progress.md`, index config, frozen B7s/B7t manifests/results/ledger, and other frozen inputs) without modifying them.

### B. Record approvals without rewriting history
1. In `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`, update the owner-decision fields 1–8 to reflect the eight approved **defaults above**, including the limited nature of decision 5 and the non-committing nature of decision 7. Preserve existing content and prior proposal wording; append a dated decision addendum rather than silently rewriting the narrative. If original table rows have five pending boxes and three separate proposals, update those fields carefully; do not invent an owner's initials or signature. Write “Approved in chat, 2026-10-28; recorded by Claude Code; no formal signed acceptance.”
2. Add a compact `project_plan/GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md` explaining decisions, explicit nonauthorizations, how to reproduce/verify checkpoint, known issues and next gate.
3. If existing milestone prompts remain untracked, **do not overwrite them**. Create a proposed diff/addendum for A0–A5 from `GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md` in the new checkpoint report, without applying them to u2–u6 unless separately approved. Carry their safety constraints into the upcoming task recommendation.
4. `Progress.md` is already user-modified. Preserve it byte-for-byte in this task; offer a ready-to-paste entry in the report rather than editing it.

### C. Build a recoverable, non-destructive candidate snapshot
1. Pick a git-ignored destination (e.g. `artifacts/group3_b7u1a_checkpoint/<UTC-timestamp-or-content-hash>/`) **only after** verifying `git check-ignore -v`, enough disk, and that destination does not already contain unrelated data. Record chosen path. Preserve original relative paths within snapshot. Copy only selected candidate source/test/config/prompt files, not original raw data, models, caches or indexes. Do not take a symlink-following recursive copy.
2. Write a manifest (small, trackable metadata may be under `results/group3_b7u1a_checkpoint_manifest.json`) with schema version, UTC capture time, HEAD, dirty counts, candidate/source-fingerprint list, inclusion rationale, copied relative destination, SHA-256 and byte count per file, and exclusion policy. **Do not put secrets, raw source questions, private files, absolute home paths, or large artifact payloads into trackable metadata.** This manifest can point to a git-ignored local snapshot; explicitly state it is not portable to a fresh clone unless the snapshot is separately preserved.
3. Verify every snapshot copy byte-for-byte by SHA-256 and a sample restore-to-temp verification only: compare against originals, never overwrite originals. Record how to recover one file safely in a future manually approved rollback. Snapshot must be immutable after verification for this task.
4. Confirm no protected/frozen file changed and no unrelated paths were deleted or restored. A snapshot is not a clean Git tree and does not confer release authority.

### D. Re-establish regression evidence
1. Use offline environment and fake backends; use `.venv` interpreter; avoid downloads and pytest cache writes. Run `scripts/dev.py doctor` and the portable suite (or precise equivalent) at least once. Capture complete output to a **git-ignored log**, then write counts into the small summary.
2. Repeat the focused B7t tests and distinguish `tests/test_b7t_proposal_policy.py` failures from all others. Historical reference: before B7u1, 38 failed/5,062 passed/39 deselected; after 58 schema tests, 38 failed/5,120 passed/39 deselected. Counts may evolve; use current actual results.
3. Do not repair B7t or alter frozen oracles, validator thresholds or source files in this task. A newly failing test beyond the known set is a STOP and must be reported. If environmental failure prevents test execution, report not run, not passed.
4. No browser UI changes or server exposure during this checkpoint task.

### E. Define the next authorized milestone without executing it
1. Report that **B7u3 (execution request boundary)** is the next recommended implementation task, specifically requiring review of legacy `/query` and confirmed `/query/execute`; do not implement it here. B7u2 catalogue work can be planned in parallel but must not weaken scope; B7u4 UI depends on security boundary before exposure.
2. The B7u3 implementation must start from this manifest, add pre-change behavior characterization tests, define loopback session/Origin/content-type/body-size/duplicate-JSON-key handling, implement bounded single-use/idempotent confirmation in an authorized design, distinguish Origin from authentication and tested TestClient behavior from real browser threats, and prevent duplicate provider expenditure on replay. Do not claim total exactly-once external billing without proof.
3. Preserve remaining constraints: no protected TEST use (0/3), no paid OpenRouter, no AWS, no network services, no data/model installation, no raw-index rebuild/write, no destructive Git operations, no silent default-mode change. Optional language parser training B7u6 stays deferred pending independently collected data.

## Acceptance criteria
- All eight decisions correctly recorded with their limits, with no unapproved policy implied.
- A verifiable **local** snapshot of the relevant B7 candidate exists and all included SHA-256/bytes match originals; no secret/data/index leak.
- Protected reference files unchanged, including `.env.example` and `Progress.md`.
- The 38 B7t baseline failures are transparently reported (or any deviation diagnosed); no new regression unaccounted for, no changed tests/oracles.
- No live API/UI/model/retrieval/generator code modified; no commits/staging/push.
- Deliver `project_plan/GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md`, the updated proposed contract's *decision section only*, small checkpoint manifest, and a concise STOP/GO readiness statement for **starting** B7u3, explicitly **not** for release.

## Final response format
Return:
1. `TASK 4.B7u1a VERDICT` (checkpoint complete or blocked).
2. Exact owner-decision recording and remaining independent-human gates.
3. Snapshot path, counts/bytes/hashes and recovery limitations.
4. Git/frozen file before–after integrity results.
5. Fresh doctor, focused and portable test counts; identify the known 38 failures by file.
6. Files created/modified and forbidden-action counters.
7. Clear next-step prompt recommendation: `task_4.B7u3_execution_request_boundary.md`, with the A0/A3 addenda applied only after separate owner authorization.

**Stop at this boundary. No B7u2–B7u6 code. No release.**

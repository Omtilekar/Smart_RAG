# Group 3 B7u1a — Owner decisions and B7 candidate checkpoint

Date 2026-10-28. Written by Claude Code (same lineage as the B7 work; **not independent**). Scope: decision recording and a reproducibility checkpoint. No source, test, config, generator, UI or routing file was modified; nothing was staged, committed, tagged, pushed, reset, cleaned or restored.

## 1. Decisions

Approved in chat, 2026-10-28; recorded by Claude Code; no formal signed acceptance. The full table is the addendum (section 7) of [GROUP3_B7U1_PRODUCT_CONTRACT.md](GROUP3_B7U1_PRODUCT_CONTRACT.md); the original proposal text there is preserved. Summary: (1) Option A workbench is the initial milestone and first-turn Q&A is a separate future objective; (2) single-user loopback only, no `0.0.0.0`; (3) prospective output policy — no `answered` for punctuation/emoji-only, substantive dense answers need a valid in-scope citation, uncited insufficiency abstains, short numeric exact-fact answers preserved, **generator not edited**; (4) supported scope exactly as in the contract, no fallbacks; (5) pilot **planning and preparation only**; (6) legacy `/query` unchanged, local-only, in B7u3's threat scope; (7) non-destructive snapshot, no Git commit/tag; (8) the 38 B7t failures are an unresolved baseline, untouched.

**Explicit non-authorizations:** recruiting or contacting anyone, collecting raw questions, spending, external services, annotation execution, blind evaluation, network exposure, model training/download/install, AWS, paid OpenRouter, protected TEST (0/3), index writes, any Git write, B7u2–B7u6 implementation, release. Options B, C and unrestricted Q&A remain *proposed*.

**Remaining independent-human gates:** consent and retention text; named independent custodian and at least two annotators who did not build the candidate; external review of the six developer-added validator rules in `src/eval/natural_schema.py` (see [pilot preparation](GROUP3_B7U1_PILOT_PREPARATION.md) section 1); resource plan; authenticated-ingress/threat review before any exposure beyond loopback.

## 2. Checkpoint

- **Snapshot:** `artifacts/group3_b7u1a_checkpoint/20261028T061125Z/files/<original relative path>` — git-ignored (`.gitignore:26 /artifacts/`), 107 GB free before copying, destination did not exist, no symlinks followed.
- **Manifest:** `results/group3_b7u1a_checkpoint_manifest.json` (77,933 bytes, SHA-256 `fc93bfa48c5c695f98066cff289ecca15bb1da013fa54e6c30ee56086d1d8da3`). Records schema version, UTC time, HEAD, dirty counts, per-file path/state/rationale/bytes/SHA-256, reference hashes, exclusion policy. Relative paths only; no absolute home path, secret or question text.
- **Contents:** 198 files, 20,959,187 bytes — 12 tracked-modified (the 14 modified minus `.env.example` and `Progress.md`) and 186 untracked: `src/**` (including `query_contract.py`, `period_intent.py`, `identity_boundary.py`, `natural_schema.py`), `tests/**`, `configs/group3_*`, `scripts/*group3*`, `prompts/task_4.B7*`, `project_plan/GROUP3_*`, `results/group3_*.json`.
- **Excluded (78, each with rationale in the selection rules):** the 69 tracked deletions (unrelated prompt/plan removals), `.archify/`, `CLEANUP_ANALYSIS.md`, architecture diagrams and the screenshot. Never included: `.env`, `data/`, models, indexes, caches, logs, `artifacts/` contents. Secret-pattern scan over all 198 candidates: 0 hits. Nothing over 5 MB.
- **Hash-only (not copied):** `.env.example`, `Progress.md`, the index config, B7t manifest, B7s result and ledger, B7t baseline; plus 8 unmodified tracked call-graph files (`dependencies.py`, `concepts.py`, `aliases.py`, `cache.py`, `production.py`, `xbrl_lookup.py`, `guards/output.py`, `config.py`), whose bytes are recoverable from HEAD.
- **Verification:** an independent pass re-hashed all 198 snapshot files against the manifest and the live originals — 0 mismatches, 0 drift; all set read-only; a sample restore of `src/api/query_contract.py` to a temp directory matched. Two copied scripts (`validate_group3_b7o_final_independent.py`, `validate_group3_b7s_independent.py`) contain an absolute home path in their *content*; that is in the local snapshot only, not in the manifest.

**Limits.** The snapshot is *not* a clean Git tree, not a release, and not portable: the manifest points into an ignored directory and a fresh clone would lack it. Read-only bits are advisory on Windows, not tamper-proof. It captures bytes at capture time; later edits will diverge, and `git` will not show the difference. Preserve `artifacts/` separately if it matters. Tension noted: `GIT_CONVENTIONS.md` says to commit per subtask and push each session, but a commit/tag was not authorized, so the candidate is still unversioned.

**Recover one file (future, manually approved rollback only):**
```text
copy artifacts\group3_b7u1a_checkpoint\20261028T061125Z\files\<path>  <temp-or-target>
sha256 must equal the manifest's files[].sha256 for <path>
```
Restore to a temp location first and diff; never overwrite a live file without approval.

## 3. Integrity (before → after)

Candidate and frozen files were hashed at the start of B7u1 and again here; all equal, including `.env.example` (`07d15752…`), `Progress.md` (`399942c5…`), the index config (`88d03cbe…`) and the B7s/B7t artifacts. Git state: 69 deleted, 14 modified (unchanged), untracked 195 at start of this task plus this task's new files. HEAD `62e23fb`, branch `main`, `RAG-router` worktree untouched.

## 4. Regression evidence (offline, fake backends, logs in git-ignored `artifacts/group3_b7u1a_logs/`)

| Run | Result |
|---|---|
| `scripts/dev.py doctor` | Required checks PASS; local data and CUDA available |
| Focused (B7t policy, confirmed contract, confirmed API, B7n output) | 38 failed, 313 passed |
| Portable suite (`not local_data and not gpu and not model and not generation_api and not ollama`) | 38 failed, 5,120 passed, 39 deselected — identical to the post-B7u1 reference; 0 failures outside the B7t file |

The 38 failures are all in `tests/test_b7t_proposal_policy.py`. B7t remains unimplemented and untouched. Not run: browser, real index, real provider, TEST.

## 5. Proposed addenda A0–A5 (text only; not applied to u2–u6)

The exact wording is in [GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md](GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md) section 4. Carry into the next task, pending separate owner authorization: **A0** (record hashes before editing; baseline is exactly the 38 named failures; no commit/stage/push; no installs, paid calls, TEST, index writes) and **A3** (decide legacy `/query` scope; write characterization tests for duplicate JSON keys, oversized bodies, media types and Origin on both modes before changing behaviour; write a short loopback-session design note first). A1, A2, A4, A5 apply to u1, u2, u4, u5.

## 6. Next gate

**Recommended next task:** `prompts/task_4.B7u3_execution_request_boundary.md`, starting from this manifest. It must: add pre-change characterization tests; define loopback session, Origin, content-type, body-size and duplicate-key handling; implement bounded, single-use/idempotent confirmation within an approved design; treat Origin as provenance rather than authentication; separate TestClient evidence from real browser threats; prevent a second provider call on replay without claiming external exactly-once billing; cover both legacy `/query` and `/query/execute`. B7u2 may be planned in parallel without weakening scope; B7u4 waits on B7u3 before any exposure; B7u6 stays deferred.

**Readiness: GO to *start* B7u3 under A0/A3 once the owner authorizes those addenda. Not a release statement.**

## 7. Ready-to-paste `Progress.md` entry (not applied)

```text
## 2026-10-28 — Group 3 B7u1a: owner decisions recorded, B7 candidate checkpoint
- Eight B7u1 recommendations approved in chat and recorded in GROUP3_B7U1_PRODUCT_CONTRACT.md section 7 (no signed acceptance). Annotation approved for planning only.
- Non-destructive snapshot of 198 candidate files (20,959,187 bytes) under git-ignored artifacts/group3_b7u1a_checkpoint/20261028T061125Z/; manifest results/group3_b7u1a_checkpoint_manifest.json; verified byte-for-byte. No Git write performed.
- Baseline unchanged: 38 B7t proposal-policy failures (all in tests/test_b7t_proposal_policy.py); suite not green. B7t unimplemented.
- Next: B7u3 execution request boundary (needs separate owner authorization of A0/A3).
```

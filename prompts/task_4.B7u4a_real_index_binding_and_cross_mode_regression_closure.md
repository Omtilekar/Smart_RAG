# Task 4.B7u4a — Real-Index Binding and Cross-Mode Regression Closure

## Role and task boundary

You are Claude Code acting as a careful implementation and validation engineer in `C:\Om\Codes\RAG`. This is **B7u4a, a local-only closure task**, not approval to release, broaden capabilities, train a language model, or redesign Group 3. Work from the actual working-tree source and the report/artefacts listed below, not from assumptions about HEAD. **Do not begin B7u5 or B7u6.**

Your goal is to close (or explicitly leave blocked with reproducible evidence) four remaining B7u4 concerns:

1. Verify that the **real running opt-in `workbench_v1` app** reads the version-56 dense coverage inventory only when both the frozen index identity and actual table version match, and fails closed to `unverified` on discrepancies.
2. Investigate the **intermittent `confirmed_scope_v1` multi-scenario Chrome failure**. Establish whether it is a product bug, test oracle/race, session problem, or unresolved; do not label it harmless merely because reruns passed.
3. Independently audit the changed `tests/test_b7u2a_dense_metadata_coverage.py` isolation guard and prove that catalog/coverage/suggestions are never execution authority.
4. Specify and verify the **dense-only CIK limitation** in current workbench: some verified indexed CIKs are nameless in the XBRL catalogue and the unchanged validator rejects them. Do not introduce a validator bypass or automatically allow them to run. Make the user-facing limitation accurate; propose a later separately approved capability if appropriate.

The deliverable is code **only where a minimal, evidenced fix is needed**, fresh automated and real-browser evidence, a concise report, and clear GO / CONDITIONAL GO / NO GO gates. Preserve security and financial-scope invariants.

## Project facts to verify, not blindly assume

- Repository: `main`, historically `62e23fb`; candidate remains heavily dirty/uncommitted. Inspect actual `git status --short`, `git worktree list` and fingerprints before edits. Preserve unrelated 69 tracked deletions, other modifications, `.env.example`, and the separate `RAG-router` worktree. Do not stage, commit, tag, push, reset, clean or restore.
- B7u1a snapshot: `artifacts/group3_b7u1a_checkpoint/20261028T061125Z/`, 198 files, corresponding manifest `results/group3_b7u1a_checkpoint_manifest.json`; B7u3 and B7u3a backups exist. Verify integrity read-only. Create a new **path-specific pre-edit backup** with SHA-256 manifest before any allowed edit. Do not overwrite existing backups.
- B7u3a: request boundary is enforced by default, including injected dependencies; local-only entrypoint `python -m src.api.local_server`. Explicit test-only `request_boundary="off"` remains a trusted in-process exception, never accepted by real dependency construction or the local entrypoint. Loopback/Host/Origin/session, JSON, 64 KiB, strict parsing, confirmation plan and replay protection must remain intact.
- B7u2: offline `src/router/catalogue.py`, `configs/group3_entity_catalogue_v1.json` and report; no unreviewed aliases promoted. The 31 legacy aliases have zero independent reviewers; 27 quarantined seeds must stay disabled. Keep 53 name collisions visible.
- B7u2a: `configs/group3_dense_coverage_inventory_v1.json`, index identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`, LanceDB table version **56**, 10,487,096 rows, 25,785 indexed CIKs, 90,239 `(CIK,FY)` pairs, FY 1993–2020. Audit report and scanner; these are expected values to confirm, **not** a reason to force the test to pass. `fragment_ids()` was observed to ignore restriction in LanceDB 0.37: do not use a fragment-specific scan as a bounded proof.
- B7u4: new opt-in `workbench_v1` separate from `legacy` (default) and `confirmed_scope_v1`; no auto company prefill; official name candidate selection; three coverage states; output contract; New Chat clears plans; execution note is immutable; 15/15 real Chrome workbench scenarios passed including **measured** `innerWidth=390`, and 14/14 mutant faults detected. Remaining B7u4 findings are the four items in the goal above.
- Portable suite historical post-B7u4: **38 failed, 5,538 passed, 2 skipped**, same 38 failing IDs in `tests/test_b7t_proposal_policy.py`. Do not hide, delete, xfail, weaken, or silently relabel them. Record actual baseline and final IDs; additional failures are regressions.
- B7s/B7t frozen manifests/ledgers, `Progress.md`, `.env.example`, index config, production index and SQL must remain untouched. Protected TEST budget **0/3**. No paid/external provider, AWS, package/model/data downloads, new network services, indexing/rebuilds, or index/SQL writes. Owned loopback only with fake generation provider.

Read the actual documents before implementation:
- `project_plan/GROUP3_B7U4_WORKBENCH_AND_ANSWER_CONTRACT_REPORT.md`
- `project_plan/GROUP3_B7U4_WORKBENCH_DESIGN.md`
- `results/group3_b7u4_workbench_validation.json`
- `results/group3_b7u4_browser_traces.jsonl`
- `results/group3_b7u4_mutants.json`
- `results/group3_b7u4_corrections_ledger.jsonl`
- `project_plan/GROUP3_B7U2A_DENSE_METADATA_VERIFICATION_REPORT.md`
- `project_plan/GROUP3_B7U3A_BROWSER_AND_SECURITY_REPORT.md`
- `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`
- the live code and relevant tests. If any path differs or is missing, record it and inspect the replacement rather than inventing content.

## Phase 0 — preflight and exact baseline

1. Produce preflight manifest of HEAD/worktree, the specific current source hashes, test names and frozen data identities. Explain that HEAD alone is not the candidate.
2. Run `python scripts/dev.py doctor` and a focused baseline for workbench, confirmed mode, request boundary, catalogue and metadata coverage; then the same portable test selection already used by the project. Force offline mode and disable pytest cache writes (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`) where compatible. Record full failing node IDs rather than just totals.
3. Snapshot all files that could be touched (including relevant tests), with a copy/hash recovery procedure and an explicit allow-list in the report. Proposed edit scope, **only if justified**: `src/api/{app.py,query_contract.py,dependencies.py,service.py}`, `src/api/static/{app.js,index.html,styles.css}`, inventory binding adapter if already present, and a small number of named tests/harness scripts. Prefer no edits for a clean verification. If any other path is essential, document why before changing it.
4. Confirm that the real app uses `workbench_v1` only when explicitly requested and that both other modes retain their intended behavior. Never change default mode.

## Phase 1 — actual read-only index binding

This gate requires a **real app assembled against the real local index**, not a mock inventory-version provider. The generation provider must be fake/deterministic and make **no paid calls**. If production dependencies would load a model or require forbidden network, stop and report the blocker; isolate just the authentic metadata-binding object only if the report accurately distinguishes it from end-to-end real app proof.

- Read the **actual** LanceDB table version, identity and metadata from its storage via the application's normal dependency path or a minimal read-only adapter. Do not infer version solely from the JSON inventory or the frozen config.
- Check exact index identity/version match and verify at least representative CIK/FY `present` cases (including known indexed/XBRL-overlap and dense-only CIK) against the verified inventory. `present` asserts an indexed chunk exists for that CIK/FY, **not** that a filing/answer/fact is available.
- Verify `absent` is possible **only** from a complete inventory matched to the current index; force mismatched version, wrong identity, missing manifest, partial/incomplete flag, malformed input, bad checksum and unreachable index to `unverified`, not `absent` and never `present` from stale data.
- For every test case, capture `actual_table_version`, `actual_identity`, `inventory_version`, `inventory_identity`, validation state, coverage result, backend-call deltas, and response behavior; keep paths/credentials out of public traces.
- Do not enumerate all vectors again, scan embedding columns, search full index without CIK/FY predicates, write LanceDB, or change any index hash. If identity/version retrieval would be expensive, profile and document it first.
- XBRL submissions and exact XBRL fact coverage must remain independently represented; neither is allowed to substitute for dense-index proof. Catalogue availability must never mint an `AuthorizedQuery`.

## Phase 2 — confirmed-mode intermittent browser failure

- Recover B7u4's **raw** failed browser scenario and corrected/retry traces. Record scenario ID, initial/final state, request IDs, URL/mode, observed network status, session/plan IDs (redacted), accepted task, backend deltas, UI state, expected and actual. If logs do not identify failure precisely, describe that as missing evidence.
- Create **reproduction first**: an isolated deterministic test for any suspected race (interleaved prepare/execute, session reset, New Chat, concurrent requests, delayed response) and a multi-scenario Chrome run across `confirmed_scope_v1` using real mouse and keyboard events. Use bounded state-based waits (network/request completion), not arbitrary sleeps as an oracle.
- Run repeated, predeclared finite trials of the failing sequence; keep the raw first failure, all later passes and all newly observed failures. Do not modify frozen B7s/B7t/B7u4 traces or retrospectively repair the oracle. If harness weakness is found, add an append-only correction record with independent evidence from server logs.
- If a genuine defect is reproduced, propose the smallest fix and write a failing regression test **before** editing. Preserve confirmed and workbench mode behaviors and session anti-replay protections. If inconclusive, explicitly leave gate blocked, with reproducible follow-up instructions.
- Browser environment: owned local fake-backend server only. Verify actual Chrome version, viewport measurements, mode selector/status and session initialization. Include a measured desktop and narrow (~390 CSS px) pass when available. If resize cannot be proven, say `NOT RUN`; B7u4's prior mobile success does not replace mode-specific evidence where needed.

## Phase 3 — isolation and authorization audit

- Review the exact diff in `tests/test_b7u2a_dense_metadata_coverage.py` permitting inventory file reference in two live modules. Determine whether this was a narrow import adjustment or weakens a meaningful test guarantee; do not rubber-stamp it.
- Trace taint/data flow: `catalogue search → displayed suggestions/coverage → user selection → strict validation → plan/digest/session → execute_authorized → filtered backend`. Record every point where metadata might be treated as authoritative; explain how explicit user choice is separated from eligibility and execution.
- Probe forged catalogue `present` flags, incorrect CIK/FY coverage, stale inventory, ambiguous names, unmatched CIKs, disabled aliases, changed form/tag and tampered plan IDs. Each invalid/unauthorized request must produce **zero** XBRL/dense/provider calls and no cross-scope output. A legitimate reviewed task must still work.
- Ensure metadata cannot alter `ScopePolicy`, bypass the existing exact tuple XBRL path, authorize an unselected CIK, or inject filter predicates through untrusted fields. No unscoped dense fallback.
- Add a direct behavioral test that supersedes any overly permissive static guard. If guard adjustment is required, prefer a narrowly justified exception with negative tests rather than removing the guard.

## Phase 4 — dense-only CIK product limitation

- Verify the reported discrepancy: a CIK shown by the complete dense inventory but missing from the official-name candidate catalogue can appear as a nameless indexed entity yet fail the unchanged typed validator. Use at least one actual dense-only CIK from the inventory and show the exact rejection reason with fake backends.
- Do **not** make dense-only entries executable by bypassing the validator. Document whether the current approved contract allows direct CIK entry, and whether verified dense-only CIK execution would require a changed validator/catalogue-authority contract. If uncertain, mark it pending owner decision.
- Ensure UI labels communicate: `indexed metadata only`, `registrant identity not verified by this catalogue`, and `not currently executable` (or equivalent clear wording). Never claim that `present` proves a source filing or a valid answer. If current UI contradicts this, make only a minimal UI copy change with a regression test.
- Deliver a separate **future design recommendation** for CIK-only entry, with possible authoritative SEC identification and collision controls. This is not authorization to implement it now.

## Phase 5 — evidence and final gate

Create:
- `project_plan/GROUP3_B7U4A_REAL_INDEX_AND_CROSS_MODE_REPORT.md` — evidence, source hashes, exact tests and outcomes, unresolved items, corrections ledger references, rollback, release status.
- `results/group3_b7u4a_real_index_binding.json` — real-vs-fake provenance and expected/actual versions/identities, adversarial stale/failure cases.
- `results/group3_b7u4a_confirmed_mode_browser.jsonl` — raw scenario/trial records with unique IDs and network/backend deltas.
- `results/group3_b7u4a_isolation_audit.json` — guard diff evaluation, attacks/negative tests and authority trace.
- `results/group3_b7u4a_regression_manifest.json` — before/after hashes, baseline and final test IDs, known failures, skipped tests, frozen artifact integrity.
- New focused tests under descriptive `tests/test_b7u4a_*.py` only as needed. All new records must use valid JSON/JSONL (never concatenated JSON objects disguised as `.json`).

Rerun doctor, focused regressions, relevant B7u3a/B7u4 tests and the portable suite; compare exact failing node IDs to the preflight baseline. The 38 B7t failures may persist but cannot be erased or reported as passes. Explicitly disclose any other failure or skipped test and its significance. Rehash the full index tree/frozen files and checkpoint without modifying them. Record `git status` and account for every edited/created file. Do not append to `Progress.md` unless explicitly separately authorized; provide paste-ready text instead.

## Final decision matrix

Report each gate separately:

| Gate | PASS requires | On failure |
|---|---|---|
| A — authentic index binding | Actual current table identity/version checked, valid coverage, stale/incomplete -> `unverified` | NO GO on coverage promotion |
| B — confirmed cross-mode | Failure explained and fixed or independently evidenced harness issue, with real-browser regression | CONDITIONAL / NO GO if unexplained |
| C — authority separation | Adversarial catalogue/plan tests show zero unauthorized backend calls | NO GO |
| D — dense-only limitation | Reproduced, accurately shown, no implicit new execution authority | CONDITIONAL until explicitly scoped |
| E — regressions & integrity | Zero new failing IDs; frozen inputs and index intact | NO GO |
| F — browser fidelity | Real events, verified viewport(s), server-side trace reconciliation | CONDITIONAL if incomplete |

**Global verdict:** `GO` is possible only for **local-only engineering closure** when all required evidence passes. If browser intermittency or real-index identity remains unresolved, report `CONDITIONAL GO`/`NO GO` with an explicit blocker, never silently call it complete. **No outcome of B7u4a authorizes public/LAN/network deployment, B7u5 blind-evaluation claims, B7u6 parser work, or unrestricted first-turn Q&A.**

## Reporting format

Return: (1) status and decision matrix; (2) concise root cause/evidence per gate; (3) exact changed/created paths and hash diff; (4) real-index source of truth; (5) browser raw result incl. any unresolved trial; (6) negative/backend call counts; (7) doctor/focused/portable pass-fail-skip IDs and known 38 failures; (8) frozen/Git accounting; (9) next owner decisions. Do not imply a reviewer is independent if the same model lineage authored the implementation or oracles.

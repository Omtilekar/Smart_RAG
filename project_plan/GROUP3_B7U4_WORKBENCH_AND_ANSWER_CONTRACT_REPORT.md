# Group 3 B7u4 — Explicit filing-task workbench and answer contract: report

Date 2026-11-02. Developer-authored by the implementing agent; **not independent**. Design note (written before code): [GROUP3_B7U4_WORKBENCH_DESIGN.md](GROUP3_B7U4_WORKBENCH_DESIGN.md). Machine-readable: `results/group3_b7u4_workbench_validation.json`, `results/group3_b7u4_browser_traces.jsonl` (append-only, raw), `results/group3_b7u4_mutants.json`, `results/group3_b7u4_corrections_ledger.jsonl` (13 entries, append-only). Logs and screenshots: `artifacts/group3_b7u4_logs/` (git-ignored).

## Verdict: CONDITIONAL GO — local experiment only. NO GO FOR PUBLIC/LAN/NETWORK RELEASE.

Every hard gate has evidence: scoped execution, no prefill, New Chat reset, immutable result snapshot, output policy, honest coverage, unchanged B7u3a boundary, a **really measured 390 px** viewport, and no new test failure. It is CONDITIONAL, not GO, for two reasons stated plainly: (1) the freshness check that ties the dense inventory to the *running* index (`_running_index_identity`) was exercised only with fakes and synthetic probes; it was not run against the real production index/app (that needs the full Qwen/LanceDB startup, outside this task), and it fails closed to `unverified` when it cannot verify; (2) the pre-existing `confirmed_scope_v1` UI showed an unexplained **intermittent** failure in one multi-scenario run (see Limitations). Nothing is promoted: B7u5/B7u6 were not started; no release.

## 1. What was built (opt-in `workbench_v1`; legacy and `confirmed_scope_v1` unchanged)

- **Mode**: `create_app(query_contract="workbench_v1")` = the existing confirmed engine, boundary, plans and executor, plus output policy v2, read-only `GET /workbench/catalogue/search` and `/coverage` (not in OpenAPI), and `WorkbenchExecuteResponse` (adds `outcome_kind`). `local_server --query-contract workbench_v1` still binds loopback only. Free text is a reference note, never authority.
- **Catalogue view** (`src/api/workbench_catalogue.py`): loaded once; checksum-verified; only *official registrant names* are searchable (13,283 official or former registrant names). The 31 legacy aliases (0 independent reviewers) and 27 quarantined seeds are never returned. Whole-token containment only (no fuzzy, suffix-stripping, first-match, common-word auto-pick; an ordinary-word query gets a warning). Shared names list **all** CIKs with a warning. A CIK found only in the dense inventory is shown as "indexed chunks exist, no registrant name is identified" with no name invented and no pick button; the unchanged validator still rejects it (`scope_company_unknown`), so it is displayed honestly but not made executable (I did not widen the gazetteer).
- **Coverage display** (informational, three states, three sources): dense indexed chunks (CIK and CIK×FY), XBRL submissions and XBRL facts (CIK level), and exact `(CIK, FY, tag)` eligibility shown as "checked only when you run". Dense states are `unverified` unless the inventory is `complete`, its pair hash verifies, and its index identity **and table version** equal the running index's; any doubt, including a missing probe, shows `unverified` with the reason, never a stale `absent`. FY windows are not widened.
- **Output policy** (`src/guards/output.py` additive helper + `service.execute_authorized(output_policy=)`, workbench only): answered = useful text (a Unicode letter/number outside citation markers) **and** ≥1 citation already validated against the supplied in-scope evidence; punctuation/emoji/invisible/marker-only → `generation_failed`; usable but uncited text (including an honest "insufficient evidence") → `abstained` and is never shown as a sourced answer; no scoped evidence → `no_evidence`; structured facts keep accession+unit and never fall back to dense. `minimal.py` and `check_dense_output` are untouched.
- **UI** (`app.js`, `index.html`, `styles.css`): explicit state machine (`empty→editing→previewing→ready→executing→result|error`, mirrored to `data-wb-state`); candidate search with deliberate click selection; coverage panel; immutable run snapshot (note, plan id, label captured at click time); the preview is consumed client-side after Run; New Chat resets note, every field, preview, plan and coverage; late results after New Chat are discarded by token and run id (a provider call already started is **not** claimed cancelled); result bubbles show the outcome label, the accepted CIK/FY/form/task and the Execution ID, and never claim to answer the original question; narrow-width CSS.

## 2. Compact matrix

| Area | Evidence | Result |
|---|---|---|
| **Task correctness** | 51 contract tests: valid narrative/XBRL/any-year previews, 15 unsupported/malformed choices rejected at preview (ratio, 10-Q, FY outside 2016–2020 / 1993–2020, XBRL any-year, two CIKs, year list/string/bool, unknown tag, name-vs-CIK conflict, unknown CIK); preview touches 0 backends; prose never yields a plan; browser: backend received exactly the picked CIK/FY | PASS |
| **Catalogue** | collisions kept (53 shared names, 2+ CIKs for WALT DISNEY CO on the real file), alias/quarantine never searchable, dense-only shown nameless, tampered catalogue disables search but not manual CIK, 10 inventory-doubt cases + missing inventory all `unverified`, real-file freshness (identity `158e6b06…`, version 56) and mismatch cases | PASS |
| **Answer integrity** | 39 output tests (keep: cited prose, `42 [cite]`, structured number with accession, valid no-evidence; reject: 16 junk outputs, 4 uncited texts, wrong-year/wrong-company/unknown/mixed citations, cache-hit scope); confirmed-mode characterisation pins unchanged (response has no `outcome_kind`) | PASS |
| **Security** | B7u3/B7u3a suites and static-safety guards pass (784 passed in the focused run; full suite below); no `tests/conftest.py` edit; new modules are not in `BELOW_BOUNDARY_MODULES`; every B7u4 execution test uses an enforced session+plan | PASS |
| **UI / browser** | real Chrome over CDP, real mouse/key events, measured widths; 15/15 workbench scenarios + C3 (stale inventory) + G0 (legacy) PASS; the pristine UI FAILED N1, N2, S1 (reproduced defects) | PASS |
| **Tests** | doctor all PASS; full suite 38 failed / 5,538 passed / 2 skipped; the 38 failing IDs are identical to the baseline | see §4 |
| **Integrity** | git unchanged, no staging; B7u1a checkpoint 198/198; B7u3/B7u3a backups 8+8; index tree hash identical; frozen artifacts unchanged except the intended `service.py` | PASS |

## 3. Real-browser evidence (`results/group3_b7u4_browser_traces.jsonl`)

Harness `scripts/b7u4_browser.py` launches an isolated throw-away headless Chrome profile and a loopback fake backend (`scripts/serve_b7u4_fake_workbench.py`, synthetic catalogue/inventory, spies on dense/XBRL/provider/cache). Scenario expectations were written to `artifacts/group3_b7u4_logs/browser_matrix_plan.txt` before candidate scoring; the candidate was frozen (`candidate_freeze.json`, re-frozen with reasons recorded). **Viewport:** desktop requested 1280 → measured `innerWidth 1280`, `clientWidth 1280`; narrow requested 390 → measured **`innerWidth 390`, `clientWidth 390`, `scrollWidth 390`** (no horizontal overflow, Preview/Run fully inside the viewport, still no overflow after a result). This is a genuine emulated viewport (DevTools `setDeviceMetricsOverride`), not a resize that reports success. Waits are bounded polls; backend deltas come from the server.

| Scenario | Unmodified UI (confirmed mode) | Candidate (workbench) |
|---|---|---|
| N1 New Chat with a ready plan + note | **FAIL** (Run enabled, note/fields/readback persist) | PASS |
| N2 New Chat while a run is in flight | **FAIL** | PASS (late result discarded; provider completed server-side, not cancelled) |
| S1 note changed during a run | **FAIL** (result shows the newer note) | PASS (shows the run's own note) |
| E1 late Preview after an edit / W4 edit after Preview / D1 real double click / K1 keyboard / V1 390 px | PASS | PASS |
| P1 no prefill from prose; C1 shared-name search + deliberate pick; C2 dense-only CIK; C3 stale inventory; R1 result kinds; L1 latency; G0 legacy gate | n/a | PASS |

Search latency: server-side on the **real** catalogue after one 0.32 s load, 325 queries: p50 0.03 ms, **p95 18.5 ms**, max 22.2 ms (target ≤ 200 ms: met); visible feedback in the browser 202–231 ms (target ≤ 500 ms: met; mostly the 200 ms input debounce). These are in-process/one-machine measurements, targets not guarantees.

## 4. Tests and regressions

`dev.py doctor`: all required PASS. New targeted tests: `test_b7u4_output_contract.py` (39), `test_b7u4_workbench_contract.py` (51), `test_b7u4_ui_state.py` (15 + 1 opt-in browser test, which also PASSED with `RUN_B7U4_BROWSER=1`), `test_b7u4_mutants.py` (17). Full portable suite: **38 failed, 5,538 passed, 2 skipped** (skips: opt-in browser test; opt-in live OpenRouter). The 38 failing node IDs are **identical** to the start-of-task baseline (`artifacts/group3_b7u4_logs/failing_ids_*.txt`), all in `tests/test_b7t_proposal_policy.py`; **new failing IDs: none**. The suite is not green and the 38 were not xfailed, skipped or edited. The baseline overlapped my first source edits (disclosed; identical IDs to the earlier B7u2a baseline). The new static UI tests were run against the pristine backup copy: **12 of 15 fail there**, i.e. they would have caught the defects.

**Mutants (all caught; control clean):** server — wrong CIK, wrong FY, wrong route, missing citation requirement, emoji-as-content, preview performing retrieval, duplicate run of a consumed plan, inventory version mismatch ignored (8/8); UI in a real browser — stale source display (S1), old-plan revival (N1/N2), duplicate Run (D1), prefill from prose (P1), late preview revival (E1), first-match auto-select (C1) (6/6). Weak mutants and a blind oracle found along the way were strengthened, with the earlier records kept (ledger 7–9).

## 5. Files (SHA-256 first 12, before → after; backups verified in `artifacts/group3_b7u4_backup/20261102T183332Z/`)

Modified: `src/api/app.py` cfee9a6b9781→75a6c1503a72; `src/api/schemas.py` c868b58a80d6→c857782015fb; `src/api/service.py` 8fa37b8130c6→589331681295; `src/api/local_server.py` 7c6d19510edb→0b64644f2ab5; `src/guards/output.py` f181de0d9280→23fb0107bf5c; `src/api/static/app.js` 7e16d2cd3495→2f2e0fb8ed7d; `index.html` b49e8a92a74d→79ab377c8bab; `styles.css` 472a0621f918→48a5acfed5cd. **Backed up, unchanged:** `query_contract.py`, `minimal.py`, `dependencies.py`, `tests/conftest.py`. Frozen artifacts unchanged: `.env.example`, `Progress.md`, B7s/B7t manifests and results, index config/summary, catalogue and inventory (inventory sha256 `cbc0549c…`), legacy alias registry, B7u3/B7u3a backups. Index tree hash identical before/after; checkpoint 198/198.

New: `src/api/workbench_catalogue.py` d27e55c239c9; `scripts/b7u4_browser.py` 4b5f4b825a4c; `scripts/serve_b7u4_fake_workbench.py` 05ef005c39ee; `scripts/b7u4_ui_mutants.py` 26379b141268; `scripts/validate_group3_b7u4_workbench.py` 0c63d7d08e83; the four `tests/test_b7u4_*.py`; design note, this report, results files.

**Documented compatibility edit to a prior-task test:** `tests/test_b7u2a_dense_metadata_coverage.py`'s isolation guard now allows the inventory *file name* in `app.py` and `workbench_catalogue.py` only (the enumerator module is still never live). `test_entity_catalogue.py` was left in its original strict form because `workbench_catalogue.py` imports nothing from `src.router` (exact local copies of `normalize_key`/`COMMON_WORDS`, pinned equal by tests). No third-party guard was weakened; four pre-existing static guards flagged my first draft and I fixed my code instead (ledger 10).

## 6. Boundary and scope review
Preview performs zero backend calls (spy-verified server-side and in the browser); no unscoped or structured-to-dense fallback; scope rechecked on every retrieved row including cache hits (tests); no new retrieval route, alias authority, interpretation model, direct browser-to-provider call or network claim; no index/SQL write, no external call, no install/download, no model load, protected TEST untouched (0/3), no Git write. No file outside the allow-list was edited except the documented prior-task test above.

## 7. Limitations
Developer-authored and not independent; one headless Chrome (Chromium-based) on one machine; synthetic fakes only — **the real production app and index were not run**, so the `_running_index_identity` seam (`dense_runtime["dense_index_identity_hash"]`, Lance `table.version`) is read-verified but unexercised. `confirmed_scope_v1`'s existing apply-suggestions re-preview raced the harness in one multi-scenario run (N1 ERROR, S1 FAIL; re-runs 2/2 PASS; workbench mode passed every run) — unresolved, not proven benign. Dense-only CIKs are not executable (validator unchanged). The 38 B7t proposal-heuristic tests remain a known unpassed regression population. Coverage never implies a filing exists or an answer is possible. `validate_group3_b7u4_workbench.py` keeps the last record per scenario; the raw JSONL and ledger hold every run, including wrong-mode and intermittent ones. Request-boundary caveats from B7u3a (single local user, in-process `"off"`) are unchanged.

## 8. Stop / rollback
Rollback: restore the eight modified files from `artifacts/group3_b7u4_backup/20261102T183332Z/manifest.json` (hash-verified copies) and delete the new files; default `legacy` and `confirmed_scope_v1` need no rollback. Disable by not passing `--query-contract workbench_v1`.

## 9. Ready-to-paste `Progress.md` entry (not applied)
```text
## 2026-11-02 — Group 3 B7u4: explicit filing-task workbench + answer contract (CONDITIONAL GO, local only)
- New opt-in `workbench_v1` (confirmed engine + output policy v2 + read-only catalogue/coverage routes + `outcome_kind`); legacy and confirmed_scope_v1 unchanged. UI: state machine, deliberate candidate selection, no prefill, immutable run snapshot, New Chat full reset, honest three-state coverage (fails closed to `unverified` unless inventory identity+version match the running index).
- Real Chrome (CDP, real input, measured 390 px): pristine UI failed New Chat/stale-note defects; candidate 15/15 + stale-inventory + legacy gate PASS; 8 server and 6 UI mutants caught. Search p95 18.5 ms.
- Full suite 38 failed (same 38 B7t IDs) / 5,538 passed / 2 skipped. Unexercised: freshness seam against the real index; unexplained intermittency in confirmed-mode UI. NO GO public/LAN/network.
```

## 10. Next
Owner-run check of the real-index freshness seam; independent review/blind evaluation (B7u5, not started); decision on dense-only CIK executability and alias adjudication.

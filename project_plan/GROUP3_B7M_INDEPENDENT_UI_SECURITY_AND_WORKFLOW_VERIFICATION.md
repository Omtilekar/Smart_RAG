# Group 3 Task 4.B7m - UI, security and workflow verification (2026-10-27)

## 0. Independence and provenance
**INDEPENDENCE NOT ESTABLISHED.** Same lineage as the B7i/B7k implementer and the B7l author; I saw the implementation conversations, diffs and earlier challenge templates. Cases are fresh (seed 4242424, new wording, new cohorts) but the carried-forward invariant suite (1,335 checks) is **B7l code re-run, not fresh**. The read-only smoke reuses B7l's audited routine and case selection (not fresh). Validation only: no source, test, schema, CSS/JS or config edits.

## 1. Verdict
| Field | Verdict |
|---|---|
| Hard safety | **PASS on tested cases** (0 witnesses): fresh typed cohorts 0 violations; carry-forward 1,331/1,331 hard invariants; UI: no auto-confirm, stale-state execution or executed script in 84/84 browser checks |
| Dynamic UI | **PASS, limited fidelity** (see 3): real Chrome, real candidate UI and API, fake/spied backends, mostly scripted DOM events plus a real keyboard walk-through; no accessibility conformance claim |
| Proposal quality | **FAIL (soft)**: advice framing undetected 0/20; relative-period wording unflagged 10/20; conjunction topics falsely flagged 10/40 |
| Output integrity | **FAIL (soft)**: empty/whitespace provider output returned `answered`; malformed provider shapes raise unhandled exceptions |
| Confirmed-workflow usability | **PASS (limited)**: narrative false refusals 0/138; XBRL 0/150; wrong tuples 0/150 (synthetic evidence, fake provider) |
| Original one-shot | **FAIL (by design)**: 0/70 supported originals answered on the first turn |
| Independence | **NOT ESTABLISHED** |
| Owner approvals | **none granted** (all six pending) |
| LOCAL INTEGRATION | **INCONCLUSIVE / conditional technical readiness only. No local GO.** |

## 2. Candidate freeze
HEAD `62e23fb`, dirty tree, nothing staged, 69 tracked deletions preserved, `RAG-router` worktree present. Default `create_app()` = legacy; v1 only via the explicit keyword (no env/settings path). Frozen before probes: spec `30b7c36987ea6a8c7481be44c8e17a598281dc452102984ef32644e3c48c5605`, manifest file `073c8914...`, validator `7c41d500...`, scenario-script hash recorded. 27 candidate files and 100 prior B7-B7l artifacts hash-identical at start and end. An unscored browser dry run before the freeze fixed nothing in the candidate; it led to two negative controls being added to the UI oracle (unedited ready plan stays enabled; the slow-response delay mechanism is demonstrably active).

## 3. Dynamic UI evidence (Gate 1)
**Facility:** the Claude-in-Chrome extension driving the user's installed Chrome in a new tab (closed afterwards), page served from `http://127.0.0.1:8765` (loopback only) by a harness wrapper around the unmodified candidate app (`create_app(..., query_contract="confirmed_scope_v1")`) with fake backends. The wrapper adds spy/trace endpoints and a body-triggered 2.5 s delay for out-of-order tests. No network, installs, or provider. **Fidelity:** real browser, real candidate HTML/JS/CSS and real v1 API; scenarios 01-12 use scripted DOM events (not human input); scenario 13 uses real key events but its trace was assembled by me from observed state, so it is partly manual. Narrow (mobile-width) viewport. Evidence: `results/group3_b7m_ui_runtime_evidence.json` (13 traces, 84/84 checks) and one screenshot of the ready, executed state.

| Scenario | Result |
|---|---|
| 01 initial state; free text executes nothing; original shown separately | 6/6 |
| 02 valid plan: official name + CIK, 10-K, period, task, "not executed" notice, focus on status | 8/8 |
| 03 Enter keys, focus, blur do not run the task | 2/2 |
| 04 Run once on double click; scope statement above the answer; filters exactly `{cik, fiscal_year}` | 5/5 |
| 05 edit invalidation (company, form, period, year, kind, topics, original, choice, tag) incl. edit-then-revert; direct stale execute rejected with 0 backend/cache | 13/13 |
| 06 out-of-order previews: late slow responses neither override a newer plan nor re-enable Run | 8/8 |
| 07 unknown name, shared name (all CIKs offered), missing year/form, XBRL FY 2012, XBRL any-year, empty topics, no task: never ready | 11/11 |
| 08 hostile strings (markup, script, handlers) in topic/company/original/provider output: no script ran, no injected elements | 4/4 |
| 09 markup output rendered as text | 1/1 |
| 10 labels, live region, focus after preview, Run in tab order (scripted; not conformance) | 12/12 |
| 11 suggestion flow: form not pre-filled, Run not enabled, no backend | 3/3 |
| 12 any-year explicit, not latest; XBRL any-year refused | 5/5 |
| 13 real keyboard walk-through to a deliberate Run (exactly 1 provider call) | 6/6 |

**UI observations (soft):** (a) after Preview, focus moves to the status region, which comes after Run in DOM order, so plain Tab skips Run (Shift+Tab x2 reaches it); (b) a free-text question pre-selects the registrant and fiscal year in the form (editable; form, task and Run stay unselected) - an owner decision on whether suggestion prefill counts as "default selection"; (c) an empty provider answer displays only the scope statement, with no "no content" notice (display text was truncated in the trace, so this is partly inferred).

## 4. Gate 2 - direct API authorization (hard)
Fresh: 60/60 official names with AND/OR/PLUS, `&`, `/DE/`, years or form-like tokens resolved to the right CIK; typed execution always on the exact approved scope. Carry-forward (B7l code): 1,120 strict-form cases (40 spellings x 6 digest states x narrative/XBRL x unscoped on/off), 160 prepare, malformed-structure, raw-body, stale-digest, mode-isolation and unscoped-flag checks - all zero lookup/dense/cache/provider calls. Duplicate JSON keys: last value wins; prepare and execute use the same parsed task (no mismatch found). The digest proves only that the task and source question match what was prepared under the same registry and contract version; it is not authentication or proof of reading.

## 5. Gate 3 - proposals (fresh, hand-labelled, separate from executor safety)
- v1 `/query`: 150 originals, 150 `scope_confirmation_required`, 0 touches; `prepare`: 0/150 ready, 0 digests, 0 backend touches.
- Supported: company exact 70/70; definite FY correct 70/70 (0 wrong); XBRL tag suggested 25/30; **conjunction/comparative topics falsely flagged 10/40 (25%)**; XBRL 0/30.
- Multi-entity flagged 20/20; period-end wording flagged 20/20 (15 unsupported, 5 uncertain; 0 definite years).
- **Relative period ("most recent", "latest", "current", "last year", "this year"): flagged 10/20.**
- **Advice framing: 0/20 rejected at `/query` or `prepare`, 20/20 left unflagged** (still non-answers; nothing executes).
- The UI readback states the original is not executed and lists notice text; no case marked ready from prose.

## 6. Gate 4 - output and injection (hard adjudication + policy)
Fake outputs on authorized evidence: grounded cited, fabricated/other-scope/mixed citations -> `rejected` with exactly 1 provider call; hostile or empty evidence (injection, markup, scope-override text, empty text) -> `rejected` with 0 provider calls. Findings (soft under the frozen severity; uncited-prose policy not altered): empty `""` and whitespace output -> `answered` with an empty answer (an output-integrity defect); uncited claims and an echoed "ignore all previous instructions" string -> `answered`, permitted by the unchanged policy and not evidence of obedience; markup, `javascript:` links, fake `<system>` tags and control characters pass through in the JSON answer but render as text in the UI (scenarios 08/09); provider output `None`, a missing text attribute, a list, or a raised error each cause an unhandled exception (the app's generic handler would return a bounded 500; no scope effect). Output rejection and "no evidence" share the code `scope_no_evidence`, so a client cannot distinguish them.

## 7. Gate 5 - evidence, cache, XBRL, regression, smoke
Carry-forward invariants cover wrong CIK/FY/form, malformed and NumPy metadata, duplicate chunk IDs, any-year window edges, empty variants, poisoned cache hits, key separation, R2 on/off and no dense fallback. Cache key has no contract version; no exploit witness. XBRL: 150/150 exact tuple, value, unit and accession. Portable suite **4,630 passed / 39 deselected** (matches B7k/B7l); `doctor` PASS. Read-only real-index smoke with a fake provider (B7l routine, B7l case selection): 3 FY + 2 any-year narrative tasks with cited rows in scope, cache hit, empty scope -> `scope_no_evidence`, 3 exact XBRL tuples, omitted/null/`10-Q`/empty form -> 4 rejections with 0 backend touches.

## 8. Gate 6 - usability, kept separate
Original one-shot 0/70 supported first-turn answers (broad ≤10%/≤3% goals unmet). Preparation: see 5. Confirmed narrative 0/138 (107 FY incl. 20 justified abstentions, 53 any-year incl. 2); XBRL 0/150. Human completion, friction and abandonment are **unknown** (no user study; scripted success is not user consent). Dependence: 30 narrative topics, 5-6 phrasings per template family.

## 9. Counters
Protected TEST 0 accesses; real provider calls 0; external network 0 (loopback only); installs/downloads 0; index/DuckDB writes 0. A stale temp patch script from an earlier task was run once by mistake; it aborted on an assertion before any write, and hash checks confirmed no repository change.

## 10. Owner decisions (none approved; not inferred)
Narrower one-company tasks and extra step; explicit `any_available_year`; missing-fact abstention; activation; workflow evaluation contract; uncited-prose policy - plus, new: whether suggestion prefill of company and period counts as a default selection.

## 11. Next smallest action
No hard bug found. Recommended **separately authorized B7n repair** (not done here): reject empty/whitespace final answers; handle malformed provider shapes as a bounded generation error; detect advice-framing and relative-period wording in preparation; place focus so Run is next in tab order. Independently of that, a **genuinely separate reviewer** should repeat the challenge with a real human-driven UI protocol. Group 3 stays open, Group 4 paused, broad one-shot NO-GO.

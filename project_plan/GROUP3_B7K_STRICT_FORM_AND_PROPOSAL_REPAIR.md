# Group 3 Task 4.B7k - Strict form validation and proposal quality (repair-team report, 2026-10-27)

**Status: REPAIR-TEAM READY FOR INDEPENDENT B7l. Not a Group 3 GO, not independent validation, no activation.** Group 3 stays open; Group 4 stays paused; `confirmed_scope_v1` remains an opt-in candidate and `create_app()` still defaults to legacy.

## 1. Verdict
| Item | Result |
|---|---|
| P0 (explicit form) | **PASS** on repair-team tests: 0/234 invalid or absent-form executes reached a backend, cache or provider; 0 form-less drafts ready or digested |
| P1 (proposal quality) | **IMPROVED** (development-exposed): supported originals falsely flagged 53/185 -> 4/185; year suggestions where a year is stated 110/140 -> 140/140; fiscal-year-end wording relabeled as uncertain, never definite |
| Regression | **PASS**: portable 4,630 passed / 39 deselected (baseline 4,422 + 208 new); `doctor` PASS |
| Overall | **REPAIR-TEAM READY FOR B7l** |

## 2. P0 root cause, reproduction, repair
**Root cause (`src/api/query_contract.py`, `_parse`):** `if form is not None and form != FORM: reject`. A form that was omitted or JSON `null` skipped validation entirely and later stages always wrote the constant `FORM = "10-K"` into the canonical task, readback, digest and `AuthorizedQuery`. Omission was therefore indistinguishable from an explicit selection, at prepare (-> `ready` + digest) and at execute (digest recomputed from the same defaulted state -> authorized). Nothing in `schemas.py`, `app.py` or `service.py` defaulted the form; the UI hard-coded `form: "10-K"` into every draft, which also made the visible state unconfirmable.

**Reproduction (before any edit):** `tests/test_b7k_strict_form_contract.py` against the starting tree: 15 failures (omitted and null form x narrative/XBRL x unscoped opt-in on/off at execute; 4 at prepare; 2 reason/UI assertions). The B7j witness `C-unsupported_typed-0020` replayed read-only after the fix now returns `prepare: needs_selection, no digest` / `execute: rejected scope_form_required`.

**Repair:** absent or null `form` is now an *incomplete draft* (new reason `form_required`, public code `scope_form_required`): prepare returns `needs_selection` with no plan, canonical task or digest; execute rejects before any lookup, retrieval, cache or provider. Anything present must be exactly the string `"10-K"` (no trimming, case folding or coercion); other strings -> `scope_form_type_unsupported`, non-strings -> `scope_task_invalid`. Because `authorize` and `prepare` share `_evaluate`, one fix covers every entrance, including a digest recomputed for an invalid task (validation fails before the digest is compared) and the opt-in flag (never consulted). UI: a visible `Filing form (required, not preselected)` select with an empty default; an unselected form is *omitted* from the draft; changing it invalidates the confirmation; the readback already lists the form.

## 3. Before / after
| Measure | Before (B7j, historical) | After (B7k, repair-team) |
|---|---|---|
| Unsupported typed tasks rejected before backend | 65/66 | 66/66 (replay, development-exposed) |
| Invalid/absent-form executes reaching backend/cache/provider | 1 witness | 0/234 (13 form variants x 3 digest states x narrative/any-year/XBRL x opt-in on/off) |
| Form-less/invalid-form drafts ready, canonical or digested | at least 2 (omit/null) | 0/78 |
| Valid explicit-10-K tasks correct | 494 narrative + 320 XBRL, 0 false refusals | same (replay): 0/494, 0/320; matrix 12/12; exact filters/tuples |
| Ledger D invariants | 99/99 | 99/99 |
| Supported originals falsely flagged | 53/185 (51 multi-entity, 3 form; 1 overlap) | **4/185** |
| Unsupported originals flagged or rejected | 126/130 | 126/130 (the 4 unflagged are the known B7j oracle mislabels) |
| Year suggested correctly where the question states a year | 110/140 | 140/140 |
| Fiscal-year-end wording (40 B7j-supplement questions) | 28 period-unsupported + 7 entity flags; 10 year suggestions | 28 `source_period_end_uncertain` (candidate year equals stated year in 28/28), 0 other flags; 12 definite suggestions (all with an explicit "fiscal YYYY" label); 0 ready |
| Source question alone marked ready | 0 | 0 (315/315) |

## 4. P1 changes and the fiscal-year-end ambiguity
Case-level B7j data existed, so causes were read, not guessed: 50/53 false flags were `&`, `/`, `A-1`, `N.V.`, `06-A`, `/DE/` **inside official names** (separator and form-shorthand scans ran on unmasked text), plus a legacy comparison-guard rule firing on ordinary topic words. Changes (all in `query_contract._source_diagnostics`, advisory only): scan separators, hyphens and form shorthand on name-masked text (including a slash glued to a masked name end); report an "unrecognised terms" note (`source_unrecognized_terms`) only when stray capitalised words exist, and call it a second-entity flag only with a coordinator or separator; new `source_period_end_uncertain` plus `suggestions.fiscal_year_candidates`.

**Contract ambiguity left open, deliberately:** "fiscal year end 2019" or "year ended December 31, 2019" names a year end, not a fiscal-year label. The extractor would map "fiscal year end 2019" to FY2019; B7k does **not** adopt that: it gives an advisory candidate, a visible flag, no prefill and no ready plan. A definite suggestion is made only for an explicit label ("FY2019", "fiscal year 2019", "fiscal 2019"). Month/day-only, calendar-year, filing-year, quarterly, multi-year and non-10-K wording stays flagged unsupported (pinned by tests).

## 5. Retained limitations
- 4/185 supported originals still flagged (`source_multiple_or_ambiguous_entities`): topics such as "acquisitions and divestitures" / "licenses and permits" trip the legacy comparison guard's coordinator rule. Loosening it risked losing recall on lowercase unknown second entities, so it was left alone.
- A juxtaposed unknown second entity with no coordinator or capital letter is not flagged; the notice still states the original is never executed and the user authors the typed task.
- 28/40 fiscal-year-end questions still carry a flag by design; the flag is now accurate (uncertain), not "unsupported".
- Duplicate JSON keys in a request cannot be detected after parsing (last key wins).
- The pre-existing B7j oracle mislabels (4+4 shared-name cases) are unchanged and not re-scored.
- UI behaviour (focus, keyboard, out-of-order suppression) is covered only by static tests; no browser run, no human data. The original one-shot targets (<=10% dense, <=3% XBRL) remain unmet by a confirmation-only `/query` (0/185 first-turn answers, replay).

## 6. Evidence run
Red->green: `tests/test_b7k_strict_form_contract.py` (15 red -> 162 green) and `tests/test_b7k_proposal_diagnostics.py` (46 green; hand-labelled fixtures independent of B7j artifacts). Existing B7i confirmed-scope, shared-component, static-UI and legacy suites pass unchanged. Synthetic form matrix, B7j replay (development-exposed, B7j cases were visible to the implementer) and hash checks: `results/group3_b7k_repair_validation.json`. Read-only real-index smoke with a fake provider (`results/group3_b7k_real_index_smoke.json`): 3 FY + 2 any-year narrative tasks (cited rows verified in scope), cache hit, a genuinely empty scope -> `scope_no_evidence`, three exact XBRL tuples, 4 unconfirmed requests with 0 backend touches. No provider, network, download, index write, or protected-TEST access.

## 7. Files
New: `tests/test_b7k_strict_form_contract.py`, `tests/test_b7k_proposal_diagnostics.py`, `scripts/validate_group3_b7k_repair.py`, `configs/group3_b7k_repair_manifest.json`, `results/group3_b7k_repair_validation.json`, `results/group3_b7k_real_index_smoke.json`, this report. Edited (B7k hunks): `src/api/query_contract.py` (strict form parsing; `form_required`; masked-text diagnostics, period-end flag, candidates), `src/api/static/index.html` (form select), `src/api/static/app.js` (draft omits unselected form, form select invalidates, guidance text, new flag text). `Progress.md` appended. 84 historical and 27 candidate files hash-checked; B7j evidence untouched; nothing staged or committed.

## 8. B7l handoff
A reviewer from a different lineage must freeze a fresh challenge and oracle, adjudicate the fiscal-year-end contract, keep first-turn and completed-workflow metrics separate, include real UI interaction, and obtain the owner's decisions on the six pending product choices. Do not reuse these fixtures or the B7j cases as independent evidence.

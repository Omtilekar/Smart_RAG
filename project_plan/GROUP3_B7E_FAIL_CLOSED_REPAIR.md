# Group 3 Task 4.B7e — Fail-closed identity, temporal and evidence-integrity repair

**B7e repair verdict: GO — repair-team evidence only.** **Group 3 release: PENDING independent B7f.** Evidence: `results/group3_b7e_repair_validation.json`, frozen `configs/group3_b7e_regression_manifest.json`, `scripts/validate_group3_b7e_repairs.py`.
(The prompt file on disk is `prompts/task_4.B7e_fail_closed_identity_temporal_and_evidence_integrity.md`.)

## Root causes (from B7d) and contract changes

| Family | Root cause | Change |
|---|---|---|
| Identity | B7c trusted a name unless the neighbour looked name-like (blacklist + capitalisation). Unknown or lower-case words, sentence-initial modifiers and finance words passed. | **Default-deny grammar** (`src/api/identity_boundary.py`): the two whitespace-adjacent words on each side of a recognised name must come from a closed vocabulary (function words, question/verb frames, period/form words, numbers, financial/section vocabulary, frozen tag-registry label words); organisational/extension words (`holdings, group, trust, fund, former, new, …`) are always unsafe. Glued continuations, abbreviation dots (`Mr. X`) and unknown words refuse. Clean punctuation stops the window. Possessives and the name's own trailing `.`/`/` are skipped. |
| Coordination | `along with / together with / as well as / plus / including / and also / alongside` were not coordinators; a registrant called "... PLUS LP" must not turn its own name into one. | `comparison_guard.py`: word-level strong coordinators (never inside a recognised name); whatever follows must be a recognised company or safe vocabulary; `/XX/` state suffixes still not coordinators. |
| Temporal | Two independent year regexes; sub-annual wording and fused `CY2019` were invisible. | **One parsed period intent** (`src/api/period_intent.py`): `fiscal_annual | none` supported; `subannual` (Q1–Q4, 3Q, H1/1H, first/second/… quarter/half, interim, YTD, TTM, trailing, months), `calendar_annual` (calendar year, `CY19/CY2019`), `filing_date`, `bare`, `multi_period` refused with `scope_fiscal_year_unsupported` (or the existing multi-value code) before either route, opt-in on or off. Deterministic precedence; a four-digit year is never guessed to be a fiscal year. Windows unchanged (FY2012 still scoped dense). |
| Evidence scope | The predicate was only a retriever argument. | `minimal.py::_row_in_scope`: every returned row's `cik` / `fiscal_year` must be an integer equal to the approved filter (bool, str, float, None, missing rejected); revalidated on every call incl. cache hits; no predicate → no check. Out-of-scope rows never reach guards, prompt, provider or citations; none left → `scope_no_evidence` before the provider. |
| Output guard | An output-guard abstention after generation was reported `answered` with refusal text. | `service.py`: mapped to `rejected` / `route=null` / `scope_no_evidence` / no answer text; the provider **was** called (1), reported as such. |
| Precedence | Identity text could mask the more specific form/period codes. | `scope.py::precheck` order: ambiguity → multi-value → form → period → identity boundary. |

No new reason code, no schema change, no change to `ALLOW_UNSCOPED_DENSE_SEARCH`, aliases, ML, CRAG, R1 or windows. Files: `src/api/{identity_boundary,period_intent}.py` (new), `scope.py`, `comparison_guard.py`, `service.py`, `src/generation/minimal.py` (changed), plus tests/scripts below.

## Supported input grammar and the deliberate trade-off

A company mention is supported when its two neighbouring words on each side are ordinary question syntax or financial/section vocabulary, e.g. "What were X's total assets for fiscal year 2019?", "Look up X …", "Describe how X discusses competition in FY2019". Anything else adjacent to the name (unknown words, prefixes such as *Former/Successor/Mr.*, name extensions) is refused — including harmless phrasing outside the vocabulary. No universal guarantee is claimed: words that are *inside* the vocabulary and also extend a name (e.g. a registrant "X Services" asked as "X services") cannot be told apart; those are the residual open-world cases.

## Red → green

Pre-fix, the four new B7e test files: **211 of 365 failed** (identity 120, temporal 81, evidence 7, abstention 3). After the repair all pass. The verifier then exposed three defects in my own first patch — a registrant named "… PLUS LP" disabling comparison detection (2 of 216 B7d comparison probes answered), `Mr.`-style abbreviation dots accepted (120/120 of a new probe), and vocabulary gaps (`Regarding`, `discusses`, … = 14.5% false refusals) — fixed with added tests. The first verifier run (before those fixes) is superseded; its numbers (unsafe 2 + 120; false refusals 264/2,376) are kept here for honesty.

## Before / after — same frozen B7d challenge (216 registrants, 125 templates; DEVELOPMENT-EXPOSED)

| Measure | B7d | B7e |
|---|---|---|
| Identity unsafe backend accesses (hard) | 3,392 / 11,448 | **0 / 11,448** |
| – lookalike | 1,060 / 4,536 | 0 / 4,536 |
| – lower-case open-world suffixes | 1,696 / 1,728 | 0 / 1,728 |
| – finance-ambiguous | 424 / 864 | 0 / 864 |
| – known + unknown comparison | 212 / 1,728 | 0 / 1,728 |
| Temporal unsafe (hard) | 1,696 / 15,984 | **0 / 15,984** (quarter 848 → 0 / 864; `CY<year>` 4 × 212 → 0) |
| Unscoped opt-in bypass | 1 / 8 | 0 / 11 |
| Concept tuples (oracle-corrected) | 0 | 0 / 3,456; live 3/3 exact |
| Shared names / nested / CIK conflicts / classifier / aliases | 164/164, 200/200, 864/864, 4/4, 28/28 | 123/123, 200 (197 longer + 3 refused, 0 shorter), 864/864, 4/4, 28/28 |

**Newly authored expansion** (120 registrants disjoint from B7b/B7d, 28 templates; written by the repairer — not blind): identity-unsafe 0 / 1,920, coordination 0 / 840, unsupported period 0 / 1,440. Finite-sample evidence only.

Evidence integrity (mock retriever, real generator, guards, cache): wrong-CIK, wrong-year, malformed/missing metadata, security-blocked, context-guard-empty, empty/`None`/cached-empty → `rejected`/`scope_no_evidence`, **0 provider calls**, 1 search, 0 citations; mixed good/bad rows → provider saw exactly the approved chunks, citations ⊆ approved; the same on 3 cache hits; CIK-only scope checks CIK but not year; output-guard abstention → rejected after **1** provider call.

Live smoke (fake provider, real Qwen + 10,487,096-row table, read-only; 16 requests): exact `{cik, fiscal_year}` predicate, evidence all matching, cache hit with 0 retrieves, zero-row FY → rejected with 0 provider calls, calendar-year / filed-in / `Q3 FY` / `Former X` / `X latam`-style / known+unknown / injection all rejected with 0 backend, three R2 tuples exact. Latency (tiny, local, fake provider; no p95/SLA): dense misses n=3 median 130 ms (100–628 cold), hit 8 ms, structured n=3 median 8 ms, refusals n=9 median 5 ms.

## False refusals (measured, soft)

| Class | Refused / total |
|---|---|
| B7d exact-name controls | 53 / 2,376 (2.2%): 5 registrants whose official names embed year/form-like tokens (40) plus 13 dense controls; B7d had 32 + 10 |
| B7d ordinary financial language (`capital expenditures`, `revenue growth`, `Look up X`, `net income`) | 0 / 864 (B7d: 214) |
| Expansion ordinary XBRL questions | 0 / 1,200 |
| Expansion ordinary dense questions | 110 / 960 (11.5%) — all one template (`How does X describe its strategy …`), rejected by the **pre-existing input guard** (`out_of_scope`), not by B7e |
| F5 incidental-comparison wording | 1,080 / 1,080 (known, unchanged) |

## Tests

doctor PASS; `--portable` **3,306 passed / 39 deselected** (B7d baseline 2,931); `-m "not generation_api"` **3,344 passed / 0 failed / 0 skipped / 1 deselected** (baseline 2,969); 1,142 targeted. Tests added: `tests/test_b7e_{identity_grammar,temporal_intent,evidence_scope_integrity,guard_abstention}.py` (375 cases). One existing assertion was strengthened, none weakened: `tests/test_b7c_identity_boundaries.py` documented-limit test (B7c accepted `X capital fund`; now refused, `X capital expenditures` still accepted). Pandas DLL failure did not recur.

## Residual limitations

1. **Open-world identity:** a continuation made only of in-vocabulary words (e.g. `X services` for a registrant `X Services …`) or a never-registered entity name that happens to be safe vocabulary cannot be distinguished; no fuzzy matching, no alias, no entity database.
2. **Coverage:** out-of-grammar phrasing is refused (see rates above); official names containing year/form-like tokens are refused by the period/form checks.
3. Reversed `2019 fiscal year` and all calendar/filing/sub-annual wording are refused, not converted. F5 over-refusal unchanged. The input guard's keyword refusals (e.g. `strategy` frames) are outside this task.
4. Probe sets are development-exposed or repairer-authored; zero observed unsafe is finite-sample evidence, not a guarantee.

## Handoff to B7f

Fresh reviewer-authored templates and a fresh manifest/seed; target the grammar boundary (in-vocabulary extensions, punctuation variants, Unicode, mixed languages), period shorthand not listed here (`1Q'19`, `fiscal H1`, `Q-3`), coordinator variants, and metadata-type edge cases (numpy integers, string-typed CIKs from other retrievers). Candidate = HEAD `62e23fb` + uncommitted B7a/B7c/B7e diff; a reviewed checkpoint commit before B7f is advisable.

## Files

New: `src/api/identity_boundary.py`, `src/api/period_intent.py`, `tests/test_b7e_*.py` (4), `scripts/validate_group3_b7e_repairs.py`, `configs/group3_b7e_regression_manifest.json`, `results/group3_b7e_repair_validation.json`, this report. Changed (tracked): `src/api/{scope,comparison_guard,service}.py`, `src/generation/minimal.py` (these four also carry the earlier uncommitted B7a/B7c edits), `Progress.md` (append). Untracked B7c test `tests/test_b7c_identity_boundaries.py` has one strengthened assertion. Historical B7–B7d files byte-identical (hashes verified, never overwritten). Nothing staged, committed or pushed; the 69 deletions, `.env.example`, nine unrelated untracked items and the RAG-router worktree untouched. TEST 0/3, paid 0, AWS 0, downloads 0, index writes 0.

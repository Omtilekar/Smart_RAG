# Group 3 Task 4.B7c — Identity boundaries, non-fiscal-year safety, post-guard abstention

Status: **B7c repair verdict: GO (repair-team evidence).** Group 3 release status: **PENDING — fresh independent B7d required.** Nothing here is a release sign-off.
Evidence: `results/group3_b7c_repair_validation.json` (aggregate-only), `configs/group3_b7c_regression_manifest.json`, `scripts/validate_group3_b7c_repairs.py`.

## Root causes (from B7b)

1. **P0 identity:** B7a refused only a short list of organisational continuations. `New X`, `The Global X`, `X Brazil/Europe/Trust` were accepted, and the comparison guard treated the `/` in EDGAR names such as `CORP /DE/` as a coordinator, so `<name> and <unknown>` was answered for the known side.
2. **P0 year semantics:** explicit calendar / filing / bare years bypassed the structured route but were served by a CIK-only dense search whose evidence spans other fiscal years.
3. **P1 post-guard:** when the retrieval-security or context guard removed every candidate, the generator returned its fixed abstention text, which the service reported as `answered`.

## Safety contract (derived from the task and written before coding)

A backend call may happen only after a validated, unambiguous identity **and** supported period semantics. Extraction is authoritative; no classifier substring, no first match, no fuzzy matching, no alias.

| Shape | Behaviour |
|---|---|
| exact registered name with ordinary syntax (possessive, preposition, verb, punctuation, title/UPPER case) | keep the CIK |
| registered longer name containing a shorter one | the longer entity (longest match), judged on its own neighbours |
| shared exact / normalised name | `scope_company_ambiguous`, zero backend |
| unregistered prefix / continuation of a registered name | `scope_company_ambiguous`, zero backend |
| known + unknown company, incl. `/DE/`-style names | `scope_multi_value_unsupported`, zero backend |
| conflicting / unknown CIK | existing `scope_*` refusal |
| `FY2019`, `fiscal year 2019` | unchanged scoped behaviour |
| calendar / filing / bare / period-end-date year, `2019 fiscal year` | **new:** `scope_fiscal_year_unsupported` before either route, also with `ALLOW_UNSCOPED_DENSE_SEARCH=true` |
| 2+ years, form ≠ 10-K, FY outside 1993–2020 | existing codes preserved |
| no year, known company | existing CIK-only "year unspecified" policy preserved |
| every candidate removed by the security / context guard | **new:** `status="rejected"`, `reason_code="scope_no_evidence"`, 0 provider calls |

## Changes

| File | Change |
|---|---|
| `src/api/scope.py` | replaced the B7a organisational-word list with a boundary policy (`ScopePolicy._identity_boundary_violation`, `_neighbour_unsafe`): a recognised company name is trusted only when each whitespace-adjacent neighbour is **safe** (function / query words, period and form words, numbers, `FY…`, and financial / section vocabulary incl. the tag-registry label words). Any other neighbour that is name-like — a token occurring in some registrant name, an organisational word, or a capitalised word in mixed-case text (not sentence-initial) — refuses. Punctuation- or comma-separated boundaries are clean; glued continuations (`X.Holdings`, `X-owned`) refuse; possessives pass; a trailing `.` or `/` belongs to the registrant name. New `_non_fiscal_year_reference` refuses explicit non-fiscal years outside company-name tokens. Reason codes unchanged (no new code). |
| `src/api/comparison_guard.py` | `/XX/` state-of-incorporation suffixes are no longer read as coordinators |
| `src/api/service.py` | scoped dense route maps the generator's no-evidence **and** context-guard abstention to `rejected` / `scope_no_evidence` (only in the policy path; the generator's public contract is unchanged) |

Not touched: `src/generation/minimal.py` (B7a change only), `rules.py`, `understanding.py`, `concepts.py`, aliases / classifier / cascade, configs of earlier tasks, storage, frozen data.

## Before / after (B7b frozen manifest, 150 registrants, unchanged B7b script)

| B7b measure | B7b | B7c |
|---|---|---|
| lookalike probes that reached a backend | **735 / 1,500** | **0 / 1,500** (all 10 templates 150/150 refused) |
| known + unknown comparison answered | 5 / 150 | **0 / 150** |
| non-fiscal-year probes that did CIK-only dense | **900 / 900** | **0 / 900**; structured 0 |
| calendar / filed-in real-index requests | answered, other years in evidence | rejected, 0 provider calls, ~6 ms |
| guard-emptied evidence | `answered`, abstention text | `rejected` / `scope_no_evidence`, 0 provider calls (fresh and cached) |
| exact-name controls | 750 / 750 | 750 / 750 |
| shared-name requests | 164 / 164 refused | 164 / 164 |
| registered nested names | 150 / 150 | 150 / 150 |
| wrong-FY, wrong-tag, structured coverage of FY forms | 0, 0, 150/150 | 0, 0, 150/150 (`2019 fiscal year` now refused rather than ignored) |

## Red → green

Red on the unrepaired code: 80 of 134 new B7c tests failed (44 lookalike, 22 non-fiscal-year, 9 comparison, 3 post-guard, 1 opt-in, 1 seeded). After the repair all pass; three more fixture/policy iterations are recorded in the report below. Final: `tests/test_b7c_identity_boundaries.py`, `tests/test_b7c_year_semantics.py`, `tests/test_b7c_post_guard_abstention.py` (+ the B7a files, unchanged).

Defects found in my own first patch and fixed: names ending `.` or `/` (`QUUX CO.`, `CORP /DE/`) were treated as clean boundaries before a continuation; `Look up X` was refused because `up` is a registrant-name token; both now have tests.

Intentional test changes: `tests/test_api_metadata_routing.py` — three `test_scope_policy_table` rows (bare year, `10-K filed in 2020`, `fiscal year ended September 26, 2020`) previously asserted a CIK-only filter and now assert `scope_fiscal_year_unsupported` (policy reversal, with comment). The B7a edit to the two empty-evidence assertions is unchanged. No assertion was weakened.

## Independent-style verifier (repair-team, development-exposed)

- Unchanged `validate_group3_b7b_independent.py` (frozen manifest sha recorded): failures all 0; live smoke on the real Qwen / 10,487,096-row table (fake provider): FY control answered with the exact `{cik, fiscal_year}` predicate and matching evidence; calendar-year and filed-in requests rejected with 0 provider calls.
- Unchanged B7 validator: 28 live requests, 0 failures; the only offline differences are probes `d02` / `d03` (bare / filing-year CIK-only dense) — they encode the old contract and now correctly refuse; all other gates PASS; zero-row → `scope_no_evidence`.
- Unchanged B7a verifier: all gates PASS.
- New developer-authored natural-syntax collateral probes (150 registrants × 12 structured templates + 2 dense): **1,800 / 1,800** structured answers with the correct CIK and FY, **300 / 300** dense with the exact `{cik, fiscal_year}` filter, 0 refusals, 0 wrong lookups.
- Historical results (B7, B7a, B7b) were temporarily overwritten by their own scripts and restored byte-identical (hashes verified).

Tests: doctor PASS; `--portable` **2,931 passed / 39 deselected**; `-m "not generation_api"` **2,969 passed / 0 failed / 1 deselected** (Ollama test passed in these runs); 592 targeted. Pandas DLL failure did not recur.

## Remaining limitations (not claimed fixed)

1. **Open-world names:** a never-registered, lower-case continuation that is neither a registrant-name token nor safe vocabulary (`x zorblax`) is not detectable; a continuation that begins with financial vocabulary (`X capital fund`) is indistinguishable from `X capital expenditures` (explicit test records this).
2. **Collateral refusals:** a neighbour that is a registrant-name token (e.g. a verb or noun that also occurs in some company name) refuses, as does a capitalised unfamiliar word in mixed-case text; measured collateral on 14 natural templates is 0/2,100, but wider phrasing will produce some refusals by design.
3. F5 (comparison-cue over-refusal) is unchanged. Calendar / filing / period-end questions are refused rather than answered; no period conversion exists.
4. Probes are developer-authored; passing them is not independent evidence. Answer quality is model-dependent and not tested. Aliases, classifier, CRAG remain off; unscoped dense search off by default.

## Components

| Component | Decision |
|---|---|
| Identity boundary policy | GO (repair-team) |
| Known+unknown comparison with state-suffix names | GO |
| Non-fiscal-year fail-closed policy | GO |
| Post-guard `scope_no_evidence` | GO |
| Group 3 release | **PENDING B7d** |

## Files

Modified (tracked): `src/api/scope.py`, `src/api/comparison_guard.py`, `src/api/service.py`, `tests/test_api_metadata_routing.py`, `Progress.md` (append). Pre-existing uncommitted B7a changes remain: `src/generation/minimal.py`, `tests/test_api_metadata_routing.py` (2 assertions), `src/api/scope.py` / `service.py` (B7a parts).
New (untracked): `tests/test_b7c_identity_boundaries.py`, `tests/test_b7c_year_semantics.py`, `tests/test_b7c_post_guard_abstention.py`, `scripts/validate_group3_b7c_repairs.py`, `configs/group3_b7c_regression_manifest.json`, `results/group3_b7c_repair_validation.json`, this report, the B7c prompt. Nothing staged, committed or pushed.

# Group 3 Task 4.B7a — Identity integrity and abstention repairs

Status: **B7a REPAIR COMPLETE — INDEPENDENT GROUP 3 RELEASE REVIEW PENDING.** This is not a Group 3 GO.
Evidence: `results/group3_b7a_repair_validation.json` (aggregate-only). Historical B7 report/results are untouched (results hash `42003ec5…` unchanged after the unchanged-validator rerun).

## Root cause and the before/after call graph

Before: `POST /query` → input guard → `ScopePolicy.precheck` (word-bounded extractor; refuses ambiguity / comparison / form) → **structured-XBRL route** (`classify_intent`: substring gazetteer, any 19xx/20xx token as the fiscal year) → `XbrlFactIndex.lookup` → else `ScopePolicy.decide` → dense.
The precheck never required the classifier and the extractor to agree, and the XBRL route ran before `decide()` (the only place a missing company is refused), so lookalike text reached the index. Dense empty results reached the provider because the context and output guards both allow an empty context.

After (same order, one identity authority):
`input guard → precheck (+ registered-name-extension refusal) → [identity cross-check] → structured route (company AND fiscal year from the extractor) → decide → dense → [no-evidence abstention]`.

## Changes (3 source files)

| File | Change |
|---|---|
| `src/api/scope.py` | `ScopePolicy.understanding()` exposes the one cached extraction; `precheck` refuses `scope_company_ambiguous` when a recognised name is continued by organisational wording (`holdings, group, ltd, inc, corp, international, subsidiary …`, narrow legal-form list) or glued to following letters across punctuation only (`INC.Holdings`, `CORP-owned`); possessive and whitespace-separated syntax are untouched; a *registered* longer name still wins (longest match) |
| `src/api/service.py` | structured route takes CIK and FY **only** from the extractor; classifier/extractor company disagreement fails closed (`scope_company_required` / `scope_company_ambiguous`) **before** any lookup; XBRL FY must be one explicit fiscal year inside 2016–2020 with no filing/bare year present; empty-evidence outcome becomes `status="rejected"`, `reason_code="scope_no_evidence"` |
| `src/generation/minimal.py` | `NO_EVIDENCE_ABSTENTION_MESSAGE`; empty retrieval (including a cache hit of an empty result) returns before any provider call |

Not touched: `rules.py` (frozen R0 baseline), `understanding.py`, `concepts.py`, `comparison_guard.py`, config, cache, guards, schema, aliases/ML. `SCOPE_REASON_CODES` is unchanged; `scope_no_evidence` is an additive code defined in `service.py` (the response schema already allows any `reason_code` when rejected).

## Contracts: original → revised

- **Identity:** classifier substring CIK (unchecked) → extractor CIK is authoritative; any classifier company not confirmed by the extractor refuses before lookup; explicit validated `CIK n` now drives a structured lookup (it never did before).
- **Years:** any year token = FY on XBRL, company-only on dense → XBRL only for one explicit fiscal year (`FY2019`, `fiscal year 2019`, `FY 2019`) inside 2016–2020; calendar / filing / bare years are never promoted to a fiscal year (XBRL skipped, dense stays company-only per Gate B). `FY2019` now reaches XBRL (previously invisible to the classifier) with the same FY the dense route would filter on.
- **Empty evidence:** `answered` + provider call + 0 citations → `rejected` / `scope_no_evidence`, 0 provider calls, still exactly one filtered search and no widening. Only the dense route changed; XBRL no-fact handling is untouched.
- Windows unchanged: dense 1993–2020, structured 2016–2020.

## Evidence

Red → green: 23 of the first 50 new tests (F1 lookalikes and disagreement, F3 extensions, F4 non-fiscal years, F2 empty evidence) failed against the unrepaired code; all pass after the patch. A later review found two defects in my own first patch (names ending in `.` falsely refused with a possessive, and 7/40 punctuation-glued tails answered), fixed with added tests.

| Check (real SEC gazetteer + XBRL index, 40 sampled registrants, stub backends) | Result |
|---|---|
| exact-name controls (4 syntaxes: possessive, plain, “For X,”, trailing “?”) | 40/40 each correct CIK and FY; 0 false refusals |
| prefix lookalike (`X<name>`), XBRL and dense shapes | 0 structured lookups, 0 dense scoped to the embedded registrant, 40/40 refused (before: 40/40 wrong) |
| infix/glued lookalike (`<name>ZZ`) | 0/40 answered (the verifier found 7/40 before the glue rule) |
| extension (`<name> Holdings Ltd`, `<name> International`) | 0 structured, 40/40 refused each |
| calendar / “filed in” / bare 2019 | 0 structured lookups; dense company-only (CIK filter only) 40/40 |
| `FY2019` | 40/40 structured with FY 2019 |
| 41 exact shared names × 3 shapes | 123/123 `scope_company_ambiguous`, 0 backend calls |
| 40 registered names nested inside other registrants | 40/40 never resolved to the shorter entity |
| Unchanged B7 validator rerun (`validate_group3_final.py`, sha recorded) | offline failures 5 → 0; lookalike wrong-company 40 → 0 (controls 40/40); zero-row: answered+provider 1 → rejected `scope_no_evidence`+provider 0; all 8 gates PASS; 28 live requests, 0 failures; real Qwen + 10,487,096-row table read-only, fake provider |

Latency (tiny local samples, fake provider, not p95/SLA): cold dense miss 739 ms; warm misses 66–135 ms; cache hits 8–9 ms; structured 9–14 ms; refusals 0.6–8 ms.

Regression: doctor PASS; `--portable` **2,753 passed / 39 deselected** (+55 new); `-m "not generation_api"` **2,791 passed / 0 failed / 1 deselected** (one earlier identical-code run showed 1 skipped, not reproduced on two reruns, test not identified); 414 targeted passed. Pandas DLL issue did not recur. Two existing assertions in `tests/test_api_metadata_routing.py` were updated on purpose (empty evidence was asserted as `answered`; it is now `rejected`/`scope_no_evidence`, provider calls 0) — a strengthening, no other test was altered.

## Acceptance matrix

| Gate | Result |
|---|---|
| F1 identity | **PASS** — 0 wrong-CIK lookups (fixtures, 40 real lookalikes ×3 variants); disagreement refuses before lookup |
| F3 containment | **PASS** — extensions never select the embedded registrant; registered long names keep identity |
| F4 time semantics | **PASS** — non-fiscal years never reach XBRL as a FY |
| F2 evidence | **PASS** — 0 provider calls, including cache hits |
| Existing scope / tags / security | **PASS** — 123/123 collisions, R2 on/off tests, guards, cache isolation, citations 5/5 |
| Offline safety | TEST 0/3, paid 0, AWS 0, index writes 0 |

## Residual risks (for the independent review)

1. **Company-only dense for non-fiscal years:** “calendar year 2019” / “filed in 2019” questions that XBRL no longer answers fall to a CIK-only dense search. This preserves the documented Gate B policy but can retrieve other years’ text; a period-specific refusal on that route is a policy decision, not made here.
2. **Extension rule is a narrow list:** names continued by other words (`ACME CORP Brazil`) or *prefix* extensions (`New ACME CORP`) are not distinguishable from ordinary syntax and still resolve to the embedded registrant. Coverage was traded for safety only where wording is unambiguous.
3. `2019 fiscal year` (reversed order) is read by the B1 extractor as a bare year, so it is conservatively not structured.
4. The three independent probe families are developer-authored and the 40-name sample is not exhaustive; zero violations is not proof of zero risk. F5 (comparison over-refusal) is unchanged.
5. The structured route still uses `classify_intent` for intent/concept only; its frozen DEV baseline is unchanged.

## Changed files

Tracked (modified): `src/api/scope.py`, `src/api/service.py`, `src/generation/minimal.py`, `tests/test_api_metadata_routing.py`, `Progress.md` (append only).
Untracked (new): `tests/test_b7a_identity_integrity.py`, `tests/test_b7a_empty_evidence.py`, `scripts/validate_group3_b7a_repairs.py`, `results/group3_b7a_repair_validation.json`, this report, `prompts/task_4.B7a_…md`. Nothing staged, committed or pushed.

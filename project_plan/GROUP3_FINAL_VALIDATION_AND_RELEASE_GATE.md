# Group 3 Task 4.B7 — Final validation and release gate (local integration)

Evidence: `results/group3_final_validation.json` (aggregate-only). Probe script: `scripts/validate_group3_final.py` (new, read-only, offline, fake provider).
Source revision validated: `62e23fb` on `main` (ancestry `bf1e358` → `b79c744` → `b3aded3` → `62e23fb` verified; working-tree changes outside the preserved set: none in `src/`, `tests/`, `configs/`).

## Executive verdict

| Scope | Verdict |
|---|---|
| **Overall — local integration** | **NO-GO** (one mandatory safety gate fails: identity correctness, finding F1) |
| Public / cloud deployment | **NOT EVALUATED / NO CLAIM** (no infrastructure, traffic, alerting, scale or access-control testing) |

The Gate B dense scoping, the shared-name collision fix, the comparison guard and R2 tag selection all behaved correctly under every probe. The NO-GO comes from a single, reproducible defect on the structured-XBRL fast path: it can answer for the **wrong company** (F1). The task's own policy makes any confirmed wrong-company answer a NO-GO. The fix is small and belongs in a separate repair task (B7 froze `src/`).

## Component decisions

| Component | Decision | Basis |
|---|---|---|
| Gate B dense scope filtering (cik / explicit FY, refusals, no retry) | **GO** | 5/5 dense-scope probes, live predicates exact, 0 refusals reaching retriever/provider |
| Shared-name collision fix | **GO** | 41 exact strings / 53 normalized names shared by 2+ CIKs in the real gazetteer; 123 requests (3 shapes each, XBRL and dense) all `scope_company_ambiguous`, 0 backend calls |
| Comparison guard | **CONDITIONAL GO** | 7/7 comparison probes refused; documented over-refusal (F5) |
| R2 concept tag selection | **CONDITIONAL GO** | 14/14 concept probes; 0 wrong-tag routes; ships only together with the F1 repair |
| Structured-XBRL route identity | **NO-GO** | F1 |
| Scoped zero-row abstention | **CONDITIONAL** | F2 |
| Aliases / ML | OFF, verified; promotion remains NO-GO | no live import; `/status` `disabled` |

## Mandatory gates

| # | Gate | Result |
|---|---|---|
| 1 | Identity correctness | **FAIL** — collisions PASS; partial-word lookalike names answered for the wrong CIK (40/40 real-registrant sample; fixture reproducer) |
| 2 | Concept correctness | PASS — basic / diluted / contract-revenue positives (6/6), 8/8 negatives (basic+diluted, bare EPS, revenue, net sales, per-share net-income collision, out-of-window, no year, FY2021), R2-OFF returns to R0 |
| 3 | Scope correctness | PASS with a sub-finding — no scoped→unscoped fallback, correct FY semantics for the dense route, refusals precede both routes, 0 provider/retriever/lookup calls on 10 live + 26 offline rejected requests. Zero-row abstention is **not deterministic** (F2) |
| 4 | Citation / evidence | PASS (small N) — 5 live dense answers, 5 citations: all in the retrieved set, all matching cik/FY; XBRL citations equal the lookup accession and the value was found in the raw SQL candidates. Real provider never used |
| 5 | Security and regression | PASS — doctor, portable, non-generation green; injection refused before routing (offline and live), cache stats unchanged by refusals, 0 log lines containing question text |
| 6 | Deployment invariants | PASS — aliases / classifier / cascade / SetFit not imported by the live app (clean-subprocess check), unscoped default OFF, protected TEST 0/3, paid calls 0, AWS 0, index writes 0 |
| 7 | Observability | PASS — `/status` shows `group3-concepts-v1`, `disabled`, `enabled`, `refused`; `/query` keys unchanged; R2-OFF parse verified (the `frozen_rules` status string is verified by code and `test_api_dependencies`, not by rebuilding the live app) |
| 8 | Reproducibility | PASS — commands below, fixed probe ids, JSON aggregates |

## Findings (no quiet fixes; all unpatched)

| ID | Severity | Status | Finding | Release impact |
|---|---|---|---|---|
| **F1** | **HIGH** | proven | `classify_intent` (frozen Task 3.8) resolves the CIK by **substring**; `ScopePolicy.precheck` uses a word-bounded extractor and never checks the two agree, and the XBRL route runs before `decide()`. Text such as `MACME CORP …` (fixture, `ACME CORP`=111) or `X<registrant name> …` returns a structured fact for the embedded registrant. The dense route correctly refuses the same text (`scope_company_required`). Real gazetteer: **40/40** sampled registrants (control: 40/40 correct) answered for the lookalike. | Gate 1 FAIL → NO-GO |
| F2 | MEDIUM | proven (fake provider) | `cik=1800, FY=2001` (no dense rows): predicate sound, no widening, but `check_dense_context([])` and the output guard allow, the provider is called on empty context, `status=answered`, 0 citations. Abstention depends on the model. | not a leak; repair before relying on it |
| F3 | MEDIUM | proven (fixture) | `ACME CORP Holdings Ltd` resolves to `ACME CORP` on both routes (exact-name limitation) | same class as F1; fold into the repair or accept |
| F4 | MEDIUM | proven (fixture) | “calendar year 2019”, “10-K filed in 2019” and bare “in 2019” become **fiscal year** 2019 on the XBRL route but company-only on the dense route; `FY2019` goes dense | wrong-period risk; document or repair |
| F5 | LOW | observed | a single-company question containing “compared with other firms” is refused | safe direction |

**Proposed repair task (B7a, separate):** (1) before any XBRL lookup, require the extractor's resolved CIK to equal `classify_intent`'s CIK (else refuse `scope_company_required`) and drive the lookup from the extractor; (2) short-circuit to a deterministic abstention when approved context is empty; (3) take XBRL fiscal year only from `understanding.fiscal_years`; (4) add the F1/F3/F4 reproducers to the suite; then re-run this validation.

## Evidence audit (B4 / B3 / B5)

- Stored aggregates re-read: R0 accuracy 0.8582 / macro-F1 0.8871 (matches Phase 3.8); R2 0.999 / 0.987 on both G1 and G2 schemes; `protected_test_accessed: false`. B7 did not re-score DEV.
- The R2 result is **DEV-informed**, template-generated (107 templates, six labelled intents, no narrative intents); the strict G1 CI floor of 0.000 does not establish generalization. Concept tag selection here is validated by new developer-authored probes only (not human-blind).
- B3 decision remains NO-ML (R1 `NO PROMOTION`, unsafe label-variant defect excluded; SetFit/DeBERTa not promoted); B5 aliases remain unadjudicated and disabled.

## Real local smoke (newly run, not cited)

Real app, Qwen3-Embedding-0.6B (offline), 10,487,096-row LanceDB table opened read-only, real XBRL index, real 13,230-name SEC gazetteer, **fake provider**, 28 requests, 3 companies (CIK 1800/FY2019, 3197/FY2018, 5981/FY2018); no unscoped scan.

| Class | n | min / median / max (ms) |
|---|---|---|
| Structured XBRL (9) | 9 | 12.0 / 16.4 / 26.7 |
| Dense cold first miss | 1 | 744 |
| Dense warmed misses | 5 | 80 / 110 / 129 |
| Cache hits | 3 | 9.0 / 9.9 / 12.8 |
| Refusals | 10 | 1.0 / 9.7 / 13.8 |

Tiny, laptop, fake-provider samples; **no p95 or SLA**; populations are not equivalent. Observed: positive XBRL calls used exactly one lookup with the exact tag, CIK and FY; scoped dense results had only the requested CIK and FY; repeats made zero retrieves but still ran the provider and guards; an other-year request and a CIK-only request missed the cache (filter-separated keys). Abbott has no dense FY2018 rows, so probes use dense years that exist.

## Regression (exact)

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor                                  # PASS
.\.venv\Scripts\python.exe scripts/dev.py test --portable                         # 2698 passed, 39 deselected
.\.venv\Scripts\python.exe -m pytest -m "not generation_api" --tb=short           # 2736 passed, 1 deselected, 0 failed
.\.venv\Scripts\python.exe -m pytest tests/test_api_metadata_routing.py tests/test_b6_routing_integration.py tests/test_concept_matching.py tests/test_company_aliases.py tests/test_query_understanding.py tests/test_api_dependencies.py tests/test_production_retriever.py tests/test_group3_router_bakeoff.py   # 359 passed
.\.venv\Scripts\python.exe -u scripts/validate_group3_final.py --suites-json <suites.json> --live
```

Python 3.11.9, pytest 9.1.1, Windows 11 laptop with CUDA. The pandas DLL failure did not recur. `generation_api` (live OpenRouter) was excluded by marker; the existing suites do not exercise the F1 shapes, which is why they are green.

## Discrepancy log

- Reported baseline reproduced exactly (2,698 / 2,736).
- The B6 claim “shared names ambiguous on every route” holds; the claim that wrong-CIK selection is prevented does **not** hold for non-exact (substring) text on the XBRL route.
- Alias count, the 41 vs 53 collision numbers and the dense-corpus coverage figures reproduced from live data.

## Deferred / not done

B7a repair; independent adjudication for aliases; human-blind probes; real-provider zero-row behavior; load and SLO testing; cloud deployment. Preserved untouched: `.env.example`, the 69 deletions, nine unrelated untracked items, the prunable RAG-router worktree. Protected TEST 0/3.

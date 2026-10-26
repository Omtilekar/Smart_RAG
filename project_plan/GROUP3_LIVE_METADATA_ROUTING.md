# Group 3 Task 3.2 (Gate B) — Live metadata-filter routing

Not historical Phase 3 Task 3.2. Code: `src/api/scope.py` (policy), `src/api/service.py`,
`src/api/dependencies.py`, `src/generation/minimal.py` (`answer(..., retrieval_filters=)`),
`src/config.py` (`ALLOW_UNSCOPED_DENSE_SEARCH`). Tests: `tests/test_api_metadata_routing.py`.
Smoke: `scripts/smoke_live_metadata_routing.py` → `results/group3_gate_b_live_metadata_smoke.json`.

## What changed in the live path

`/query`: input guard → structured XBRL route (unchanged, first) → **scope policy** → dense
generation. The policy runs `QueryUnderstandingExtractor` (built once at startup from the
production gazetteer, 13,443 names, and the frozen tag registry) and either passes validated ints
`{"cik":…, "fiscal_year":…}` to `ProductionDenseRetriever.retrieve` (through the unchanged
`CachedRetriever` and `build_predicate`) or returns a typed refusal. The user text is embedded
unchanged. Dev mode (BGE, no scalar indexes, small) is an explicit pass-through, never a
`TypeError` fallback. Injected test fakes without a policy keep legacy behavior; real
dependencies always carry one.

## Policy

Corpus: 10-K only, **FY 1993–2020** (EDGAR-CORPUS; distinct from the 2016–2020 XBRL window, which
only governs structured facts). Only `cik` and `fiscal_year` are indexed.

| Question pattern | Extracted scope | Result |
|---|---|---|
| "…for MICROSOFT CORP in FY2014" | one CIK + explicit FY | filter `cik = 789019 AND fiscal_year = 2014` |
| "…MICROSOFT CORP annual reports" | one CIK | filter `cik = 789019` |
| "…in 2019" / "10-K filed in 2020" / "fiscal year ended Sept 26, 2020" | CIK; year not explicit-FY | CIK-only; year never guessed |
| two companies / two FYs / FY range | multi-value | refuse `scope_multi_value_unsupported` (no fan-out) |
| name maps to 2 CIKs, unknown CIK number, partial overlap | ambiguous | refuse `scope_company_ambiguous` |
| FY outside 1993–2020 | unsupported | refuse `scope_fiscal_year_unsupported` |
| 10-Q, 10-K/A, 8-K, 10-KT… | unsupported form | refuse `scope_form_type_unsupported` |
| no company (incl. year-only, unknown company) | unscoped | refuse `scope_company_required` |
| numeric fact resolvable by XBRL route | — | structured route, no retrieval |
| unresolved XBRL fact that names a company | falls to dense | scoped as above |

Refusals are HTTP 200, `status="rejected"`, `route=null`, new stable `reason_code`s (the existing
response schema and the UI already render `rejected` + `reason_code`). No retry unfiltered after an
empty scoped result. `ALLOW_UNSCOPED_DENSE_SEARCH=true` (default false) opts unscoped/year-only
questions into the slow scan; ambiguity, multi-value, unsupported year/form are refused regardless.

## Cache

`CachedRetriever` already hashes `metadata_filters` plus the production index/model identity into
the key; tests assert distinct keys for none / cik A / cik B / cik+FY A / cik+FY B / schema version /
retriever kind, that a different scope on the same question misses, and that cache hits still run
the retrieval-security, context and output guards and the provider. Only raw retrieval evidence is cached.

## Observability

`/status` `config` adds `metadata_scope_routing` and `unscoped_dense_search`. The
`request_completed` log gains a low-cardinality `scope` label (`filtered_cik_fy`, `filtered_cik`,
`refused_<code>`…); no company names or query text. `/health`, `/docs`, response schema unchanged.

## Measured (local, tiny sample — not an SLA; RTX 5060 Laptop GPU, warm after request 1)

Fake provider, real Qwen3 + 10.49M-row table. 6 scoped requests (3 companies × CIK+FY, CIK-only):
all 6 reached `retrieve` with exactly the expected filters and returned only that CIK/FY; all 6
repeats were cache hits with zero retrieves.

- Query understanding: 2.8 ms mean per request (50 reps, 13,443 gazetteer names).
- Scoped miss, full POST /query: 723 ms (cold), then 64–164 ms (median of all six 143 ms).
- Of that, retriever total 53–149 ms after warm-up; Qwen query embedding 39–137 ms; so the LanceDB
  scoped search is roughly 10–40 ms. Cache hit full request: 11–15 ms. Refusals: 7–8 ms.
- Unscoped scan was **not** re-run; Gate A's ~33 s stands for the opt-in path.

## Limitations

- Companies must be named by SEC registrant name as in the gazetteer (e.g. `MICROSOFT CORP`,
  `WALMART INC.`); short aliases ("Microsoft") do not resolve and get `scope_company_required`.
  Auto-derived aliases were deliberately not added (wrong-company narrowing is worse than refusal).
- Not every company/year exists in the index (e.g. Microsoft FY1994–2014 only); a sound filter with
  no rows yields an abstention, not a broader search.
- Comparative / multi-year questions are refused, not fanned out.
- CRAG still disabled (0.5531 is dev-index calibrated); no classifier, reranker, ANN or BM25.
- Intent routing is still the Phase 3 rules router in the XBRL path only; the 6-intent offline
  baseline (85.82 %) is not promoted.

# Task 4.B2 — Group 3.2: Live Production Metadata Filter Routing (Gate B)

## Mission
Integrate the **already implemented, typed deterministic query-understanding contract** with the **already live Qwen production dense retriever**, so *unambiguous single-company questions* can use the frozen `cik` and optional `fiscal_year` LanceDB metadata prefilters. Preserve correct answers, provenance, cache isolation, safety, and existing API contracts. Prove the improvement with local live-path measurements. **Do not train a classifier, enable CRAG, change Phase 3 retrieval decisions, or rebuild the index.**

This is Group 3 Task 3.2, not historical Phase 3 Task 3.2. Use this filename and numbered scope to avoid clashes.

## Source of truth / confirmed starting state
- Group 2: `ProductionDenseRetriever` in `src/retrieval/production.py`, Qwen/Qwen3-Embedding-0.6B revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, 1024 dimensions, 10,487,096 LanceDB rows, production default and explicit dev mode only.
- Group 3.1: `src/router/understanding.py` defines `QueryUnderstanding`, `QueryUnderstandingExtractor`, `ProposedRetrievalFilter` and `propose_retrieval_filter`; 48 focused tests. `CompanyGazetteer.entries()` and `.known_ciks()` are additive read-only accessors. No live API wiring yet.
- `src/router/rules.py` offline six-intent DEV baseline 85.82% (1658/1932), macro-F1 .8871, **must not be silently changed or declared live**.
- Exact production full-scan local smoke ~33 seconds per dense question; direct scoped CIK+FY search ~61–77 ms, CIK-only ~82 ms. These are component-level local measurements, not end-to-end latency guarantees.
- Production index has BTree indexes on `cik`, `fiscal_year`; keep exact cosine, dense-only, no reranker/ANN/BM25/RRF. `company` in production rows may be NULL and rendered `CIK <number>`.
- CRAG `.5531` calibrated on a smaller dev index is NOT valid for this production dataset: keep it disabled.
- Portable test run after Group 3.1 corrections: **2432 passed, 38 deselected, 1 Starlette deprecation warning**. Previous non-generation suite had two known environment-related pandas Application Control failures; keep these explicit, don't claim suite green.
- Existing `main` commit `bf1e358` locally recorded for Group 2; push permission was previously denied. Inspect current Git state; do not assume push occurred or override permission controls. `.env.example` has previously been modified and may be inaccessible; preserve it.

## 0. Preflight and baseline preservation
Run from `C:\Om\Codes\RAG` main checkout only:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git log -1 --oneline
git status --short
git worktree list
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

Inventory any dirty/untracked files and isolate task changes; **never** reset/clean/discard user work, touch the stopped `RAG-router` worktree, or commit/push unless separately requested. If the checked-out branch or actual source state materially differs, report and use the real code as authority.

Read before edits:

```text
Progress.md (latest Group 3.1 and Gate A entries)
project_plan/GROUP3_QUERY_UNDERSTANDING.md
project_plan/TASK_4A_PRODUCTION_DENSE_RETRIEVER.md
project_plan/PHASE3_METADATA_PREFILTERING.md
project_plan/PHASE3_RULES_FIRST_ROUTER.md
src/router/understanding.py
src/router/rules.py
src/retrieval/production.py
src/retrieval/cache.py
src/index/lancedb_index.py
src/api/app.py
src/api/service.py
src/api/dependencies.py
src/api/schemas.py
src/config.py
src/guards/* (existing input/retrieval/context/output guards)
tests/test_query_understanding.py
tests/test_production_retriever.py
tests/test_api_service.py
tests/test_api_retrieval_cache_integration.py
scripts/smoke_production_dense.py
results/phase_4a_production_dense_smoke.json
```

Map actual call graph, dependency constructors and return dataclasses. Determine whether existing `.retrieve(query, k, ...)` filters are accepted all the way to LanceDB. Avoid imaginary method signatures. Inspect actual intent routing: production XBRL path is currently simplified; do **not** promote a full 6/10-intent or 10-intent offline classifier into live in this task.

## 1. Define explicit, conservative scope policy (no guessing)
Build/attach the **deterministic extraction** to the live request flow, after input safety guard and before retrieval, with no new inference model or network requests. Use the existing `QueryUnderstandingExtractor` and `propose_retrieval_filter` rather than implementing a competing company parser.

Required decisions:
- **Single unambiguous CIK:** allow `cik` prefilter. Add `fiscal_year` only if the extracted year clearly matches **fiscal-year intent** and available corpus semantics; never treat an arbitrary calendar, filing, publication or comparison year as fiscal year without evidence.
- **Single CIK with ambiguous/absent fiscal year:** company-only if sound; do not invent FY.
- **Ambiguous company/alias, conflicting CIK, unresolved symbol:** never filter to a guessed company. Return an explicit unresolved status and follow a documented safe policy.
- **Multiple companies, multi-year ranges or comparisons:** no silent collapse into first company/year. Do not claim a single equality filter can satisfy multi-valued scope. If the existing filter API cannot represent multi-value safely, choose a bounded *explicit unsupported/clarification policy* with no expensive full-scan fallback; fully tested. Do not add fan-out or multi-query aggregation in this task unless already supported safely by code.
- **Out of corpus scope (non-10-K / unsupported FY):** do not silently broaden or fabricate evidence. The normalization/extraction state must say unsupported/unknown, with a truthful API behavior.
- **Unscoped narrative questions:** choose an explicit bounded policy **before** implementation. They must never accidentally trigger an unbounded ~33-second scan as an undocumented fallthrough. Prefer documented clarification / bounded refusal / opt-in slow path if consistent with existing request/response schema; choose the smallest backwards-compatible safe behavior and report its trade-offs. No generic 404 or fake success. Retain existing behavior only where necessary for API compatibility, and document remaining latency risk accurately.
- **No results after an otherwise sound filter:** do not automatically retry unfiltered; preserve refusal/no evidence as appropriate.
- **XBRL route:** preserve current deterministic semantics; do not misroute fact requests through narrative retrieval, and do not scope an XBRL query using a narrative chunk filter.

Produce a compact, explicit policy table in the design doc with question pattern, extracted scope, route decision, filter(s), and unsupported/fallback behavior. For safety/semantics use real SEC query examples including Apple FY2020, names with aliases, multiple companies, period-vs-filing year, fiscal years absent/unknown, 10-Q vs 10-K, numeric fact, and narrative section queries.

## 2. Integrate at one controlled service boundary
Prefer a single minimal query-understanding orchestration boundary in `src/api/` or a thin router adapter. Keep classifier/training logic absent.

- Construct the extraction dependencies exactly once per app lifecycle if feasible; use read-only existing gazetteer/registry assets. Avoid loading heavy data per request.
- Keep raw query and its extracted fields separate; do not rewrite user text or strip company names before Qwen embedding unless existing frozen architecture explicitly requires it.
- Apply input guardrails before extraction; retain retrieval-security checks, context guards, output guards and citation checks per request, including cached results.
- Pass the filter values using real production retriever API; no unsafe dynamic LanceDB predicate interpolation. Reuse frozen `build_predicate` / exact filtered search implementation.
- Treat `cik` as an integer and FY as a validated integer; never trust free text as predicate SQL.
- Maintain production default, dev explicit opt-in. If dev retriever cannot accept metadata filters, implement an explicit mode-specific strategy or narrowly extend compatible interfaces with tests; **no silent TypeError catch and unfiltered fallback**.
- Retain existing `/query` request/response JSON contract where possible. Do not leak sensitive internals in errors, logs or `/status`. If an additive diagnostic field is truly needed, define schema/tests and document it; avoid exposing raw paths, vectors, secrets, or large user input.
- Ensure user/company ambiguity is not turned into unsupported factual assertions by the generation layer.

## 3. Cache correctness (critical)
The current exact retrieval cache historically keys on query, model/index identity, and behavior. Introducing filters without accounting for them risks serving results from a different CIK/year context.

- Inspect actual cache key construction, identity and wrapper order.
- Ensure the *resolved effective filter semantics* (CIK, FY and scope state as relevant) are included deterministically in cache identity, or prove why request-normalization alone makes collisions impossible; default to filter-inclusive keys.
- Verify `None` vs filtered, year A vs year B, CIK A vs B, and production vs dev cannot cross-hit. A prior unscoped result may never satisfy a scoped request.
- Cache hits must still run existing security/context/output/citation guards.
- No poisoned response, refusal, or fabricated provenance is cached in a way that bypasses guardrails.
- Test invalidation/versioning if the filter policy changes.

## 4. Observability and /status truthfulness
Keep `/health` and `/status` cheap and backward-compatible. Document the new Gate B state truthfully only after it is actually live. Prefer low-cardinality safe diagnostics (e.g., filtered/unfiltered/unsupported, filter dimensions, no user identifiers in logs) and avoid persisting sensitive prompts. Do not report that 70 ms is end-to-end API latency, and don't imply all questions are scoped. Avoid claiming classifier or CRAG is live.

## 5. Tests: deterministic + integration
Add focused tests in repository conventions; use mocks/synthetic in-memory / temporary tables and no remote calls.

At minimum:
1. Extractor called on live narrative route; actual scope reaches retriever and LanceDB predicate without mutation.
2. Known CIK+FY yields both filters; known CIK without safe FY yields only CIK.
3. Ambiguous CIK, multiple companies, range/multiple years, unsupported form, missing scope are handled exactly according to documented conservative policy. No silent first-result selection.
4. No unsafe unscoped exact search from any unsupported/ambiguous case.
5. Known XBRL question still uses the structured route and is unchanged.
6. Query embedding model remains Qwen revision/1024 for production; selected exact/cosine search semantics unchanged.
7. Null `company`, missing result, provenance/citation IDs unchanged.
8. Cache keys differ per effective filters and index identity; a cached dev/unscoped/Cik-A result cannot appear in a different CIK/FY request. Guardrails remain in execution path on cache hit.
9. Dev explicit mode behaves deliberately; bad config fails closed, no silent mode switch.
10. `/status` reports honest production metadata; `/health`, `/docs`, UI/API schemas retain compatibility.
11. Security fuzz: malicious company text / injection cannot become a predicate fragment or bypass safety checks.
12. Tests do not call OpenRouter, AWS, SEC network, or protected TEST.

If integration needs a test fake matching the new retriever interface, make it accurately typed and preserve existing tests rather than weakening test assertions.

## 6. Real local production smoke & performance evidence
After portable regression and focused integration tests pass, perform a **small capped** local smoke using the frozen production index and **fake/local generation provider only**. Never call a paid provider, even indirectly.

Measure separately:
```text
request parsing + query understanding
Qwen warm embedding
LanceDB scoped retrieval (CIK+FY and CIK-only)
cache miss and cache hit
full fake-provider POST /query response latency (when supported)
```

Run a few verified, unambiguous single-company questions; validate scope semantics and final citations. Prove by spy/log/instrumentation that the *live* route invoked `.retrieve(..., cik=..., fiscal_year=...)` (or repository's real signature), not merely that a direct filtered retriever works. Repeat only enough for sanity; avoid excessive full 10.49M scans. If a single deliberately unscoped diagnostic is necessary, prefer existing Gate A recorded 33 s measurement; do not repeat the slow scan unnecessarily.

Record sample sizes, warm/cold status, local hardware, model/device, query patterns, scope/filter, results, component times, and end-to-end timing. If tests reveal a performance regression or live filtering isn't actually used, mark Gate B BLOCKED, not COMPLETE. Do not equate direct ~70ms search with full request latency.

## 7. Regression gates
Run:
```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest tests/test_query_understanding.py tests/test_production_retriever.py
.\.venv\Scripts\python.exe -m pytest -m "not generation_api"
```

The last suite previously had Windows Application Control / pandas DLL failures. Report exact counts, failure tracebacks, and whether they match prior environment block. Never claim all tests green if not. Do not alter security policy or bypass Windows controls to hide them. Portable suite must be green for sign-off.

## 8. Files and reporting
Follow current repository layout. Suggested locations **only if they fit actual architecture**:
```text
src/api/service.py                  # minimal live wiring
src/api/dependencies.py            # extractor lifecycle and dependency binding
src/retrieval/cache.py             # filter-aware cache identity/wrapper (if needed)
src/api/schemas.py                 # only additive compatible diagnostics if justified
tests/test_api_metadata_routing.py # focused Gate B tests
scripts/smoke_live_metadata_routing.py
results/group3_gate_b_live_metadata_smoke.json
project_plan/GROUP3_LIVE_METADATA_ROUTING.md
Progress.md                        # append results; don't rewrite old history
```

Add/modify only what is necessary, and don't claim these paths exist without inspecting the repo. Preserve any unrelated dirty files such as `.env.example`. Update `Progress.md` only with verifiable final results, tests and outstanding decisions. **No commit or push in this task**; the user can request a separate release step after review.

## 9. Hard boundaries
- No Group 3.3 classifier training/bake-off, SetFit, DeBERTa or LLM router.
- No automatic broad router-taxonomy migration or promotion of unmeasured narrative intents to tested status.
- No CRAG threshold on production (keep disabled).
- No ANN/BM25/RRF/reranking switch; no embedding/index/chunk rebuilds.
- No protected SEC TEST runs (must stay 0/3); no paid generation, OpenRouter, AWS, actual deployment or remote network access.
- No deleting/rebasing/resetting other worktrees; no automatic Git commits or pushes.
- Preserve existing provenance/citations, guards and cache correctness.

## 10. Acceptance criteria (all required)
- [ ] Live single-company narrative path demonstrably applies correct CIK (and FY only when safe) to real 10.49M Qwen retriever.
- [ ] Ambiguous, multivalued, unsupported and unscoped requests follow documented conservative behavior; no silent wrong narrowing and no accidental ~33 s fallback.
- [ ] Cache is filter-safe, index-isolated, guardrails preserved; tests for each.
- [ ] XBRL route, `/query` schema, `/health`, `/status`, UI and citation provenance remain valid.
- [ ] Portable suite green; targeted tests green; non-generation failures explained if any.
- [ ] Real local scoped live smoke passes with measured **component vs end-to-end** timings and no paid provider.
- [ ] Documentation and Progress append record current supported coverage and limitations without overclaiming.
- [ ] No protected TEST / AWS / OpenRouter access; no index rebuild or Git write operation.

## 11. Final Claude report format
```text
GATE B STATUS: COMPLETE / PARTIAL / BLOCKED
PRE-FLIGHT: branch, HEAD, dirty files preserved
CURRENT LIVE CONTRACT: exactly which query path changed
ROUTING POLICY: single CIK/FY, company only, ambiguous, multi-company, multi-year, unscoped, unsupported form, XBRL
IMPLEMENTATION: files, interfaces, cache/filter/security guards
REAL LIVE SMOKE: scope evidence; filter assertions; local timings with sample size and honest p50/p95 only where meaningful
TESTS: doctor, portable, targeted, non-generation, exact failures if any
REMAINING LIMITATIONS: missing coverage, 33 s fallback if any, company names, CRAG/classifier status
SAFETY: protected TEST 0/3; generation API 0; AWS 0; index rebuild NO
GIT: status, diff --stat, commit/push NOT performed
NEXT: ready or blocked for Group 3.3 classifier experiment
```

Stop after delivering this report. Do not autonomously start Task 3.3.

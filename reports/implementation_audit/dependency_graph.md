# Serving dependency graph

## Tooling and method

`graphify.exe` is installed at `C:\Users\omtil\AppData\Roaming\Python\Python314\Scripts\graphify.exe`; `graphify --help` shows `extract`, `path`, `query`, `explain` and other commands. There is **no `graphify-out/graph.json`** in this repository. `extract` is documented as AST **plus semantic LLM extraction**, requiring a backend and writing `graphify-out/`; the audit forbids network/install and new outputs outside the report directory. Thus Graphify **was located and inspected but not executed as an extractor**. The graph below is from a read-only Python `ast` scan plus direct source tracing, not a Graphify-generated graph. The scan found 122 `src` Python modules and 162 `src.*` import statements. Static imports alone do not prove runtime invocation; the source-call checks below do.

## Actual active edges

```text
src.api.local_server.main
  -> src.api.app.create_app
     -> RequestBoundaryMiddleware (all execution modes)
     -> build_production_dependencies (lifespan; real dependencies only)
        -> ProductionDenseRetriever(Qwen3, 10.49M-row LanceDB) or explicit dev BaselineRetriever
        -> optional CachedRetriever -> MinimalGenerator -> provider
        -> ScopePolicy(QueryUnderstandingExtractor) + ConceptResolver
        -> XbrlFactIndex(read-only DuckDB)
     -> legacy POST /query -> handle_query
        -> input guard -> ScopePolicy precheck -> rules/classifier + concept resolver
        -> exact XBRL lookup -> structured numeric guard -> response
        -> OR ScopePolicy decide -> filtered dense -> retrieval cache
           -> row-scope check -> retrieval security -> context guard
           -> optional semantic answer cache -> provider -> output/citation guard -> response
     -> opt-in POST /query/prepare -> ContractEngine.prepare -> session-bound plan
     -> opt-in POST /query/execute -> ContractEngine.authorize -> plan consume
        -> execute_authorized -> exact XBRL OR filtered narrative dense -> response
```

Exact call evidence: `src/api/app.py::{create_app,query,query_prepare,query_execute}`; `src/api/dependencies.py::{_build_dev_dense,_build_production_dense,build_production_dependencies}`; `src/api/service.py::{handle_query,_try_structured_xbrl_route,_structured_fact_outcome,execute_authorized}`; `src/api/scope.py::ScopePolicy`; `src/generation/minimal.py::MinimalGenerator._answer_with_diagnostics`; `src/retrieval/production.py::ProductionDenseRetriever.retrieve`; `src/api/request_boundary.py::RequestBoundaryMiddleware`.

## Disconnected, bypassed or conditional code

| Component | Finding | Evidence |
|---|---|---|
| `src/crag/confidence.py` | DEV-calibrated in `scripts/run_phase3_crag.py`; no import/call from `src/api`. Not a live confidence gate. | AST API-import scan; `project_plan/PHASE3_EXIT_AUDIT.md`. |
| `src/retrieval/hybrid.py`, `src/retrieval/sparse.py`, `src/retrieval/reranked.py`, `src/rerank/cross_encoder.py` | Offline ablations retained; selected live stack uses dense-only/no-rerank. This is a deliberate negative-result decision. | `src/api/dependencies.py`, Phase 3 exit audit. |
| `src/nav/section_navigation.py`, `src/sql/derived.py` | Offline benchmark paths; no serving import. Workbench v1 does not promise multi-company derived math or section navigation. | AST API-import scan; `src/api/service.py::execute_authorized`. |
| `src/router/classifier.py`, `src/router/cascade.py` | Bakeoff/experimental ML; no API import. The live router is rules plus deterministic understanding/concept matching. | `scripts/run_group3_router_bakeoff.py`, `src/api/service.py`. |
| `src/retrieval/baseline.py`, BGE | Only used when `DENSE_RETRIEVER_MODE=dev`; default is production and does not fall back. | `src/api/dependencies.py::build_production_dependencies`, `src/config.py`. |
| `src/generation/semantic_cache.py` | Connected only if `SEMANTIC_PROMPT_CACHE_ENABLED=true`; new untracked dirty-tree implementation; default off. | `src/api/dependencies.py`, `src/config.py`, `tests/test_semantic_prompt_cache.py`. |
| `src/generation/prompt_cache.py` | Provider layout/metrics path conditional on `PROMPT_CACHE_ENABLED=true`; default off. | `src/config.py`, `src/generation/minimal.py`. |
| Legacy structured miss | Can drop to scoped dense; typed exact fact cannot. | `src/api/service.py::_try_structured_xbrl_route` vs `execute_authorized`. |

The scan does not model dynamic imports, dependency injection or conditionals by itself. Those edges were checked against the named functions. No full Graphify semantic graph or runtime trace was produced.

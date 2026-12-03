# Current architecture and execution paths

Snapshot: `main`/`8cce38c` plus pre-existing working-tree changes, 2026-11-03. This is a source-traced architecture, not a claim that a current production instance was started. See [the SVG](architecture_current.svg) and [dependency evidence](dependency_graph.md).

## Entry and mode selection

`src/api/local_server.py::main` accepts `legacy` (default), `confirmed_scope_v1`, or `workbench_v1`, enforces loopback and a single Uvicorn worker. `src/api/app.py::create_app` enforces `RequestBoundaryMiddleware` by default; real dependencies are built lazily in lifespan by `src/api/dependencies.py::build_production_dependencies`. The boundary checks peer/Host/Origin, JSON content, body/depth limits, a session token and per-process rate/concurrency limits (`src/api/request_boundary.py`). A session is a local capability, **not** authentication of a person. `/health` is liveness; `/status` exposes dependency/cache state.

## Legacy `/query` (default)

`app.query` → `service.handle_query` → `guards.input.check_input` → `router.understanding.normalize_query` → `ScopePolicy.precheck` (identity/form/period/comparison) → `router.rules.classify_intent` with optional `router.concepts.ConceptResolver`. A fully resolved eligible fact uses `XbrlFactIndex.lookup` in read-only `data/xbrl.duckdb`, `check_structured_numeric_output`, then returns value/unit/accession. An incomplete/unsupported/not-found legacy structured attempt can reach the dense route after scope policy decides; that fallback is a property of legacy only (`src/api/service.py::_try_structured_xbrl_route`, `handle_query`).

The dense branch calls `MinimalGenerator.answer` with CIK/FY filters selected by `ScopePolicy.decide`. It uses `CachedRetriever` over `ProductionDenseRetriever` (if `RETRIEVAL_CACHE_ENABLED=true`), Qwen3 embeddings and the exact-cosine LanceDB table. Each retrieved row is checked against the requested CIK/FY and 10-K form, including cache hits. `RetrievalSecurityGuard.filter` and `check_dense_context` run before prompt construction. The configured OpenRouter/Ollama provider generates once; `check_dense_output` checks citation IDs and output policy before the API returns. No-evidence and guard-emptied context stop before provider invocation (`src/generation/minimal.py::_answer_with_diagnostics`). The optional provider prefix and semantic answer caches are off by default (`src/config.py`); semantic hits still run retrieval and evidence guards.

## Confirmed/workbench opt-in

In `confirmed_scope_v1` and `workbench_v1`, prose sent to `/query` is refused with confirmation required. `/query/prepare` uses `ContractEngine.prepare` for suggestions and a canonical typed task; a ready preview creates a session-bound, single-use server plan. `/query/execute` calls `ContractEngine.authorize`, consumes the matching plan, then `service.execute_authorized`. An exact XBRL fact task requires one CIK, 10-K, eligible FY/tag; missing facts reject with **no** dense fallback. A narrative task passes exact CIK plus optional FY filter to the production dense retriever. `workbench_v1` adds read-only official-name/catalogue coverage routes and output policy v2; it remains opt-in. The catalogue's index presence does not prove a filing or answer (`src/api/app.py`, `src/api/query_contract.py`, `src/api/workbench_catalogue.py`, `src/api/service.py`).

## Data and indexes

Offline: EDGAR corpus/primary SEC filings and XBRL data → `src/parse`, `scripts/normalize_full_corpus.py` → `scripts/chunk_full_corpus.py` (256 tokens, no overlap) → Qwen3 embedding shards → `src/index/lancedb_index_full.py` → exact-cosine 10,487,096-row production table; XBRL facts remain in DuckDB. Config and artifact hashes, checkpoint logs and manifests bind the build (`src/artifacts/versioning.py`; `results/phase_4_1_full_corpus_normalization.json`, `results/phase_4_2_full_corpus_chunking.json`, `results/phase_4_4_full_corpus_vector_index_summary.json`). The default `DENSE_RETRIEVER_MODE=production` validates table/model/index identity and refuses startup if unavailable; `dev` is a deliberate opt-in, not a fallback (`src/config.py`, `src/api/dependencies.py`).

## Evaluation and operations

`src/eval/` owns truth contracts, split discipline, metrics and protected TEST access; Phase 3 selections are recorded in `project_plan/PHASE3_EXIT_AUDIT.md`. `Dockerfile`/`infra/terraform/` are a historical deferred deployment skeleton, not the current loopback workbench runtime. No cloud stack is applied, no independent release sign-off exists, and Phase 4.15-4.18 remain open (`project_plan/PROJECT_EXECUTION.md`, `results/group3_b7v_release_gate_matrix.json`).

## Diagram comparison

`.archify/architecture-sec-rag-20261025-163440/candidate.json` is a valid Archify 3.2.0 artifact (read-only `inspect` and `validate` passed; candidate SHA-256 `c8cc4498a960d0412ffde9cd88218c6ec108d16477e5a45822baa8b4e00df4ad`). It correctly shows the production Qwen index, dense/XBRL split and guards for the then-current legacy path. It is **outdated** as a full current diagram: it has one `POST /query` flow and omits the request boundary, `/query/prepare`/`execute`, plan store, workbench catalogue and mode-dependent output policy. The October 14 diagrams and the screenshot `project_plan/ChatGPT Image Sep 17, 2026, 09_44_53 PM.png` are further outdated: they show BGE/dev dense retrieval as live and the production Qwen artifact as pending. [The new SVG](architecture_current.svg) is an evidence-traced D2 rendering, **not an Archify-generated artifact**.

# Task 4.B1 — Query Understanding Audit and Deterministic Extraction

## Context and objective

This is **Group 3, Step 1** of the production SEC RAG cleanup, not the already-completed historical Phase 3 Task 3.1. Improve and verify the reusable **deterministic query-understanding layer** before Gate B (passing scope filters to the live production retriever) and before training any classifier. The existing Phase 3 rules router must be reused, not reinvented.

Group 2 / Gate A has already switched the live dense path to `Qwen/Qwen3-Embedding-0.6B` (1024-d) and the **10,487,096-row** production LanceDB table. However, the live router does **not** pass CIK/fiscal-year filters, and unscoped exact scans take about **33 seconds**; direct CIK/year-scoped search in the Group 2 smoke was about **61–77 ms**. **Those are local retrieval measurements, not end-to-end performance promises.** This task must not claim to resolve Gate B: it prepares and tests the inputs for the later integration.

Use the main checkout `C:\Om\Codes\RAG`. The old `RAG-router` worktree is paused and out of scope.

## Step 0 — Safe preflight

1. Verify current directory, branch, HEAD, `git status --short`, `git worktree list`, and `git remote -v`. Expected recent local Group 2 commit: `bf1e358`; **verify, do not assume** whether it was pushed. Do not delete/alter the old worktree or its uncommitted changes.
2. Inspect changes currently in the main checkout, including the previously reported modified `.env.example` and unrelated untracked files. **Do not overwrite, stage, discard, reset, clean, commit, or push them.** This task does not commit or push by default.
3. Read `Progress.md`, `PROJECT_OVERVIEW.md` (if present), `project_plan/PHASE3_RULES_FIRST_ROUTER.md`, `project_plan/PHASE3_METADATA_PREFILTERING.md`, `project_plan/TASK_4A_PRODUCTION_DENSE_RETRIEVER.md`, existing router tests/results/config, and relevant API/retrieval code. Inspect actual code before choosing file paths or data types.
4. Do not open protected TEST (remaining 0/3), make paid/OpenRouter generation calls, use AWS, fetch new datasets, train a classifier, or rebuild production artifacts.
5. If pre-existing changes overlap the files required for this task, preserve them and explain the collision; do not resolve through destructive Git commands.

## Step 1 — Audit the real extraction and router contracts

Trace implementations and callers of:

- `src/router/rules.py`: `CompanyGazetteer`, `extract_fiscal_years`, `extract_form_type`, `resolve_xbrl_concept`, `classify_intent`.
- The existing `src/router/` package, structured XBRL dispatcher, tree/section reference parser, API/service/router boundary, and `ProductionDenseRetriever` filter parameters.
- Frozen company mapping, tag registry, supported fiscal-year semantics, relevant configs, and tests.

Produce a concise **before** contract table: input, output, allowed/unknown values, failure mode, data source, consuming caller. Determine whether extraction returns **single vs multiple CIKs / fiscal years**, and whether it distinguishes filing year from fiscal year. Inspect the production index schema directly before assuming `form_type` or section are usable indexed filters. Document the exact mismatch between offline evaluated rules and live dispatch; **do not modify live dispatch in this task**.

Historical router result for comparison only: **1,658/1,932 = 85.82% accuracy; macro F1 0.8871**, across **six evaluated intents**: `xbrl_fact` (1,402), `numeric_derived` (244), `unanswerable` (139), `cross_entity` (105), `out_of_scope` (29), `advice` (13). The full desired 10-intent taxonomy does **not** have trustworthy labels for all categories; do not imply that all ten are measured or silently fabricate examples.

## Step 2 — Specify a typed query-understanding result

Introduce or reuse a small, immutable, typed, import-light representation (name/paths consistent with repository conventions) for deterministic extraction. Suggested semantics, **not mandatory field names**:

```python
QueryUnderstanding(
    company_mentions=...,         # original spans; optional
    resolved_ciks=...,            # zero, one or multiple, never invented
    fiscal_years=...,            # zero, one or multiple, clearly fiscal vs filing year
    form_type=...,               # explicitly recognized or unknown
    section_reference=...,       # when recognized, without assuming vector filter availability
    xbrl_concept=...,            # registry-backed only
    ambiguities=...,             # explicit unresolved / conflicting mentions
    extraction_reasons=...,      # deterministic provenance / rule IDs
)
```

Key requirements:

- Reuse established company→CIK gazetteer. Distinguish **unknown**, **ambiguous**, and **multiple companies** rather than guessing a single CIK.
- Fiscal-year extraction must handle explicit FY expressions and year ranges conservatively; do not infer a period from a vague date. Distinguish filing-year wording when the source cannot safely map it to FY.
- Parse only supported form types and SEC Item/section identifiers; keep unknowns explicit.
- Map XBRL concepts only through the existing frozen tag registry. Avoid matching arbitrary substrings as definitive metric identity.
- Validate CIK types and filter-safe values; no raw SQL/LanceDB predicate strings from user input.
- Handle Unicode normalization/case differences and overlapping company names without naive first-match behavior; provide deterministic ordering.
- Do not add fake numerical model confidence to deterministic rules. If a signal is certain/ambiguous, represent it as a reason/ambiguity state. Probabilistic calibration belongs to the later classifier work.
- Keep query understanding separate from **intent selection**, **route selection**, and **retrieval execution**.

Prefer small, additive refactors and backward-compatible adapters. Preserve existing public behavior unless a demonstrated extraction bug warrants a narrow change backed by tests. Avoid replacing the frozen Phase 3 router logic wholesale.

## Step 3 — Filter handoff design, but NO live wiring

Document and test a safe conversion from understood scope to a **typed proposed retrieval filter request** compatible with the already-existing production retriever:

```text
single unambiguous CIK + single explicit fiscal year -> both available
single unambiguous CIK, no year                 -> CIK available
no reliable CIK, explicit year                  -> year only if meaningful and supported
multiple/ambiguous CIKs or years                -> explicit ambiguous state; no guessed narrow filter
missing scope                                   -> unscoped/clarification decision deferred to Gate B
```

If production retrieval supports only scalar `(cik, fiscal_year)`, do not silently collapse multi-entity or comparative questions into one CIK. Do not invent a way to search multiple CIKs in the current API. Document whether fan-out/union or an explicit unsupported route is required in Gate B.

**Do not call LanceDB, alter `src/api/service.py`, switch routing in `/query`, enable CRAG, or implement an unscoped-scan latency fallback during this task.** The ~33-second bottleneck should remain an accurately reported **open Gate B issue**, not be concealed.

## Step 4 — Test plan

Add focused deterministic unit tests for at least:

- known company name and alias resolving to canonical CIK; CIK mention by number where supported;
- similar/overlapping company names and ambiguous aliases;
- two distinct companies in a comparative query (retain both);
- unknown company and nonexistent CIK (no fabrication);
- explicit `FY2020`, `fiscal 2020`, and year range, with no accidental year inference;
- filing date vs fiscal year ambiguity;
- recognized `10-K` versus unknown form;
- `Item 1A`, `Item 7`, missing section, without claiming the production index has section prefilter;
- known XBRL tag synonyms vs unmapped metric language;
- Unicode, punctuation, empty, very long input, conflicting mentions;
- deterministic result ordering, safe filter conversion, no SQL injection through raw query text;
- backward compatibility with the historical rules router and the six-intent frozen DEV contract.

For any discovered bug, capture a failing regression test before changing the logic. Keep tests portable using fixtures/mocks; do not load the 47+ GiB production table in unit tests. Do not modify frozen evaluation splits, source data, or past metrics.

## Step 5 — Verification

Run, using this checkout's existing environment:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api"
```

Also run the targeted router/query-understanding tests. If the previously reported Windows Application Control/pandas DLL failures recur, report exact test names and error categories. Do not falsely describe the suite as fully green. No protected TEST and no paid provider calls.

## Step 6 — Deliverables

- Typed, reusable query-understanding output and conservative extraction adapter using existing rules/helpers.
- Safe typed filter-handoff contract for future Gate B (no live call path changes).
- Portable unit tests, with precise coverage of ambiguity/multi-entity behavior.
- A short `project_plan/` document explaining actual source contracts, fields, edge cases, and Gate B integration touchpoints.
- Append a factual **Group 3 Task 3.1 (new workstream)** entry to `Progress.md` when verified; explicitly distinguish it from historical Phase 3 Task 3.1. Do not rewrite historical benchmarks.
- Final report with before/after files, sample parsed queries, tests, open issues, `git status --short`, `git diff --stat`, and explicit confirmation of **no FastAPI live routing changes**.

## Acceptance criteria

```text
[ ] Real code and data contracts audited before implementation
[ ] Reuses existing Phase 3 deterministic company/year/form/tag logic
[ ] Unambiguous CIK and fiscal-year extraction works on fixtures
[ ] Unknown/ambiguous/multi-entity scope is represented safely
[ ] Typed filter handoff prepared without changing live retrieval
[ ] No invented confidence probabilities or unsupported-intent claims
[ ] Existing frozen rules-router baseline/history unmodified
[ ] Targeted and portable tests pass; nonportable failures reported accurately
[ ] Group 2 production model/index/cache/security untouched
[ ] No FastAPI /query wiring or Gate B integration
[ ] No classifier training, CRAG, reranking, AWS, or paid API calls
[ ] Protected TEST stays 0/3
[ ] Old RAG-router worktree untouched
[ ] No commit/push or destructive cleanup performed
```

**STOP after Task 3.1. Do not begin Gate B or classifier training until separately requested.**

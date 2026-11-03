# Task 4.B7u2a — Bounded Dense Metadata Coverage Verification

## Role and authorization

You are Claude Code operating in `C:\Om\Codes\RAG`, the Production RAG repository. Implement this **local, read-only coverage audit** using the repository as it actually exists. The project owner authorizes inspection and, only if preflight succeeds, a bounded sequential enumeration of the **two scalar columns `cik` and `fiscal_year`** from the existing frozen LanceDB dense index. This is **not authorization** to query embedding vectors, read filing text, rebuild or mutate any index, change production routing, promote aliases, access protected TEST, contact paid/external services, commit/push, or deploy an API.

Before touching anything, inspect the most recent B7u2 report, B7u3a report, `GROUP3_B7U1_PRODUCT_CONTRACT.md`, B7u1a checkpoint manifest and Astra's B7u ADR/evaluation protocol. Verify actual file paths rather than assuming those named below exist. Follow the currently approved loopback-only product contract; preserve the default request boundary. Do not rewrite historical reports or frozen benchmarks.

## Background and exact problem

B7u2 produced offline `src/router/catalogue.py`, `scripts/build_group3_entity_catalogue.py`, `configs/group3_entity_catalogue_v1.json` (~10 MB), `results/group3_b7u2_catalogue_coverage.json`, and 23 unit tests. It preserves all 53 shared company-name mappings; its 31 curated legacy aliases remain **proposed**, not independently adjudicated, and may not be exposed to users. Its current `dense_membership` is `unverified` for all 10,757 XBRL-derived CIKs because the dense corpus was not enumerated. XBRL submissions span FY2004–2025; the frozen dense index was built for FY1993–2020, and the two populations must never be equated. Existing documentation reports approximately **10,487,096** vectors in a Qwen3-Embedding-0.6B, 1024-dimensional index, identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`, but treat this as a manifest assertion until verified by an authoritative live, read-only source.

**Goal:** establish a trustworthy, reproducible mapping of **observed indexed `(CIK, fiscal_year)` pairs**, distinguish coverage `present`/`absent`/`unverified` only where logically justified, and produce an auditable result without loading embeddings or narrative text. This does not establish that a 10-K exists, evidence is relevant, or an answer is possible.

## A. Preflight, safety and baseline (mandatory STOP gate)

1. Record branch, HEAD, `git status --short`, worktrees, index identity and all likely touched-file SHA-256 before any edit. Preserve the dirty tree (historically 69 tracked deletions plus other modifications/untracked files); never `git add`, `commit`, `push`, `reset`, `clean`, checkout/restore, or enter the `RAG-router` worktree.
2. Verify all **198/198** B7u1a checkpoint files and its manifest, and preserved B7u3/B7u3a backups; report if missing or nonmatching. Hash `.env.example`, `Progress.md`, B7s/B7t frozen manifests/results and index config before/after. Do not copy secret material into reports.
3. Read existing index config, LanceDB/retriever implementation, build manifests and coverage outputs. Locate real index storage and table, schema, metadata statistics, table/version identity, supported projection / `to_batches` or equivalent APIs. Confirm that `cik` and `fiscal_year` physically exist and determine their value types. **Read-only connection is required**; no table creation, compaction, optimize, vacuum, deletion or migration.
4. Run `python scripts/dev.py doctor` and an appropriate existing targeted suite using offline flags (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`, no pytest cache writes). Baseline expectation from B7u2: 38 existing failing test IDs in `tests/test_b7t_proposal_policy.py`; portable reported 5,340 passed and 1 skipped outside that set. Re-establish the actual baseline and retain failing IDs. Do not mark xfail/skip, weaken expectations, or call the suite all-green.
5. **STOP** and report a proposed plan without scanning if the storage location, immutable identity, schema, projection ability, row-count authority, or safe read-only handling cannot be established.

## B. Inspect cheap metadata first, then publish a bounded read plan

Prefer an existing complete and reproducible `(CIK,FY)` inventory if it already exists, but verify snapshot identity, provenance, full-row accounting and hash before relying on it. Never treat XBRL submissions as a substitute.

Before enumerating, write `project_plan/GROUP3_B7U2A_DENSE_METADATA_READ_PLAN.md` containing:

- Indexed table location and exact table/version/snapshot identity; current row-count source and whether it is exact or estimated.
- Evidence that the planned API projects **only** `cik` and `fiscal_year` at storage/scanner level (not reading full rows then dropping columns in Python). Include the exact intended API and a tiny verification probe; if projection cannot be proven, STOP.
- Maximum batch size **25,000 rows** (start with <= 2,000), sequential single-worker streaming; only one batch in memory, and compact aggregate keys. No `to_pandas()` or unbounded `to_list()`/`to_arrow()` on the full table, no vector columns, no raw filing content. Do not instantiate a retrieval encoder/model or issue nearest-neighbor queries.
- Default process RSS ceiling **1.5 GiB incremental above a measured pre-enumeration baseline** and absolute process RSS ceiling **3 GiB**, whichever triggers first; stop before either ceiling. If reliable RSS measurement is unavailable, STOP or choose a more conservative test-only path. Reserve memory for other machine use; don't use CUDA.
- Incremental scan-time ceiling **45 minutes** (hard abort), with a progress update/measurement at least every 100,000 rows and a periodic wall-clock check each batch. Estimate projection I/O as `(row count × encoded field widths)` plus Arrow/fragment overhead; explicitly note that compressed disk I/O may differ. Do not make guarantees about completion time.
- Cancel/interruption behavior: on timeout, resource overrun, corruption, changed snapshot or user interruption, write a **partial** audit artifact clearly marked `complete=false`; never assert absence from partial data; avoid persisting raw row-level PII or filing text.
- Counts and validation: exact scanned rows, null/malformed CIKs and years, bool/non-integral/negative CIK, FY out-of-contract labels, distinct CIKs, distinct `(CIK,FY)` pairs, per-year counts, duplicates, any recognized metadata inconsistencies. Preserve irregular rows in aggregate counts rather than silently dropping them.
- How catalogue input/version/checksums are pinned, how results will be reconstructed deterministically, which outputs are produced, and explicit end-to-end stop gates.

The owner **has already authorized a bounded metadata-only read within these constraints**; do not ask again if all checks pass. If an important limit is exceeded or a full scan would be unbounded, stop and report partial results.

## C. Implement a reproducible offline enumerator

Implement `scripts/verify_group3_dense_metadata_coverage.py` (or a clearly justified equivalent), plus focused pure helpers under `src/eval/` if necessary. Prefer standard library + existing LanceDB/Arrow dependencies. Keep the module offline; tests must prove it is not imported by `src/api`, live router/understanding, service, or dependencies.

1. Start with a <= 2,000-row read using the precise projected columns; confirm type coercion is not silently changing CIK/FY. Then increase to at most 25,000 rows per batch only after observing RSS and latency. Avoid materializing all 10.5 million tuples: stream rows into an aggregate count dictionary of `(int CIK, int FY)` and per-CIK metadata. Measure its memory usage; if cardinality is unexpectedly high, STOP or use bounded spill files in the **new outputs directory only**, with checksums and explicit deletion rules; never modify index storage.
2. Use a consistent table snapshot. Detect table/version changes during the scan if the API supports it, record limitations if not. Enumerate every row exactly once; define how overlapping/missing fragment or pagination risks are excluded. A count query before and after is helpful but **count equality alone is not sufficient proof of no skipped/duplicated rows**; use scanner semantics and partition/fragment accounting where available.
3. For each batch, validate and accumulate scalar metadata. Do not infer that every indexed row has proper 10-K provenance unless independently verifiable. Distinguish `observed_rows` from valid pair rows and unexpected metadata. Reject invalid values from coverage conclusions while accounting for them.
4. Write versioned, deterministic outputs with atomic temp-file replace **only in allowed new report/result locations**. Suggested: `results/group3_b7u2a_dense_metadata_coverage.json` for metrics and provenance, `configs/group3_dense_coverage_inventory_v1.json` for sorted `(CIK,FY)` counts. Attach output checksums in the report and record the catalogue snapshot ID and index identity. Avoid embedding secrets or large row-level metadata.
5. Derive coverage flags carefully:
   - `present` only for a pair actually observed in the scanned index (and clearly bound to the snapshot).
   - `absent` only for a pair missing from a **verified complete** enumeration of the relevant frozen snapshot. Absence applies to indexed `(CIK,FY)` rows, not proof that an SEC filing does not exist.
   - `unverified` for anything omitted, partial/incomplete, outside tested snapshot, malformed, or a source whose inventory completeness cannot be justified.
   - Distinguish CIK-level `present` from `(CIK,FY)` `present`; never infer all years from one CIK hit.
   - Do not change `configs/group3_entity_catalogue_v1.json` or `src/router/catalogue.py` unless separate scope approval exists. **Produce a proposed offline join/diff**, not live integration.
6. Compare observed index CIKs and years against the XBRL-derived catalogue in aggregate: intersection, dense-only CIK count, XBRL-only CIK count, indexed FY range and per-year distribution. Treat dense-only registrants as **unidentified**, not automatically named; do not invent name/alias/CIK labels.

## D. Tests and adversarial verification

Create `tests/test_b7u2a_dense_metadata_coverage.py` using synthetic in-memory/mock projected batches only; do not require the 10.5M-row index to run unit tests. Include at least:

- Correct small complete inventory with exact per-pair and per-CIK counts; empty index behavior.
- Duplicates counted as rows, without double-counting distinct membership.
- Partial scan, interrupted scan, wrong totals, changing version, bad snapshot identity: `complete=false`, no `absent` in outputs.
- Null/float/string/NaN/bool/negative CIK and FY, invalid year, type checks (prevent bool-as-int), and malformed batches; count anomalies explicitly.
- Dense-only CIK and XBRL-only CIK comparisons; CIK present in one year must not imply presence in another.
- Projection enforcement: fake scanner records requested columns; attempts to request embedding/text columns fail; no full-table materialization.
- Batch ceiling, memory abort, elapsed-time abort, safe partial result, output checksum determinism/atomicity, repeatability, no API import/integration.
- No mutation of frozen index/config, legacy aliases, B7s/B7t artifacts; negative tests that a partial inventory cannot overwrite a previously complete one without explicit versioning.

Prefer rigorous property/fixture tests over inflating case counts. Keep existing test modules unchanged unless a specific, documented compatibility issue requires narrow permission; no blanket test relaxations.

## E. Completeness and acceptance gates

Classify these outcomes explicitly:

**GO — complete inventory (offline only)** if all are true: verified projected two-column read, stable documented index identity/snapshot, every row accounted for (with anomalies disclosed), reliable scan completeness, no ceiling violation, deterministic hashed outputs, no changes to protected/live code, tests pass relative to the known baseline. State exact row totals and distinct counts; never quietly equate the index with the XBRL population.

**CONDITIONAL GO — partial verified presence only** if some metadata was safely read but completeness cannot be established: mark `complete=false`; observed verified pairs may be labelled observed/present for that snapshot, **no missing pairs or companies may be called absent**; produce a continuation proposal without scanning further unsafely.

**NO GO** if unbounded reads, hidden full-row scans, index writes, memory/time breaches without a clean stop, incorrect CIK/FY assignments, unreproducible identity, loss of audit data, frozen artifact changes, any new regression failures, or unsafe integration occur.

Run doctor, focused catalogue + B7u3a boundary tests, new tests, and the portable suite. Report **all 38 pre-existing B7t failures unchanged by test ID**, or explain differences precisely. Tests failing because environment differs must be reported, never ignored. Check that protected TEST remains unopened (0/3), no external calls, model loads, installs, data downloads, index writes or Git writes occurred.

## F. Deliverables and final response

Produce:

- `project_plan/GROUP3_B7U2A_DENSE_METADATA_READ_PLAN.md` (written before full enumeration).
- `scripts/verify_group3_dense_metadata_coverage.py` and `tests/test_b7u2a_dense_metadata_coverage.py`.
- `results/group3_b7u2a_dense_metadata_coverage.json` and, if safely derivable, `configs/group3_dense_coverage_inventory_v1.json` (or equivalent documented files).
- `project_plan/GROUP3_B7U2A_DENSE_METADATA_VERIFICATION_REPORT.md` with input identity, scanner implementation, exact projection proof, resources/time, completeness evidence, anomalies, coverage counts, hashes, tests, changed-file inventory, status and explicit stop/rollback guidance.
- A **proposed** B7u4 integration contract identifying what new catalogue UX can and cannot claim, without changing the live catalogue, `ContractEngine`, UI, cache identity or route.

In the closing report use headings: **Preflight and baseline; Read plan and actual resource use; Completeness and anomalies; Coverage comparison; Tests and regressions; Hash and Git integrity; Limitations; Verdict; Next approval**. If only a partial run is possible, give the exact stage and reason without pretending the full enumeration completed. Do not append to `Progress.md` unless separately allowed; provide an entry ready to paste.

### Non-negotiable prohibitions

No paid or live-model API calls; no AWS/external network; no dependency/model/data downloads; no protected TEST (0/3); no indexing, embedding, rebuilding, altering, compacting or writing LanceDB/SQL/DuckDB; no unscoped retrieval or vector search; no source/PII leak; no alias promotion; no API/UI/routing/generation/cache integration; no commit/stage/push or destructive Git operations. Treat external docs/old reports as clues, not authority over current source and observed measurements. Stop rather than relaxing a safety or completeness gate.

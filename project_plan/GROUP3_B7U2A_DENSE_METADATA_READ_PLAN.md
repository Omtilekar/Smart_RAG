# Group 3 Task 4.B7u2a — Dense metadata read plan (written before enumeration)

Read-only, local, two scalar columns only. Authorized by the B7u2a prompt; no vectors, text, model, network or index write.

## Target and identity
- Table: `artifacts/indexes_full/754d9c898772c332/ba99e2f7861c48bc/qwen3-embedding-0.6b_97b0c614/chunks.lance` (LanceDB 0.37.1, pyarrow 25.0.1; `pylance` is **not installed** and nothing is installed).
- Frozen identity (`configs/phase_4_4_full_corpus_vector_index.json`): `index_identity_hash` `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`; recomputed by `load_production_contract`-equivalent hashing in the script.
- Probed (preflight, metadata only): table version **56**, `count_rows()` = **10,487,096** (exact, from the Lance manifest), 54 fragments (min 3,299 / max 200,484 rows), 24 columns, `cik` int64, `fiscal_year` int32, two BTree scalar indexes. Manifest `vector_count` (summary JSON) also 10,487,096.
- Snapshot fingerprint: sha256 over sorted `(relative path, size)` of every file under `chunks.lance` (data, `_versions`, `_transactions`, `_indices`), taken before and after the scan, plus table version before/after via a freshly opened handle. mtimes are recorded in the preflight hash snapshot but not used for identity.
- No existing complete `(CIK, FY)` inventory exists; XBRL submissions are not a substitute.

## Projection proof and API
- API: `table.search().select(["cik","fiscal_year"]).with_row_address().fragment_ids([fid]).to_batches(batch_size)` — a plain (non-vector) scanner query, one fragment at a time, sequential, single worker.
- Proof: `explain_plan()` on the same query returns `LanceRead … projection=[cik, fiscal_year] … num_fragments=54`, i.e. projection at the scanner, not in Python. The script re-asserts this string before scanning and **stops** if it differs. A hard allow-list (`cik`, `fiscal_year`) in code rejects any other column (`vector`, `text`, …) before a query is built.
- Tiny probe: first batch of 2,000 rows returned exactly `[cik, fiscal_year]` (int64/int32), ~5 ms, process RSS +5 MB.

## Bounds
- Batch size: 2,000 for the first batch of the run, then 25,000 maximum (hard-coded ceiling; larger values raise). One batch in memory; per-batch `numpy.unique` → merge into `{(cik, fy): rows}`.
- Aggregate memory: one dict entry per distinct pair (expected 10^5 order). A cardinality guard aborts at 5,000,000 pairs; no spill files.
- RSS: measured (psutil) before enumeration; abort at baseline + 1.5 GiB or 3 GiB absolute, checked every batch. No CUDA, no model.
- Time: hard abort at 45 min, checked each batch; progress line every ≥100,000 rows. Estimated projection volume ≈ 10.49M × (8 + 4 + 8 row-address) bytes ≈ 210 MB decoded plus Arrow/fragment overhead; compressed disk I/O may differ; no completion-time guarantee.
- Interruption/timeout/ceiling/version change/corruption: write a **partial** artifact (`complete=false`, no inventory of absence, no `absent` states) to `*.partial.json` and never overwrite an existing complete output.

## Completeness evidence (count equality alone is insufficient)
1. Table version identical before, after, and on a fresh handle; file fingerprint identical before/after.
2. Fragment ids `0..N-1` with `N = stats().fragment_stats.num_fragments`; every fragment must return rows; each row's `_rowaddr >> 32` must equal the requested fragment id; within a fragment the low 32 bits must be exactly `0,1,2,…` contiguous (no skipped/duplicated/deleted rows).
3. Σ rows over fragments == `count_rows()` before == after == manifest `vector_count`.
4. If any check fails, the run is `complete=false`.

## Validation and counting
Per row: null cik/fy, negative or zero cik, cik > 10 digits, fy outside the contract window 1993–2020 are **counted as anomalies, kept in aggregate counters, and excluded from the coverage inventory**. Type checks are on the Arrow physical type (must be int64/int32), so bool/float/string cannot be coerced silently; a wrong type aborts. Reported: scanned rows, valid pair rows, anomaly counts, distinct CIKs, distinct pairs, per-year rows and CIKs, pairs with duplicates, per-fragment counts.

## Outputs (new files only; atomic temp+replace)
`results/group3_b7u2a_dense_metadata_coverage.json` (metrics, provenance, checksums, comparison), `configs/group3_dense_coverage_inventory_v1.json` (sorted `[cik, fy, rows]` + header), `results/group3_b7u2a_proposed_catalogue_dense_join.json` (offline diff only, not integrated). Catalogue pinned by its stored checksum `584981f3…` / file sha256 recorded in the report; it and `src/router/catalogue.py` are not modified.

## Stop gates
Projection proof fails · version/fingerprint changes · RSS or time ceiling · pair cardinality guard · fragment/rowaddr/contiguity mismatch · type mismatch · any index write attempted → partial artifact and NO GO/CONDITIONAL GO as appropriate. Dense-only CIKs stay unidentified (no names invented).

## Addendum A (before the full run) — scan method revised after probing
Probing showed that in LanceDB 0.37.1 `LanceQueryBuilder.fragment_ids([...])` is **silently ignored** for a plain scan (a "fragment 5" query returned all 10,487,096 rows) and `with_row_address()` alone does not return `_rowaddr`. Consequently the per-fragment loop above is replaced by:
- **One** sequential single-worker pass: `table.search().select(["cik","fiscal_year","_rowaddr"]).to_batches(25000)`; plan proof requires `projection=[cik, fiscal_year]` and `row_addr=true`. `_rowaddr` is Lance address metadata, not a data column; the allow-list still forbids any other column.
- Completeness gate 2 becomes: row addresses must run `(fragment, 0), (fragment, 1), …` with strictly increasing fragments across the whole stream (checked inside and across batches); the set of fragments observed must equal `num_fragments` from table stats (54); Σ rows == `count_rows()` before == after == manifest.
- The ≤2,000-row batch is a separate probe read (validated, not aggregated) taken immediately before the pass, with RSS observed; the pass then uses 25,000.
- Disclosure: while diagnosing the above, two **unguarded** full-table two-column projected scans (`cik`, `fiscal_year`, `_rowaddr`; no vectors/text) were executed in a diagnostic one-off, outside the script. They read no excluded columns and wrote nothing; they are recorded in the report rather than counted as the audited run.

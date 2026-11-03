# Group 3 Task 4.B7u2a — Dense metadata coverage verification report

**Verdict: GO — complete inventory (offline only).** Nothing is integrated; the live catalogue, `ContractEngine`, UI, cache identity and routes are unchanged.

## Input identity
- Index: `artifacts/indexes_full/754d9c898772c332/ba99e2f7861c48bc/qwen3-embedding-0.6b_97b0c614/chunks.lance`, table `chunks`, LanceDB 0.37.1, **table version 56** before, after and on fresh handles. `index_identity_hash` `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501` recomputed and matched config and summary.
- Row count: `count_rows()` = **10,487,096** before and after = manifest `vector_count` (exact, from the Lance manifest, not an estimate). 54 fragments (3,299–200,484 rows).
- File fingerprint of `chunks.lance` (sorted path+size): `e039a9ab80e7f5a4f8170f535c8c670c874b71a53031dc6d735ea4e671fff538`, identical before/after. A separate tree hash of all of `artifacts/indexes_full` (path, size, mtime; 172 files) was identical before and after the whole task.
- No pre-existing complete `(CIK, FY)` inventory existed, and XBRL submissions were not used as a substitute.

## Scanner implementation and projection proof
- `scripts/verify_group3_dense_metadata_coverage.py` + pure helpers `src/eval/dense_metadata_coverage.py`. One sequential, single-worker pass: `table.search().select(["cik","fiscal_year","_rowaddr"]).to_batches(25000)`, preceded by one 2,000-row probe batch.
- Proof at scanner level: `explain_plan()` → `LanceRead … projection=[cik, fiscal_year] … num_fragments=54 … row_addr=true`. The script stops if that string differs. A code allow-list rejects any other column (`vector`, `text`, …); tests assert the script contains no write/materialization calls (`.add`, `.optimize`, `.to_pandas`, `.to_arrow`, `.to_list`, …). `_rowaddr` is Lance address metadata, not a data column.
- **Deviation from the plan (documented in its Addendum A):** `fragment_ids([...])` is silently ignored by LanceDB 0.37 plain scans (a "fragment 5" query returned all 10,487,096 rows), so the per-fragment loop was replaced by a single pass with address-continuity accounting. `pylance` is not installed and nothing was installed.
- **Disclosure:** while diagnosing this, two unguarded full-table projected scans (`cik`, `fiscal_year`, `_rowaddr`; no vectors/text; nothing written) ran in a one-off diagnostic outside the script, before the plan addendum. They are not the audited run.

## Resources and time
Audited run: **6.5 s**, baseline RSS 136.5 MB, **peak RSS increment 44.4 MB** (limits: +1.5 GiB / 3 GiB absolute, 45 min). No CUDA, no model, no network. Progress every ≥100,000 rows. Estimated projection volume ≈ 10.49M × 20 B ≈ 210 MB decoded; compressed disk I/O may differ.

## Completeness evidence (count equality was not the only proof)
Table version, file fingerprint and count identical before/after · row addresses ran `(fragment,0),(fragment,1),…` with strictly increasing fragments for all 10,487,096 rows (no skipped, duplicated or out-of-order rows) · 54 fragments observed = 54 in table stats · Σ rows = count_rows = manifest. A second, independent re-run reproduced the same `pairs_sha256`.

## Anomalies
Null `cik`/`fiscal_year`: 0 · non-positive/oversized CIK: 0 · FY outside 1993–2020: 0 · rows excluded: 0 · physical types int64/int32 as required. (Irregular rows would have been counted, not dropped; none occurred.)

## Coverage counts
- 10,487,096 rows → **25,785 distinct CIKs**, **90,239 distinct (CIK, FY) pairs**, FY **1993–2020**; 90,218 pairs have more than one row (chunks), 21 have exactly one. Per-year rows/CIKs are in the results file (e.g. FY1993 1,300 CIKs; FY2000 9,381; FY2019 1,337; FY2020 1,371).
- Dense vs XBRL-derived catalogue (10,757 CIKs; XBRL FY2004–2025): intersection **6,871**; **dense-only 18,914 CIKs — unidentified** (no names, aliases or labels invented); XBRL-only **3,886** (of which 1,942 have only FY>2020 XBRL filings, 1,944 have XBRL FY≤2020 but no indexed chunk). Of the 6,871 shared CIKs, 4,692 have at least one indexed FY overlapping their XBRL years.
- All 30 CIKs behind the 31 legacy aliases are dense-present at the CIK level. That says nothing about any specific FY, and the 31 aliases remain `proposed`, not independently adjudicated.
- Meaning: "absent" = no indexed chunk for that `(CIK, FY)` in version 56. It is not proof that no SEC filing exists, that a 10-K was indexed correctly, that evidence is relevant, or that an answer is possible.

## Outputs and hashes
| file | sha256 |
|---|---|
| `configs/group3_dense_coverage_inventory_v1.json` (3.7 MB, `pairs_sha256` `0f98ae04…8282992`) | `cbc0549c91c63274518071a0aae970156c6d14d81f3babdcb951fea95c3a74e1` |
| `results/group3_b7u2a_proposed_catalogue_dense_join.json` | `34ced4f324ac2c6d35dd765c7e45b9d05a96660f74512ebb4aab7d4a80cac93b` |
| `results/group3_b7u2a_dense_metadata_coverage.json` | recorded by its own file; contains the two hashes above |
| catalogue pinned: `configs/group3_entity_catalogue_v1.json` | file `35650d11b866119525292555d3eb74001f513499390281274df22aed1ddbbb64`, checksum `584981f36f69…5979d6` (unchanged) |

Writes are atomic (temp + replace) and only to these new files. A partial result is written only to `*.partial.json` and can never replace a complete one; a different complete inventory needs explicit versioning (tested).

## Tests and regressions
- `scripts/dev.py doctor`: all required checks PASS (offline flags, no pytest cache).
- New `tests/test_b7u2a_dense_metadata_coverage.py`: **46 passed** (synthetic fake sources only).
- Baseline before the new tests (full suite): 38 failed / 5,370 passed / 1 skipped. Final: **38 failed / 5,415 passed / 2 skipped**. The 38 failures are the **same 38 test IDs, unchanged**, all in `tests/test_b7t_proposal_policy.py` (pre-existing; not xfailed or weakened; the suite is not all-green). Outside that file: 5,385 passed, 0 failed.
- The extra skip is environmental: `tests/test_ollama_provider.py:182` skips when the local Ollama server returns HTTP 500 for `gpt-oss:20b`; it was not skipped in the baseline run. Unrelated to this task. The other skip is the opt-in live OpenRouter test.
- B7u2 catalogue (23) and B5 alias tests (65) still pass.

## Hash and Git integrity
Preflight: branch `main`, HEAD `62e23fb`, dirty tree preserved (304 status lines; `RAG-router` worktree untouched, still listed prunable). B7u1a checkpoint 198/198 snapshot files verified, 0 missing/mismatched; 4 live files differ from the checkpoint as expected after B7u3 (`src/api/app.py`, `src/api/static/app.js`, `GROUP3_B7U1_PRODUCT_CONTRACT.md`, `task_4.B7u3_…md`). B7u3/B7u3a pre-edit backups present (8 files each). Before/after hashes of `.env.example`, `Progress.md`, B7s/B7t manifests and results, backups, legacy alias registry and seeds, index config/summary, `src/router/catalogue.py`, `aliases.py`, `src/api/dependencies.py`, `service.py` and the index tree: **all identical**. No add/commit/push/reset/clean/checkout/restore. Protected TEST untouched (0/3); no external calls, installs, downloads, model loads, index writes or Git writes.

## Changed-file inventory (all new, untracked)
`src/eval/dense_metadata_coverage.py`, `scripts/verify_group3_dense_metadata_coverage.py`, `tests/test_b7u2a_dense_metadata_coverage.py`, `project_plan/GROUP3_B7U2A_DENSE_METADATA_READ_PLAN.md`, this report, `configs/group3_dense_coverage_inventory_v1.json`, `results/group3_b7u2a_dense_metadata_coverage.json`, `results/group3_b7u2a_proposed_catalogue_dense_join.json`. No existing file was modified.

## Limitations
Observed-index coverage only, bound to table version 56; any index change invalidates it (rerun and version the inventory). Fiscal-year labels are as stored in the index (FY window 1993–2020), not re-derived from filings. Dense-only CIKs have no names. The B7u2 report called for in preflight does not exist as a markdown file (B7u2 produced JSON/config outputs only), so its JSON was used.

## Proposed B7u4 integration contract (not implemented)
A catalogue UX **may** say: "indexed chunks exist for CIK X in FY Y (index v56)", "no indexed chunks found for CIK X in FY Y (index v56, complete inventory)", "CIK X is in the SEC XBRL list / has XBRL facts" as three independent statements, and show candidates for shared names with all CIKs. It **may not** say a company/filing "does not exist", that an XBRL-only company is absent from the corpus beyond "no indexed chunks", that a dense-only CIK is a particular company, that FY presence for one year implies another, or surface any of the 31 legacy aliases before independent adjudication (≥2 reviewers). Required wiring if later approved: catalogue + inventory identity (checksum, index identity, table version) in plans/cache semantics; inventory stale-check against table version at startup (fail closed to "unverified"); executors/validators remain authoritative; manual verified-CIK entry as the fallback.

## Stop / rollback
Delete the three new output files and ignore the inventory to roll back; nothing live depends on them. If the table version or fingerprint changes, treat the inventory as stale (`unverified`). Rerun with explicit versioning (`allow_replace_complete`) rather than overwriting.

## Next approval
B7u4 integration planning against this inventory, and independent adjudication of aliases. Neither is started.

## Paste-ready `Progress.md` entry (not appended)
> **Task 4.B7u2a — Bounded dense metadata coverage (GO, offline).** Read-only projected scan of `cik`/`fiscal_year` (+`_rowaddr`) over table `chunks` v56 (identity 158e6b06…): 10,487,096 rows, 54 fragments, address-contiguity verified, 0 anomalies, 25,785 CIKs, 90,239 (CIK,FY) pairs, FY1993–2020; 6.5 s, +44 MB RSS. 6,871 CIKs shared with the XBRL catalogue, 18,914 dense-only (unidentified), 3,886 XBRL-only. Outputs: `configs/group3_dense_coverage_inventory_v1.json`, `results/group3_b7u2a_*`. No integration; aliases still unadjudicated.

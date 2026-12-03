# Task 5.1u summary

## CONDITIONAL — STARTUP OR EXECUTION BLOCKED

The LanceDB filesystem startup incompatibility is repaired. The exact existing production root now passes through a verified no-op instead of calling `os.mkdir`, the production table opens pinned to its current read-only version, and all startup/security gates passed. The one authorized benchmark attempt then failed during embedding-stack import before any question execution.

### Outcome

- Git started and ended on `main` at `11513fea1576cf7111321e7fb712776f67d2bdcd`; staged entries remained zero. The 111 historical tracked deletions and unrelated dirty files were preserved. One previously tracked file, `src/index/lancedb_index_full.py`, was modified by this task; the other task files were already untracked.
- Filesystem root cause: LanceDB 0.37.1 unconditionally called `Path.mkdir(parents=True, exist_ok=True)` on the existing production database root. The Python audit hook rejected the resulting `os.mkdir` event before Windows could return the normal no-op result.
- Repair: intercept only `LanceDBConnection.__init__` in an explicitly approved local-startup stack, require the exact pre-approved existing real directory, `parents=True`, `exist_ok=True`, and no symlink/reparse component, then return without a filesystem operation. All other `Path.mkdir` calls retain their original behavior and are denied by the production-root audit hook.
- Read-only table: the local benchmark opens the latest table version and immediately reopens it pinned to that version. A pinned-table mutation failed in the temporary integration test.
- Tests: 39 focused tests passed; 375 related tests passed in 15.16 seconds with one existing Starlette/httpx deprecation warning. No failures or skips.
- Production startup: passed under the repaired filesystem and network boundaries. Fresh observed row count: 10,487,096. Schema, scalar-index metadata, chunk identity, frozen index identity, and source-evidence integrity passed.
- Receipt: run `992a70f4-ca76-4bf6-a603-059c94bc010e`, authorization `task-5.1u-lancedb-readonly-one-attempt`, terminal state `FAILED`. Its three immutable state events are `CREATED`, `RUNNING`, `FAILED`. No second receipt or retry was created.
- Executions: Tier B 0/50; Tier C 0/70; quarantined 0/80. Recall, MRR, evidence coverage, contract correctness, error denominators, and latency were not measured. No result JSONL or scorecard was fabricated.
- Runtime failure: `ImportError` while loading the embedding stack, ending at scikit-learn’s `_target_encoder.py` import chain. The runner deliberately recorded exception type and frames without potentially sensitive exception text. The failure happened before any retrieval or contract question was issued.
- Production-store integrity: preflight, run-before, and run-after metadata inventories have the same SHA-256, `111c2ca944eead78056b3fa06a830a3bf8c9bf1d2550c8d819834f0911046d4a`. This attests the same enumerated paths, sizes, and modification times; it is not a full byte hash of the 10.5-million-vector store.
- Protected TEST content was not opened. Generation, judge, cloud, and provider calls were zero. No production LanceDB or DuckDB write was observed.

### Frozen identities

- Parent dataset: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- Parent registry: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- Eligible IDs: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`
- Freeze: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- Scoring: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- Production index: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`

The next task should reproduce and repair the embedding-stack `ImportError` using synthetic/model-startup checks, then require a complete model load in preflight before any future receipt may be consumed. This task’s authorization is consumed and must not be reused.

Remaining limits: the Python audit hook is not an OS sandbox for malicious native code; metadata inventory is not byte-for-byte attestation; a path could theoretically change after validation; and native retrieval calls still cannot be forcibly terminated.

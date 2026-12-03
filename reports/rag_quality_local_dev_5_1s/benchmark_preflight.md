# Benchmark preflight

LOCAL DEV — AUTOMATED SILVER / CONTRACT EVALUATION

Date: 2026-11-23 (America/New_York).

Branch: main; HEAD: 11513fea1576cf7111321e7fb712776f67d2bdcd. No staged files. Full initial status, owner-modified file hashes, historical deletions, and untracked paths are recorded in preflight_state.json. All pre-existing tracked file bytes and dataset/freeze artifacts remain unchanged. No deleted prompt was restored.

The read-only finalizer returned verified=true for the pinned freeze. 200 source rows: 120 eligible (50 B, 70 C), 80 quarantined. All evidence sources revalidated without executing held-out questions. No exact-fact promotion.

## Pinned identities

- parent_dataset_digest_sha256: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- parent_registry_digest_sha256: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- freeze_subset_digest_sha256: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- scoring_specification_sha256: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- production_index_identity_sha256: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`
- eligible_question_ids_digest_sha256: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`

The pins come from the separately identified Task 5.1q final summary and Task 5.1r preflight/unsigned payload, not from a self-approved current manifest. Freeze-file SHA-256 and rule-file hashes match those earlier records. This establishes local consistency, not independent authentication.

## Runtime and access

```json
{
  "python": "3.11.9",
  "platform": "Windows-10-10.0.26300-SP0",
  "physical_cores": 16,
  "logical_cpus": 32,
  "ram_bytes": 33342455808,
  "gpu": "NVIDIA GeForce RTX 5060 Laptop GPU, 8151 MiB, 610.74",
  "cuda_available": true,
  "packages": {
    "torch": "2.13.0+cu130",
    "lancedb": "0.37.1",
    "duckdb": "1.5.5",
    "sentence-transformers": "6.0.0",
    "transformers": "5.16.1",
    "pyarrow": "25.0.1"
  },
  "device_setting": "auto",
  "retrieval": {
    "retriever_kind": "production_exact_cosine",
    "embedding_model": "Qwen/Qwen3-Embedding-0.6B",
    "embedding_model_revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
    "embedding_dimension": 1024,
    "distance_metric": "cosine",
    "search_mode": "exact",
    "table_name": "chunks",
    "index_identity_hash": "158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501",
    "chunk_config_hash": "ba99e2f7861c48bc66b1c3078341fa2305f9d3888df9a4d0ce03b91b58e32b06",
    "chunk_schema_version": 2
  },
  "network": "disabled; embedding cache only",
  "max_per_question_seconds": 120,
  "max_total_seconds": 7200,
  "max_questions": 120,
  "max_backend_calls": 50,
  "concurrency": 1,
  "retries": 0
}
```

Production table validation passed using schema, scalar-index metadata, count, and a one-row metadata peek; no vector retrieval or diagnostic query was issued. LanceDB uses its existing read-only call path, not an OS-enforced read-only connection. Python writes into production roots are denied; store file size/mtime inventories will be compared after execution. DuckDB connections explicitly use read_only=True. Native-library write prevention is a call-path property; the Python audit hook cannot intercept arbitrary native I/O.

Protected TEST remains closed. The fixed candidate path uses the existing path/classification/hash/pool loader gate. Only TEST identity from its split manifest is read. No generation or judge is needed; only the cached Qwen embedding model is loaded. Network connections are denied. Output is fixed to this report directory; links/junctions and overwrite/replay are refused.

The bounded core preserves 120-second question and 7200-second loop limits, sequential issuance, 50 retrieval calls, zero retries, 50 MiB output cap, 28 GiB RSS and 7.5 GiB allocated GPU limits. Setup timing is separate. Cancellation/timeouts stop issuance; an in-flight native call may finish and is not forcibly terminated.

Command authorized once:

`.venv/Scripts/python.exe scripts/run_5_1s_local_dev.py --mode local-dev-scored --acknowledge-local-dev-silver-evaluation`

## Observed execution outcome

The attempt passed dataset/identity validation and consumed its receipt, then failed during LanceDB import because the network hook blocked Windows asyncio socketpair initialization. No question ran. The postrun production-store inventory comparison was not reached. See task_summary.md and execution_log.txt.

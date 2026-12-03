# Benchmark preflight

## Git and workspace

- Branch/HEAD: `main` / `11513fea1576cf7111321e7fb712776f67d2bdcd`
- Staged paths: 0
- Initial tracked modifications: 12; historical tracked deletions: 111
- Ending tracked modifications: 13 because this task changed `src/index/lancedb_index_full.py`; historical deletions remain 111
- Unrelated dirty and untracked files were preserved. No restore, stage, commit, reset, rebase, push, tag, or deployment occurred.

## Dataset and identities

The deterministic finalizer revalidated all 200 candidate rows and source records. Scope remained exactly 120 eligible (50 Tier B narrative, 70 Tier C contract) and 80 quarantined. No exact-fact row was promoted.

- Parent dataset: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- Parent registry: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- Eligible IDs: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`
- Freeze: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- Scoring: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- Index: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`

## Runtime and store

- Python 3.11.9; Windows 10.0.26300
- torch 2.13.0+cu130; LanceDB 0.37.1; DuckDB 1.5.5; sentence-transformers 6.0.0
- Production row count: 10,487,096
- Initial RSS: 1,843,146,752 bytes in the non-consuming preflight; GPU allocation 0
- Sequential execution, maximum 120 questions, 50 retrieval calls, zero retries, 120 seconds/question, 7,200-second bounded loop, 50 MiB output limit
- Native query timeouts stop further issuance but cannot forcibly terminate an in-flight native call

The non-consuming command completed successfully:

```text
.venv/Scripts/python.exe scripts/run_5_1t_local_dev.py --mode local-dev-scored --acknowledge-local-dev-silver-evaluation --preflight-only
```

It persisted `verified_preflight.json` and `preflight_store_inventory.json`. No receipt existed at that point.

## Authorization and isolation

The explicit `--new-run` invocation created one UUID receipt bound to the task authorization and all frozen claims. The old Task 5.1s receipt remained SHA-256 `032b16e91a53a66b7fa962987a4ca5acd4be08bd4940457404b10c3f82662f00`. Formal Ed25519 code and signed CLI hashes matched their historical pins.

Protected TEST content was not opened. The local runner had no generation or judge path, offline model flags were set, and external/unauthorized network operations remained denied.

The preflight gap was model initialization: it verified the index and dependencies but did not fully import/load the embedding stack. The single attempt exposed an `ImportError` before any question execution. Future authorization must require complete model startup before receipt creation.

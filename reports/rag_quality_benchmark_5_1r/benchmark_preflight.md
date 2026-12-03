# Benchmark preflight

Preflight recorded at `2026-11-05T13:11:02-05:00`. Authorization failed, so all runtime checks remained metadata-only or synthetic and no benchmark was started.

## Git and checkpoint

| Check | Result |
|---|---|
| Branch / HEAD | `main` / `11513fea1576cf7111321e7fb712776f67d2bdcd` |
| HEAD tree | `88abbc2de439102a7f6174f1d744bd770dd5664a` |
| Task 5.1k identity | Matches its recorded commit and tree |
| Staged entries | 0 |
| Pre-existing modified tracked paths | 11 |
| Pre-existing tracked deletions | 111 |
| Untracked evaluation files at preflight | 86 |
| Historical prompt deletions | Preserved; not restored or modified |

The 5.1k checkpoint remains only locally verified; its own provenance report says independent authentication is pending. No stage, commit, reset, checkout, rebase, tag, push, or deployment occurred.

## Frozen data and scoring

The read-only finalizer recomputed the 200-row parent evidence and returned `verified: true` for the freeze manifest.

| Artifact | Identity / result |
|---|---|
| Freeze manifest file SHA-256 | `03ac8f519e4c5144b30142ce0c46ece8b89c011aa938ab33162c71db9c7633d3` |
| Parent manifest file SHA-256 | `c775644bc720866ad2fd55902a22cc7b94715debdebd2158e3ded37a31d5ef21` |
| Parent registry file SHA-256 | `df5f10d16f300f063c04a22b372ca3660b9f622d0cd0127ebfbb52f4d0dd9454` |
| Parent canonical digest | `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376` |
| Freeze canonical digest | `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f` |
| Scoring canonical digest | `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf` |
| Retrieval runner file SHA-256 | `ac2d0070b9ca04e7991cc114db332f8a3002091efc4b7dbb039b322c2ba03b75` |
| Eligible / quarantined | 120 / 80 |

The eligible set is 50 Tier B narrative rows and 70 Tier C contract rows. All 80 quarantined rows, including 50 exact-fact rows, remain excluded.

## Index and runtime

| Check | Result |
|---|---|
| Index identity in freeze/config/summary | `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501` in all three |
| Index config file SHA-256 | `88d03cbe45905c79c16a30ebce3d1fe359a8f8b20a334ad336c38f61a393fed0` |
| Index summary file SHA-256 | `4bb021457253310c4f68796049666dccbb7341b8f217fdb9d472c72f8590efe0` |
| Vector count | 10,487,096 |
| Frozen retriever | Production exact cosine; scoped CIK + fiscal year; top 10 with reports at 5 and 10 |
| Embedding model | `Qwen/Qwen3-Embedding-0.6B`, revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, dimension 1024 |
| Production index access | Not opened; therefore neither read nor written |
| DuckDB access | Evidence finalizer opened XBRL with `read_only=True`; no writes |
| Generation/judge dependency | None in the retrieval runner; no provider imported or called |
| Protected TEST | Loader not called; content not opened; only frozen manifest metadata was used |

Available host: HP OMEN Gaming Laptop 16-ap0xxx; AMD Ryzen 9 8940HX, 16 cores/32 logical processors; 33,342,455,808 bytes RAM; NVIDIA GeForce RTX 5060 Laptop GPU with 8,151 MiB, driver 610.74; Windows 10.0.26200; Python 3.11.9. Cache state, concurrency, cold/warm latency, and cancellation behavior were not exercised because execution was unauthorized.

## Safe verification

Command:

`python -m pytest tests/test_rag_quality_5_1q_final.py tests/test_rag_quality_5_1q.py tests/test_test_access.py tests/test_production_retriever.py tests/test_group5_5_1k_candidate.py -q`

Result: **81 passed in 13.90 seconds**, with one existing Starlette/httpx deprecation warning. Coverage included synthetic approval rejection, identity/tamper checks, eligible/quarantine restrictions, TEST access controls, output-path safety, passage metrics, production retriever contracts, and 5.1k checkpoint checks. Tests did not retrieve candidate questions.

## Stop decision

Authorization prerequisite: **FAIL (missing external authenticated record)**. Runtime prerequisite after authorization: **PENDING** because the existing runner intentionally refuses scored mode even when its older gate has no reported mismatch. Per the task stop condition, no live retriever, contract evaluator, latency measurement, or result artifact was created.

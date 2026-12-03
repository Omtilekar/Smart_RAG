# Benchmark preflight

Preflight completed 2026-11-05. The owner-authentication gate did not pass, so the production model/index and held-out questions were not opened or executed.

## Git and workspace

| Check | Starting state | Ending state |
|---|---|---|
| Branch | `main` | `main` |
| HEAD | `11513fea1576cf7111321e7fb712776f67d2bdcd` | unchanged |
| HEAD tree | `88abbc2de439102a7f6174f1d744bd770dd5664a` | unchanged |
| Staged paths | 0 | 0 |
| Modified tracked paths | 11 pre-existing | 12; the only added tracked modification is `requirements.txt` |
| Deleted tracked paths | 111 pre-existing | 111 unchanged |
| Relevant untracked evaluation files | 89 existing dataset/report/code artifacts preserved | 102, including this task's 13 new files |

Historical prompt deletions were not restored or altered. No stage, commit, checkout, reset, rebase, tag, push, deployment, or Git-history change occurred.

## Identity checks

| Identity | Verified value |
|---|---|
| Parent dataset canonical digest | `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376` |
| Parent registry digest | `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe` |
| Freeze digest | `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f` |
| Scoring digest | `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf` |
| Index identity | `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501` |
| Eligible-ID digest | `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384` |
| Quarantined-ID digest | `35ad3fa2ddb5f2217cd3a97ea7a72735269cddac15adc5950e18d610269d9fa9` |

The 5.1q finalizer independently re-read all 200 source/evidence records and returned `verified: true`. The split remains 120 eligible and 80 quarantined; eligible tiers remain B=50 and C=70. Passage/contract rule file hashes are bound in the unsigned payload.

## Safety and runtime

- Protected TEST: loader not called; content unopened. Only the protected split manifest metadata was used by existing validation.
- XBRL: opened only by the freeze revalidator with `read_only=True`; no write statement exists in the new scored path.
- Production LanceDB/model: not opened because authentication failed. Current index identity was read from frozen config/summary only.
- Providers: no generation, judge, cloud, paid, or local LLM provider is imported by the authorization/bounded runner.
- Existing runner: preparation remains default; mechanics restrictions are unchanged; its legacy scored mode still refuses. The new scored entrypoint is separate and requires the signed envelope, external registry digest, and external ledger.
- Host available for a future approved run: HP OMEN 16-ap0xxx, AMD Ryzen 9 8940HX (16 cores/32 logical), approximately 33.3 GB RAM, NVIDIA RTX 5060 Laptop GPU (8,151 MiB), Windows 10.0.26200, Python 3.11.9.
- Dependency health: `pip check` returned no broken requirements. `cryptography==50.0.1` is now an explicit direct dependency; its Ed25519 public-key verification interface was checked against current upstream documentation.

## Verification

- Python compilation: PASS.
- Focused authorization/freeze/TEST/production-retriever/checkpoint suite: 105 passed.
- Related evaluation/security selection: 366 passed, 5,418 deselected.
- Warning: one existing Starlette/httpx deprecation warning; no test failures.
- Unsigned payload exactly matches deterministic regeneration. File SHA-256: `7c8fcc0685f21adee28025b2af5d4864ec49703ba1d02d65c4ef1977e28bbe38`; current placeholder-form canonical digest: `c8588992c4b593eaab8846cb5e903de1c71ee4920cd3e339b11eeee730d3481c`. Both necessarily change when the owner fills the five placeholders before signing.

Authorization result: **blocked**. Real retrieval count 0; real contract count 0; provider calls 0; production writes 0.

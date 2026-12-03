# Parent dataset validation

The Task 5.1p registry was accepted without repair. Independent validation found exactly **200 unique candidate rows** in the authorized `B_candidate_heldout` pool, with no GOLD classification or human-approval claim.

| Category | Rows |
|---|---:|
| Exact financial facts | 50 |
| Narrative evidence | 50 |
| Time and filing scope | 20 |
| Identity ambiguity | 30 |
| Missing evidence / out-of-window | 25 |
| Unsupported operations | 15 |
| Adversarial | 10 |
| **Total** | **200** |

All IDs, categories, evidence tiers, provenance records, verification outcomes, eligibility states, and uncertainty labels passed schema and cross-record checks. The finalizer re-read all 200 evidence sources: narrative chunk UIDs and text hashes from immutable chunk Parquet, exact facts from `data/xbrl.duckdb` opened read-only, and contract/missing-evidence claims from their declared sources. It recorded 200 successful source validations. This is source consistency, not independent human gold validation.

Identity checks:

- Parent manifest version: `candidate_manifest_5_1p_v1`
- Parent manifest file SHA-256: `c775644bc720866ad2fd55902a22cc7b94715debdebd2158e3ded37a31d5ef21`
- Parent canonical local digest: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- Registry digest: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- Eligible/quarantined result: 120/80

The reported parent digest matched the independently recomputed value. No discrepancy was silently repaired and no parent artifact was modified.

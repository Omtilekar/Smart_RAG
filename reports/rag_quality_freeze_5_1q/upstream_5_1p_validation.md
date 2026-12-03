# Upstream Task 5.1p validation

## Artifact inventory

Neither `reports/rag_quality_automation_5_1p/` nor `eval_datasets/rag_quality_5_1p/` exists. Consequently all requested 5.1p outputs are missing: `task_summary.md`, `dataset_completion.md`, `evidence_tier_report.md`, `exact_fact_verification.md`, `narrative_evidence_report.md`, `contamination_report.md`, `automated_verification_results.md`, `threshold_decision_sheet.md`, `candidate_manifest.json`, and `next_stage_readiness.md`.

## Last available candidate (Task 5.1o, not substituted for 5.1p)

| Category | Target | Actual | Gap |
|---|---:|---:|---:|
| Exact financial facts | 50 | 50 | 0 |
| Narrative evidence | 50 | 12 | 38 |
| Time and filing scope | 20 | 20 | 0 |
| Identity ambiguity | 30 | 30 | 0 |
| Missing evidence / out-of-window | 25 | 25 | 0 |
| Unsupported operations | 15 | 15 | 0 |
| Adversarial | 10 | 10 | 0 |
| **Total** | **200** | **162** | **38** |

The available file reports 62 document links, 12 source spans, and no stable chunk IDs. Statuses are 87 `EVIDENCE_LINKED` and 75 `DRAFT`. Behaviors are 50 exact answers, 12 narrative answers, 38 clarifications, 25 evidence abstentions, 29 guard rejections, and 8 out-of-corpus results.

The 5.1o contamination scan reported no collision in its available historical sources, but every candidate row intentionally remains `UNKNOWN`; this is not a clean attestation. Its exact facts use the same XBRL table family as the product and therefore lack independent corroboration. Its 12 narrative claims are LLM-assisted, unreviewed drafts.

## File identities

| File | SHA-256 |
|---|---|
| `build_summary.json` | `7cf8e12702e3426d24e2b854808a3d2c85eed1a82c2bb94a9d908472aa296cca` |
| `narrative_drafts.json` | `49bcc943c5ed1ca3a66b8d2bf9b5895c88b421e07d897d10f5bbc07a09f0a8da` |
| `pool_a_regression_sample.json` | `9e21b2b50453c9da125014e75bfe25a6dae745bac2c93779cfb8aa28572e12d4` |
| `pool_b_candidate_heldout.json` | `779aad3a63c7a136d60086c00aa640e005e9ff94dd098518a2e55745b0e8f80c` |
| `pool_c_synthetic_fixtures.json` | `092341fa10757008f063974645bd2ab702c1fb15ae722119d337a7bc3f0a98f1` |

Task 5.1p completion status: **not completed in repository artifacts; manifest validity cannot be assessed**.

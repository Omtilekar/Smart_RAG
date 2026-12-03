# Capability inventory (read-only survey)

Checkpoint `11513fea…` (parent `8cce38c4…`). Nothing below was executed except read-only file/metadata inspection and `ollama list` / `nvidia-smi` for local inventory. Protected TEST (`artifacts/eval/phase_2_4_test.json`) was **not opened**.

## Verified corpus / index metadata
Source: `results/phase_4_1_full_corpus_normalization.json`, `phase_4_2_full_corpus_chunking.json`, `phase_4_4_full_corpus_vector_index_summary.json`, `configs/phase_4_4_full_corpus_vector_index.json`.

| Claim | Finding |
|---|---|
| ~91,086 filings | **Confirmed**: 91,086 normalization units; 90,239 documents have chunks, 847 have none; 25,937 CIKs |
| 10,487,096 embeddings, 1,024-d | **Confirmed**: `vector_count` 10,487,096, dim 1024, float32, normalized |
| Model | Qwen/Qwen3-Embedding-0.6B (rev `97b0c614…`); LanceDB exact (flat) cosine, no ANN, no quantization; scalar BTree on `cik`, `fiscal_year` |
| Index identity | `158e6b06…8501`; chunk config `ba99e2f7…` |
| Search latency | The 4.4 smoke diagnostic recorded p50 ≈ 33.6 s (5 queries, "not a production benchmark"); real latency must be measured in the pilot |

## Existing evaluation assets

| Asset | What it is | Reuse |
|---|---|---|
| `results/phase_2_4_dev.json` (1,932), `phase_2_4_ci_golden.json` (200), split manifest with hashes | Phase 2 DEV/CI sets. DEV: numeric 1,402; comparative 349; unanswerable 139; adversarial 42. Deterministic XBRL-derived gold, fiscal years concentrated in 2016 (883) | Reuse as **regression/dev material only** (see boundary risk below) |
| `src/eval/test_access.py` | Only sanctioned TEST loader; hash-verified, access logged, capped at 3 runs | Reuse unchanged; this design never calls it |
| `src/eval/metrics.py` | hit@k, reciprocal rank, MRR, precision@k, nDCG@k, `numeric_exact_match`, `correct_refusal`, rate aggregation | Reuse unchanged |
| `src/eval/citation_integrity.py` | Mechanical citation-token detection and validity against retrieved set | Reuse for deterministic checks only |
| `src/eval/llm_judge.py`, `configs/phase_2_13_*` | Local Ollama judge (qwen3.5:9b), binary faithfulness rubric, agreement/kappa helpers | Reuse as a **secondary** judge; its 100-case cross-model study had `human_validated_judge: false` |
| `src/eval/financebench.py`, `data/financebench` (150 Qs, 84 PDFs, CC BY-NC) | Document/evidence alignment + leakage assertion. Prior result: doc_recall@10 0.922, evidence_recall@10 0.264 on 77 evaluable (73 blocked, evidence unmatched) | Reuse for an **external** sanity set; evidence alignment is weak, so passage-level credit needs care |
| `src/eval/run_logging.py`, `evaluation_schema.py`, `eval_store.py` | Run records, secret scrubbing, schema hash | Reuse |
| `src/eval/natural_schema.py` | Natural-language request annotation schema (6 rules pending independent review per Group 5 plan) | Not reused for this protocol until reviewed |
| `configs/group5_scorecard_v1.json` | Frozen structure and hard gates for the hybrid interaction product; thresholds are **proposals, not approved** | Cite; do not treat as approved |

## Application contract (what the system actually does)
Source: `project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md` §1, `src/api/app.py` routes (`/query`, `/query/prepare`, `/query/execute`), `src/api/schemas.py`.
- Executable kinds: **exact structured fact** (10-K, one validated CIK, explicit FY 2016–2020, one enabled tag; 15 enabled tags per `configs/eval_tags.yaml` by regex count) and **bounded narrative filing task** (10-K, one CIK, explicit FY 1993–2020, or the validator's any-year mode).
- Responses carry `status` (`answered | generation_failed | abstained | no_evidence | rejected`) and `route` (`dense` with `[chunk_id]` citations, or `structured_xbrl` with accession citations): two different citation identity spaces.
- Not supported: comparisons, derived arithmetic (margins), multi-company, ranges, relative periods, quarterly forms, advice. These must be refused/listed as unresolved.

## Generation providers
`src/generation/`: `OllamaProvider`, `OpenRouterProvider` (endpoint `https://openrouter.ai/api/v1/chat/completions`), `factory.py`, `prompt_cache.py`, `semantic_cache.py` (the latter two are separate cache features and must be disabled or recorded in every run).
Local models present: `gpt-oss:20b` (13 GB), `qwen3.5:9b` (6.6 GB). GPU: RTX 5060 Laptop, 8,151 MiB VRAM, so gpt-oss:20b likely uses CPU offload (unmeasured). No cloud model ID was selected or checked.

## Gaps (must be added later; none added now)
1. A fresh held-out question set (none exists that is untouched by tuning). 2. Passage-level gold evidence for narrative questions. 3. Claim extraction/labeling tooling. 4. A runner that logs retrieval-only runs with all identity hashes. 5. Numeric comparator for the structured route with unit/scale/sign checks (partial: `numeric_exact_match`). 6. Human review tooling/forms. 7. Cost/token accounting for provider runs.

## Needs manual evidence verification
Narrative gold, amended-filing/duplicate-filing resolution, fiscal-year definition for non-calendar fiscal years, all LLM-assisted pending-review narrative rows (50 in Phase 2; never accepted as gold).

## DEV/TEST boundary risk
Phase 2 DEV (1,932) was used across Phases 3–4 for tuning retrieval design, so it is **not a clean held-out set**. Provenance of what was tuned on which rows is not established in the files read; per the task rule, ambiguous classification means exclusion from any held-out claim.

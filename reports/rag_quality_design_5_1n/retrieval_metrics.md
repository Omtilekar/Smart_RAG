# Retrieval-only protocol (no generation LLM calls)

Reuse `src/eval/metrics.py` (hit@k, MRR, nDCG) unchanged; new scoring glue is a later task.

## Levels
- **Document level**: a result counts if its (CIK, FY, form, accession) equals the gold filing.
- **Passage level**: a result counts only if its chunk overlaps the gold evidence span.

A correct filing with an irrelevant passage earns document credit only.

## Metrics (per category, with cluster counts)
- Recall@5, Recall@10 at both levels; MRR at both levels.
- Evidence coverage for multi-evidence items = fraction of gold spans hit within top-k (all-or-nothing "full coverage" also reported).
- Company/CIK accuracy, fiscal-period accuracy, filing-form accuracy, accession accuracy of the **top result and of the returned set**.
- Latency p50/p95 for the retrieval call, reported separately for cold and warm (retrieval cache from `src/retrieval/cache.py`, and prompt/semantic caches, recorded as on/off; the headline run uses caches off or cold).
- No-result rate.

## Matching rules (frozen before running)
1. Gold span ↔ chunk: overlap of ≥ 50% of the gold span's characters by one chunk, or ≥ 50% of a chunk inside the span (either direction), counted once per gold span. Overlap threshold is a design proposal, to be frozen by the owner before any run.
2. Overlapping/duplicate chunks hitting the same span count once; rank = best rank.
3. Multi-evidence: each gold span scored independently, then aggregated as above.
4. Ties in score: break by the system's deterministic order; ties are reported, not re-ordered in the system's favor.
5. A no-result on an answerable item = miss; on an abstain item it is the expected outcome (scored in the abstention protocol, not recall).
6. Filtered vs unfiltered: the supported product path is metadata-scoped (CIK + FY), so scoped retrieval is the headline. Unfiltered dense retrieval is a labeled diagnostic arm (it also exposes identity-leak risk). Filtering inputs come from the validated task, never from gold.
7. Items with gold in filings absent from the index (847 documents have no chunks) are reported as `corpus_gap`, excluded from recall but counted.

## Error attribution
Every miss is labeled: wrong company, wrong FY, wrong form, right filing/wrong section, chunking split, corpus gap, scoped-filter bug. Retrieval and generation are separated by running generation only on a fixed evidence set (see `generation_comparison.md`).

Reference points already on file (not thresholds): FinanceBench-150 exact-flat vector run: doc_recall@10 0.922, evidence_recall@10 0.264 (77 evaluable; `results/phase_2_12_financebench_validation.json`), different index/config from production.

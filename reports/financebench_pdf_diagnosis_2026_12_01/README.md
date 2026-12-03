# FinanceBench PDF retrieval miss diagnosis

2026-12-01. Diagnostic on the 68 fully aligned questions from `financebench_pdf_components_2026_12_01.json`. The correct PDF filing is supplied to all arms. This is an exposed benchmark, not a production-index, routing, answer quality or independent evaluation. No generation, judge, provider or network calls.

## The 38 baseline misses

- 17 had at least one historically labeled gold chunk ranked 11-50 by BM25; reranking its top 50 could potentially recover them. The other 21 had no labeled chunk in BM25 top 50, so that reranker cannot recover them. These are ranks of the first gold chunk only, not full-evidence coverage.
- In 31/38, every reference excerpt had at least one whole-excerpt match in a single chunk; in 7/38 at least one excerpt required the historical page-wide fallback. The fallback makes the gold label broad; it does not establish the label is wrong. No independent manual adjudication has validated answer relevance or exhaustively identified alternate passages.
- 13/38 questions contain explicit table/financial-statement wording under a simple regex. This is a wording indicator, not an exhaustive table-dependency classification. The run cannot cleanly separate extraction defects, question ambiguity, alternate relevant passages, and ranking failures across all rows.
- Illustrative source inspection: Boeing `financebench_id_00464` asks about cyclicality; its labeled passage was BM25 rank 22 and the rerank-BM25 arm returned a labeled chunk in top 10. PayPal `financebench_id_00080` asks about working capital; its historical gold is a balance sheet, the first BGE dense labeled hit was rank 116, and no labeled chunk was in BM25 top 50. These are illustrative observations, not causal proof.

## Paired ranking comparison

All 68 questions use the same PDF chunk corpus and the same scope. Scores use historical gold chunk IDs and macro recall across questions.

| Arm | Hit@10 | Gold-chunk recall@10 | MRR@10 |
|---|---:|---:|---:|
| Scope-cleaned BM25 with Qwen tie order | 30/68 (44.1%) | 38.2% | 0.252 |
| Dense, historical BGE-small | 27/68 (39.7%) | 35.3% | 0.238 |
| MiniLM rerank of BM25 top 50 | 35/68 (51.5%) | 45.8% | 0.291 |
| MiniLM rerank of BGE dense top 50 | 33/68 (48.5%) | 42.9% | 0.301 |

BM25 top 10 was exactly reproduced on 68/68 cases. Against BM25, rerank-BM25 recovered 10 previously missed questions but lost 5 previously hit questions; the remaining 25 hits and 28 misses stayed the same. A two-sided exact McNemar/binomial test on 10 vs 5 discordant pairs gives p=0.302, exploratory and unadjusted. It does not establish a reliable improvement; questions are not independently sampled, and some share documents. No formal latency comparison was collected.

The dense comparison uses the historical 384-dimensional BGE vectors stored with the PDF index and BGE-small query encoder, not current production Qwen dense retrieval. BM25 uses Qwen for lexical-tie ordering; the prior baseline uses the same construction. A full Qwen dense comparison was started and interrupted after one filing due to cost; its partial results were not published. The prior BM25 score is unchanged.

`results.json` records each question's evidence-alignment detail, ranked chunk IDs, first-gold ranks, and arm metrics. `gold_first_bm25_rank_censored_at_50=null` means no labeled chunk in the inspected top-50 candidate set, not that it is absent from the corpus. All gold IDs were checked against the selected document's index chunks.

## Recommendation

Keep production BM25 unchanged. Reranking shows a possible improvement in this exposed diagnostic but loses some baseline hits and has not established an independently validated gain. Prioritize human review of sample labels, especially page-wide fallbacks and table extraction, then a fresh corpus-relevant benchmark before selecting a production reranker. The current production corpus also strips most tables, so results from these PDF passages cannot be transferred to that corpus.

Validation: 5 focused tests passed, including exact-versus-page-fallback evidence mapping and the BM25 candidate-boundary test. The original BM25 top-10 result was reproduced for all questions. Production index and DuckDB path/size/mtime inventories matched before and after; this is not a full byte hash. The PDF index was opened read-only at a pinned version.

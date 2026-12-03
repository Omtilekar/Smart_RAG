# FinanceBench production-index retrieval diagnostic

Date: 2026-12-01. Source: pinned FinanceBench open-source sample (150 questions), already exposed to project development. This is a direct, scoped retrieval diagnostic, not an end-to-end workbench evaluation or a held-out quality test. No answer-generation model, judge, provider or network was used. Qwen3-Embedding-0.6B produced query vectors; the configured in-filter BM25 ranking was used.

## Coverage

Classification is mutually exclusive and applied in this order: 38 non-10-K forms, 75 10-K filings outside the 1993-2020 corpus label window, 26 no same-company/same-year normalized filing candidate, 11 same-label candidates. The last 11 do not have verified accession-level identity: the index has no accession. CIK is taken from a source link or accession lookup when available, otherwise a unique normalized registrant-name prefix candidate. No match is a coverage diagnostic, not a definitive proof that the SEC filing is absent.

All 11 candidate questions were run once, sequentially with their candidate CIK and year filters, top 10, read-only production index. Each returned ten results, with zero reported retrieval errors. These are mostly financial statement and calculation questions, beyond the confirmed workbench narrative contract; the experiment bypassed routing and did not execute calculations. All 11 contain at least one complete FinanceBench gold excerpt, but no complete reference excerpt matched its candidate normalized filing using case-insensitive whitespace normalization. Reference evidence often contains tables, which EDGAR-CORPUS strips. No assertion is made that every relevant passage is missing, and a top-10 result cannot be classified relevant without an aligned, validated evidence label.

**Passage Recall@5/10, MRR, document accuracy, and answer accuracy: not measurable; scorable evidence questions 0/11.** These are not zero scores. A same-label candidate filing is not proof of an accession or fiscal-period match, and no evidence annotations were manufactured from the answers or retrieved results.

The detailed machine-readable inventory and result identifiers are in `retrieval_diagnostic.json`. Before/after inventory compared production index and DuckDB file paths, sizes and mtimes; it did not hash all contents. No protected TEST content was opened.

## Implication

The existing FinanceBench isolated benchmark result (77 evaluated; document Recall@10 71/77; evidence Recall@10 0.2641 on those 77) used the separate 84-document PDF index and the older BGE retriever, and cannot be attributed to the current production index or directly compared to this diagnostic. A meaningful external retrieval score requires either a benchmark whose labeled source passages demonstrably exist in the production corpus or an explicitly separate table-preserving benchmark corpus and labeled retriever configuration.

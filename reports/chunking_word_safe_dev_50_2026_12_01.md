# Word-boundary-only chunking DEV comparison

Date: 2026-12-01. Read-only, offline comparison on the same 50 exposed 5.1y narrative DEV questions and same 50 filings as the earlier overlap experiment. The correct filing scope was supplied. Labels are automated silver and development-exposed; this is not an independent or end-to-end evaluation.

## Method

Baseline uses the existing production index: fixed 256 BGE-token windows, zero overlap, scoped BM25 with Qwen dense tie order. The experimental alternative keeps those fixed token windows and zero overlap but moves an internal boundary left to the start of an alphanumeric sequence when it would cut that sequence. The experimental code fails closed for an exceptionally long sequence when moving left would empty the preceding chunk. Both strategies use the same query, CIK/year scope, revised evidence-span groups, and >=50% span-overlap scoring; original chunk UIDs do not contribute to either score.

For the alternative, BM25 was computed over every regenerated chunk in the filing, and only chunks whose BM25 score could reach the top ten (including cutoff ties) were embedded with the pinned Qwen model for tie-breaking. Thus this tests the current lexical ranking approach, not a fully re-embedded dense index. Alternative vectors were fresh float32; stored baseline vectors were produced with BF16 compute and persisted as float32.

## Results

| Measure | Current | Word-boundary-only |
|---|---:|---:|
| Evidence recall@5 | 45/50 (90%) | 45/50 (90%) |
| Evidence recall@10 / full coverage@10 | 48/50 (96%) | 48/50 (96%) |
| Mean reciprocal rank | 0.732 | 0.732 |
| Chunks across the 50 filings | 11,784 | 11,784 |

Every question had the same scored evidence ranks under both strategies. Original token-offset reconstruction found **750/11,734** boundaries (6.4%) splitting an alphanumeric sequence. None of those 750 boundaries fell inside the annotated evidence spans for these 50 questions. The alternative produced **zero** alphanumeric split edges and zero overlapping adjacent chunk characters across all 11,784 chunks. Concatenating regenerated chunk text (with the original whitespace gaps omitted, as in the existing offset slicing) matched the original fixed-window text concatenation in all 50 documents. This measures reconstruction against the existing token-window logic, not an independent whole-index byte attestation.

## Interpretation

The alternative fixes the observed alphanumeric split symptom without increasing chunk count in this sample, but it produced no measurable difference on these labels. Because none of the annotated evidence spans crossed one of the 750 adjusted boundaries, this DEV set is not a targeted test of the suspected failure mode. It does not rule out benefits or regressions on other questions, and a small exposed set cannot establish production quality. No production default or index was changed.

Before considering a rebuild, create a separate development probe set from examples where a reference evidence span actually crosses a split boundary, with human or independently reviewed labels, and compare both keyword and dense retrieval plus downstream context. Record changes in chunk counts, vector similarity and runtime. This alone will not restore missing tables in EDGAR-CORPUS.

The initial tokenizer warning concerned full-document tokenization for offset mapping without truncation; the full document was not passed to the embedding model. Production index and DuckDB path/size/mtime inventories matched before/after the scoring run; that is not a full byte hash. No provider or network calls, generation, judge or protected TEST access. Focused tests: 10 passed.

Artifacts: `reports/chunking_word_safe_dev_50_2026_12_01.json`, `reports/chunking_word_safe_boundary_counts_dev_50_2026_12_01.json`; code `scripts/compare_word_safe_chunks_dev.py`.

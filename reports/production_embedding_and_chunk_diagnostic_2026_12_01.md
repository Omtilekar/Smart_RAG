# Production embedding and chunk spot check

2026-12-01. Read-only, offline diagnostic of eight filing slices from the exposed 5.1v DEV baseline. This is not a random or whole-index audit.

## Embeddings

Sampled the first, middle and last indexed chunks from each filing: 24 chunks. Every sampled chunk text matched its exact offsets in its normalized source body. Re-embedded the same texts with the current pinned Qwen3 passage encoder (float32) and compared each with its stored production vector: cosine 0.999789-0.999902, median 0.999860; each stored vector's nearest fresh vector in this 24-item sample was its own. Stored norms ranged 0.998703-1.003685. The historical build used BF16 computation with float32 persistence; the current runtime uses float32. Small expected numerical differences remain, but these 24 samples provide no evidence of mismatched text/vector pairs. This does not validate every index row or prove retrieval relevance. Machine-readable results: `reports/production_embedding_sample_2026_12_01.json`.

## Chunk boundaries

Read all indexed chunks in the same eight filing slices: 2,083 chunks and 2,075 adjacent boundaries. All 2,083 texts matched their source-body offsets; there were zero invalid or overlapping adjacent offset pairs. At 138/2,075 boundaries (6.65%), alphanumeric text on both sides has no intervening whitespace, indicating a split within an alphanumeric sequence. Examples include `divide|nds`, `down|grade`, and `liquid|ity` (`|` marks the boundary). The frozen chunk configuration uses 256 BGE tokenizer tokens, zero overlap, fixed windows and no section-aware boundaries. Splitting inside words is consistent with cutting at a subword-token boundary; it can make each fragment less useful for retrieval and BM25, but this check does not establish its impact on measured recall.

A simple heuristic marked 1,552/2,075 boundaries as potentially mid-sentence (the previous character is not sentence-ending punctuation and the next character is lowercase or a digit). This is not sentence parsing; tables, abbreviations and headings can produce false positives. Do not generalize either percentage to the full corpus without a representative sample. Machine-readable results: `reports/production_chunk_boundaries_sample_2026_12_01.json`.

## Distinguish benchmark from production

The recent FinanceBench diagnostic used a separate PDF corpus chunked with 512 BGE tokens and page boundaries, with Qwen embeddings generated locally for that experiment and historical BGE vectors for the dense comparison. Its retrieval scores are not a direct validation of the production chunk embeddings.

## Next test

Use an isolated, read-only sample of source documents to compare the current fixed windows against sentence/section-aware chunks with modest overlap; re-embed the alternate chunks with the same pinned model and score against a separately verified DEV evidence set. Measure retrieval and duplicate-context cost separately. Do not change or rebuild the production index until the controlled comparison demonstrates a benefit.

Validation: 3 focused tests passed. Production index and DuckDB metadata inventories matched before/after; this is not a byte-level comparison. No production data was changed, no provider calls were made, and protected TEST was not opened.

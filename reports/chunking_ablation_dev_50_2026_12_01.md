# Chunking comparison on the production DEV corpus

2026-12-01. Controlled exploratory comparison on all 50 exposed 5.1y narrative DEV questions and their 50 source filings, with the correct CIK and fiscal year supplied to retrieval. Labels are automated silver, not independently reviewed; many questions were authored from source evidence. This is not a protected TEST, held-out quality, or end-to-end answer score.

## Methods

- Baseline: the existing production index, fixed 256 BGE-token windows, zero overlap, and the current scoped BM25 with Qwen dense tie ordering.
- Alternative: regenerate chunks in memory from the same normalized source bodies, keep Item sections separate, use up to 256 BGE tokens with approximately 64-token overlap, prefer a sentence-ending punctuation boundary in the final quarter of a window, and expand edges to avoid splitting alphanumeric words. A sentence ending is a heuristic; windows need not end at a sentence boundary. Very long words may extend beyond the nominal token window.
- Each strategy received the same question and production company/year scope. BM25 scores were computed over each full filing slice. Alternative Qwen passage vectors were computed only for the BM25 top-10 score groups and every boundary tie; these embeddings only break BM25 ties, as in the production ranking. This is a lexical-ranking comparison, not a full dense-index comparison. Stored production vectors reflect historical BF16 computation; alternate vectors use float32.
- Both arms use exactly the same verified evidence-span groups and the same >=50% character overlap rule. Original chunk IDs were not used to score either arm, avoiding a built-in advantage for the existing boundaries. Gold text was checked against source body offsets. The revised 5.1y labels preserve corrected and alternate evidence.
- The first eight questions all scored first-rank hits in both arms; the sample was expanded to the full 50 DEV narrative rows to avoid drawing conclusions from a ceiling effect.

## Results

| Measure | Current | Alternative |
|---|---:|---:|
| Evidence-group recall@5 | 45/50 (90%) | 43/50 (86%) |
| Evidence-group recall@10 | 48/50 (96%) | 49/50 (98%) |
| Full evidence coverage@10 | 48/50 | 49/50 |
| Mean reciprocal rank | 0.732 | 0.759 |
| Total chunks across 50 filings | 11,784 | 17,688 |

The alternative gained one top-10 full-coverage case (B-027) and lost none; one case missed in both arms. Several first ranks improved or worsened. The difference is one question on a development-exposed set and is not sufficient to support a production change. Recall@5 fell by two questions even as recall@10 rose by one.

The alternative produced 5,904 more chunks (50.1%) and 20,964,443 total chunk characters versus 15,488,389 source-body characters (35.4% above the source character count, an approximate overlap/duplication indicator, not a storage-size measurement). All 17,688 alternative chunks were rechecked for alphanumeric split edges: zero had an edge inside an alphanumeric sequence. The original eight-filing boundary diagnostic found 138 such cuts across 2,075 boundaries; the boundary samples differ, so they are not a paired 50-filing estimate. No production-latency comparison is claimed: alternate chunks were generated and a subset embedded on demand, and startup/cache effects differ. No evidence or section/table extraction was added.

The first startup attempt was refused before questions ran because an imported library initialized before offline flags were set; the audit boundary blocked the attempted DNS operation. Offline flags were set before import and the successful run had no network or provider calls. Production index/DuckDB path, size and modification-time inventories matched before and after the successful run (not a full byte-level hash); no production artifacts changed and protected TEST was not opened. Six focused tests passed. A tokenizer warning about a section longer than the tokenizer model's nominal 512-token input was emitted while requesting offset mappings without truncation; complete sections were not passed to the embedding model, only the candidate chunk texts.

## Recommendation

Keep the current index. The new method fixes the observed split-word symptom in this sample but costs approximately half again as many chunks, and the 50 exposed questions show no convincing retrieval advantage. Test a smaller word-boundary-only change separately, plus more varied independently reviewed questions and production-like latency/storage measurements, before deciding whether a rebuild is worthwhile. Do not claim that the chunk-boundary defect is the principal cause of FinanceBench PDF misses; those were a separate corpus and 512-token page chunks.

Artifacts: `reports/chunking_ablation_dev_2026_12_01.json` (initial eight), `reports/chunking_ablation_dev_50_2026_12_01.json` (50; per-question results and configuration); code `scripts/compare_chunk_strategies_dev.py`.

Final focused regression selection, including prior candidate-ranking tests: **10 passed**.

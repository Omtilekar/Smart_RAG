# Neighbor expansion versus small overlap: DEV diagnostic

2026-12-01. An offline, read-only component experiment on 12 synthetic split-word probes and 50 development-exposed narrative questions. It is not an independent or end-to-end evaluation. Company and fiscal year are supplied. No production defaults or artifacts were changed.

## Strategies

- **Current:** production fixed 256-BGE-token, zero-overlap chunks, with the existing scoped BM25 retriever or Qwen dense retriever.
- **Neighbors:** take each of the current top 10 results and model including the immediately preceding and following chunks from the same filing. Overlapping selections are deduplicated when counting additional chunks. Expanded source ranges were scored via offsets; this is not an implementation in the API, generator or citation/guard pipeline.
- **Small overlap:** regenerate fixed 256-BGE-token windows with 32-token overlap (stride 224) and expand cut edges to preserve alphanumeric words. Both changes apply together, so their individual effects are not isolated. All alternative chunks were freshly embedded for dense retrieval on the 12 synthetic filings. On the other narrative questions, only BM25 top-10 score groups and cutoff ties were embedded, exactly enough for the tested lexical ordering. Stored baseline vectors used historical BF16 compute; regenerated vectors use float32.

## Twelve targeted synthetic probes

Each question explicitly names a unique word known to straddle an original boundary. The context window is a mechanical roughly 160-character region around that word, not annotated answer evidence. Counts show questions with at least one matching top-10 result.

| Measure | Current | Neighbors | Small overlap |
|---|---:|---:|---:|
| BM25: complete target word | 0/12 | 3/12 | 12/12 |
| BM25: entire context window | 0/12 | 3/12 | 12/12 |
| Qwen dense: complete target word | 0/12 | 4/12 | 5/12 |
| Qwen dense: entire context window | 0/12 | 4/12 | 5/12 |

The current result cannot contain the complete word by construction. All 12 overlap partitions contain their full selected context window somewhere; five overlap dense top-10 rankings actually returned it. These deliberately exact-word questions favor lexical matching and do not measure general retrieval accuracy or answer correctness.

## Fifty existing DEV narrative cases

| Measure | Current | Neighbors | Small overlap |
|---|---:|---:|---:|
| Evidence-group recall@5 | 45/50 (90%) | 46/50 (92%) | 44/50 (88%) |
| Evidence-group recall@10 / full coverage@10 | 48/50 (96%) | 48/50 (96%) | 48/50 (96%) |
| Mean reciprocal rank | 0.732 | 0.751 | 0.745 |
| Mean unique source characters returned | 12,928 | 33,365 | 12,663 |
| Mean unique chunks returned | 10 | 25.56 | 10 |

The 50 narrative labels are automated silver and the questions were exposed in development. Both approaches held the aggregate top-10 score; small overlap gained one formerly missed case and lost one previously hit case. Neighbors did not change the top-10 full-coverage cases. Neighbor context includes approximately 2.58 times as many unique source characters and 2.56 times as many chunks on average; this is an offset-based context proxy, not token cost, real API latency or generated-answer quality. Overlap returned about 332 repeated source characters per question on average among the top ten.

Regenerating the 50 corpus slices produced 13,458 overlap chunks versus 11,784 current chunks, an increase of 1,674 (14.2%). This is an index-size proxy, not measured bytes. This compares overlap plus word-safe edges to the original, so no separate attribution is possible.

## Interpretation and next step

Small overlap plus word-safe edges makes the full synthetic boundary context available, while neighbor expansion can only help when the original retrieval selected a nearby chunk. Neither option improves aggregate top-10 recall on the 50 exposed narrative questions. These results do not establish that either yields better real answers, citations or safety, and the previous FinanceBench PDF results use another corpus. Keep the production index and retrieval default unchanged.

The meaningful next comparison is an evaluation with independently reviewed, genuinely answerable questions that require evidence across boundaries, including the final assembled context, citation provenance, guard behavior, prompt size and latency. Those human-authored/reviewed labels are not available in this repository; no independent claim is made.

The initial run was interrupted before publishing a result; the restarted run completed all 50/50 DEV questions and 12/12 probes. Full-document tokenizer length warnings arose during offset mapping, not inference on complete documents. Production index and DuckDB metadata inventories matched before/after the completed run (not a byte hash). No protected TEST access, network, provider, judge or generation. Nine focused tests passed. Full results: `reports/context_strategies_dev_2026_12_01.json`.

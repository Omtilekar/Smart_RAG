# Synthetic split-word retrieval probe

2026-12-01. Twelve deterministic, developer-exposed synthetic questions over twelve previously exposed production DEV filings. Each question explicitly contains a unique 7?24 ASCII-letter word known to be split at a fixed chunk boundary. Examples: `malware`, `deferrals`, `foreclosure`. Filing/year scope was supplied. These questions were not independently authored or reviewed and have not been shown to be meaningful financial questions. Source hashes and offsets were verified; this establishes the word occurs at the boundary, not that any retrieved passage answers a real question.

## Method

Compared the current fixed 256-token, zero-overlap chunks with the experimental word-boundary-only zero-overlap chunks, on the same source documents and question. The alternative used the pinned Qwen encoder to embed every regenerated chunk, so the dense comparison covers each complete filing, not just a lexical candidate pool. Compared scoped BM25 and Qwen dense retrieval separately; word-safe vectors use fresh float32 while production index vectors used BF16 computation. The existing indexed boundary was verified for each case.

Score requires a returned chunk to cover the **complete target word**. A secondary, mechanical context measure checks whether a returned chunk covers at least half of an approximately 160-character window centered on the word. These windows are not human-annotated evidence. Top 10 is used for both arms.

| Measure | Current chunks | Word-safe chunks |
|---|---:|---:|
| BM25: complete target word in top 10 | 0/12 | 12/12 |
| Qwen dense: complete target word in top 10 | 0/12 | 7/12 |
| BM25: >=50% mechanical context in top 10 | 2/12 | 12/12 |
| Qwen dense: >=50% mechanical context in top 10 | 3/12 | 7/12 |
| A returned chunk covers the entire context window | 0/12 | 0/12 |

In fact, **no chunk in either partition** fully covered its selected context window. Word-safe chunking moves the boundary to the start of the word but adds no overlap, leaving the wider window split.

## Interpretation

These probes demonstrate a reproducible mechanical problem: a query explicitly containing a word split across two non-overlapping chunks cannot retrieve that complete word from the current index. The word-safe alternative improves retrieval of the deliberately selected word and partial context here. The 0/12 baseline word result follows from how the probes were selected; it is not an unbiased system accuracy measurement. Querying those exact unique words also favors lexical matching. These results do not measure answer quality, typical production queries, real annotated evidence, or generalization.

Word-safe boundaries alone do not restore surrounding context in this probe. A next experiment should test bounded neighbor expansion at retrieval time or small overlap on independently reviewed, answerable questions, measuring context size and duplicate content alongside accuracy. Neither the default retriever nor the production index was changed.

Production index and DuckDB path/size/mtime inventories matched before and after; this is not a byte-for-byte hash. No generation, judge, provider, network, or protected TEST access. Nine focused tests passed. Full-document tokenizer warnings refer to offset mapping, not model inference on a full filing. The synthetic dataset and per-question results are `eval_datasets/synthetic_split_word_probe_2026_12_01.json` and `reports/synthetic_split_word_probe_2026_12_01.json`.

# FinanceBench PDF retrieval-component evaluation

Date: 2026-12-01. Evaluates the project's Qwen3-Embedding-0.6B encoder and scope-cleaned BM25 ranking on the existing isolated FinanceBench PDF benchmark corpus, with the gold filing supplied as an oracle filter. This is not a production-index or end-to-end workbench score. The PDF question/evidence set was already exposed during development. No generation, judge, provider or network call; no protected TEST opened.

## Dataset and scoring

150 open-source questions; 84 independently authored source PDFs; 22,423 existing page-text chunks built with the older BGE tokenizer. These chunks retain text extracted from PDF pages, including some flattened table text; they are not a complete or guaranteed table-preserving representation. Historical PDF evidence alignment produced 68 questions with all evidence items aligned, 9 with only some items aligned, and 73 with no aligned evidence. The matching and gold chunk IDs are inherited from the historical 2.12 result, whose file hash was verified. Historical mapping sometimes marks every chunk on a page when gold evidence spans chunks; this can over-credit hits and also affects recall denominators.

For each question the correct benchmark document was supplied in advance. The current production BM25 tokenization and query cleanup were adapted to the PDF chunk schema using the benchmark company name. Qwen3 embeddings break BM25 ties. To reduce computation, only chunks in BM25 score groups capable of entering the top ten, including all boundary ties, were embedded; no gold labels were used to select candidates. A randomized test checks equivalence to full dense-first, stable BM25 ordering. This is not identical to production retrieval: PDF passages differ in source, chunking, and cleanup names; the oracle supplies the gold document rather than performing product identity and year resolution.

## Results

| Measure | Fully aligned only (n=68) | At least one aligned (n=77) |
|---|---:|---:|
| Gold chunk recall@5, macro average | 25.0% | 23.4% |
| Gold chunk recall@10, macro average | 38.2% | 35.1% |
| At least one labeled chunk in top 10 | 30/68 (44.1%) | 32/77 (41.6%) |
| Reciprocal rank of first labeled chunk, mean | 0.252 | 0.232 |

The 9 partially aligned questions have incomplete gold and should not be treated as fully scored; 73 unaligned questions are unscorable, not failures. Recall is the per-question fraction of mapped gold chunk IDs returned, macro-averaged; hit is at least one labeled chunk and does not prove all evidence was found. A post-hoc subset of the 68 fully aligned cases consists of 54 10-K questions: 18/54 hit@10 (33.3%) and macro gold-chunk recall@10 26.5%.

The initial full-encoding attempt was interrupted after 20 questions without publishing a result. The optimized run completed 150/150 questions with no retrieval exceptions. Production index/DuckDB metadata inventory matched before and after; this is not a byte-level attestation. The existing PDF index was opened at a pinned version for reading; no index was rebuilt. Focused tests: 4 passed. Machine-readable per-question records: `reports/financebench_pdf_components_2026_12_01.json`.

## Interpretation

These results measure retrieval of historical PDF chunk labels inside the already-known filing. They do not measure company resolution, filing selection, correctness of an answer, citations, production-corpus retrieval, or behavior on a fresh independent dataset. The historical BGE benchmark searched across 84 documents and therefore cannot be directly compared to this within-filing result.

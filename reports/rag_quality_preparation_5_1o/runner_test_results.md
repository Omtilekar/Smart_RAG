# Runner and registry test results

## Focused tests
`python -m pytest tests/test_rag_quality_5_1o.py -q`: **38 passed** (about 1.6 s). They are offline and use synthetic fixtures. A neighboring subset (`-k "metrics or test_access or run_logging or heldout or rag_quality"`) gave **276 passed**.

I did not run the full 5,000+ test suite. The tree has owner-modified files (`src/api/*`, `src/config.py`, `src/generation/minimal.py`) that this task does not touch.

| Required area | Test coverage |
|---|---|
| Schema validation | valid row, missing field, bad year, wrong form, bad category and status, id/pool prefix, negative CIK, span offsets |
| Exact category count | `claim_full` fails for a partial registry |
| Unique identifiers | duplicate IDs rejected |
| Gold-status authorization | needs two distinct reviewers, timestamped records, an adjudication result and an adjudicator; contaminated rows blocked; reviews before stage rejected; `advance_status` cannot reach GOLD or skip |
| Duplicates and near-duplicates | exact, normalized, template, triple, CIK and answer-leakage detection |
| Scope, year, form rejection | exact-fact window 2016–2020, narrative 1993–2020, 10-K only for supported rows |
| Missing evidence | `UNSCORABLE`, and `NO_SCORABLE_ROWS` in the aggregate |
| Filing, passage, MRR, multi-evidence | numeric assertions on ranks, overlap and coverage |
| Guard isolation | `score_question` refuses guard rows; the guard report separates backend calls |
| Protected TEST rejection | by classification, split flag, manifest ID, hash, path identity; a TEST-like filename on other content is accepted |
| No provider calls | AST import check, plus a clean subprocess showing no `ollama`, `openai`, `anthropic`, `torch`, `lancedb`, `duckdb` or `src.generation` after import |
| Read-only behavior | no write-style attribute calls in the runner; the live factory is static-checked for writes |
| Run-manifest identity | required keys, index identity hash, trust labelling, no secrets |
| Scored-mode refusal | blocked with no approval; blocked on a locally computed digest; blocked "not implemented" even with every gate; unmet list for a draft dataset |
| Output safety | outside root, `..`, forbidden roots, held-out dry-run writes nothing |

Two real defects were found and fixed while testing:
- A template check missed historical questions because company names in the historical text were never masked. I added entity masking for possessive names.
- The supported-contract rule wrongly rejected supported-scope abstention rows (category E).

## CLI dry runs (no retrieval)
| Command | Result |
|---|---|
| `--mode preparation` on Pool B, A and C | 162, 20 and 5 rows; 0 validation problems; `retrieval_performed: false` |
| `--mode scored` on Pool B | `REFUSED: scored mode blocked: no approval record`, exit 2 |
| `--mode mechanics --dry-run` on Pool B | `REFUSED: mode 'mechanics' not permitted for classification 'CANDIDATE_HELDOUT'`, exit 2 |
| `--mode mechanics --dry-run` on Pool C | planned, no calls, exit 0 |

## Optional safe smoke test (Pool A only, 3 rows, read-only)
`--mode mechanics --live-retrieval --limit 3` against the production index. It ran in about 18 s including model load. Output: `reports/rag_quality_preparation_5_1o/runs/run_mechanics_2dc5d15e5942.json`.

| Result | Value |
|---|---|
| Rows retrieved | 3 historical DEV rows (not held-out) |
| Filing-level Recall@5, @10 and MRR | 1.0 (trivially so: the scoped pre-filter returns only the gold filing) |
| CIK, fiscal-year and form top-1 | 3 of 3 each |
| Passage level | 0 scorable (no spans in Pool A) |
| Accession | `NOT_COMPARABLE` |
| Latency | p50 0.11 s, max 0.83 s, n = 3 (warm, scoped; **not a benchmark**) |

This proves the wiring: the frozen contract validated, the retriever returned ranked chunks, and the manifest recorded the index identity. It says nothing about retrieval quality. The 34 s p50 from the earlier 5.1n diagnostic came from a different configuration and is not comparable.

Index row count was unchanged (read-only table access, no write calls). No LLM, judge or cloud call was made.

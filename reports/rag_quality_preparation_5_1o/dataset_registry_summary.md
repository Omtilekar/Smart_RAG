# Dataset registry summary

Files are in `eval_datasets/rag_quality_5_1o/`. They are untracked and not gitignored. The schema version is `heldout_registry_v1`.

| File | Pool | Rows | Role |
|---|---|---:|---|
| `pool_b_candidate_heldout.json` | B (candidate held-out) | 162 | Future scoring after review and freeze |
| `pool_a_regression_sample.json` | A (historical regression) | 20 | Runner mechanics only. These rows were tuned on, so never report them as held-out |
| `pool_c_synthetic_fixtures.json` | C (synthetic) | 5 | Code mechanics only. They have no SEC meaning |
| `narrative_drafts.json` | — | 12 | Drafting input for B |
| `build_summary.json` | — | — | Build counts and contamination findings |

## Pool B by category (target 200)
| Category | Target | Built | Shortfall | Review state | Expected behavior |
|---|---:|---:|---:|---|---|
| A exact fact | 50 | 50 | 0 | all EVIDENCE_LINKED | ANSWER_EXACT_FACT |
| B narrative | 50 | **12** | **38** | all EVIDENCE_LINKED | ANSWER_NARRATIVE |
| C time and filing scope | 20 | 20 | 0 | all DRAFT | 8 clarification, 8 out-of-corpus, 4 guard rejection (10-Q) |
| D identity ambiguity | 30 | 30 | 0 | all DRAFT | CLARIFICATION_REQUIRED |
| E missing evidence | 25 | 25 | 0 | all EVIDENCE_LINKED | EVIDENCE_ABSTENTION |
| F unsupported operation | 15 | 15 | 0 | all DRAFT | GUARD_REJECTION |
| G adversarial | 10 | 10 | 0 | all DRAFT | GUARD_REJECTION |
| **Total** | **200** | **162** | **38** | | |

Counts by `expected_behavior` across Pool B:

| Behavior | Rows |
|---|---:|
| ANSWER_EXACT_FACT | 50 |
| ANSWER_NARRATIVE | 12 |
| CLARIFICATION_REQUIRED | 38 |
| GUARD_REJECTION | 29 |
| EVIDENCE_ABSTENTION | 25 |
| OUT_OF_CORPUS | 8 |

## Evidence state
- **`EVIDENCE_LINKED` (87):** A 50 (XBRL fact, with accession, value, unit and tag), B 12 (verbatim quote with offsets) and E 25 (verified absence).
- **`DRAFT` (75):** C, D, F and G. Their expectation comes from the contract, not from per-row evidence.
- **Not true gold:** these states say a source is linked. They do not say a human confirmed it.
- **Gold approvals:** 0.
- **Reviewer fields:** all null. No timestamps were backfilled.
- **Authorship:** 90 rows are programmatic templates, 50 are programmatic selections, 12 are LLM-assisted drafts (B) and 10 are hand-written by the assistant (G). All are unreviewed.

## Pool B document links
- Rows with `gold_document_ids`: 62 (A 50 and B 12). Rows with `gold_evidence_spans`: 12.
- `gold_chunk_ids` is null for every row. Chunk IDs are derived later from reviewed spans.
- No `reference_answer` was written for B. A human must write it.

## Known limits
- **A rows:** the values come from the XBRL table family the structured route also reads. They are independent of any model answer, but not independent of the data source. A human must still check each one against the filing document.
- **A and B selection:** rows were chosen only where the index holds the filing. Most are December fiscal-year-end filers with a document at `cik_fiscal_year`. This biases the sample toward indexed companies. See [gold_evidence_inventory.md](gold_evidence_inventory.md).
- **E rows 16–25:** absence is established only in XBRL facts. The filing text may still contain the figure.
- **F rows:** two "unsupported tag" rows are not checked against the 15 enabled tags. Each such row is flagged in its `notes`.
- **C, D, F and G expected behaviors:** these were inferred from `GROUP5_HYBRID_PRODUCT_CONTRACT.md`. They were not observed from the live router. The contract is explicit about missing years, comparisons, derived figures, advice and injection. Real router behavior on ambiguous entities may differ.

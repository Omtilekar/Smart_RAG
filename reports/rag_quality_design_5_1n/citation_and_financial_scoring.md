# Citation support and financial correctness scoring

## 1. Deterministic citation checks (reuse `src/eval/citation_integrity.py`)
Per answer, each check is pass/fail and counted separately: citation ID exists; belongs to the retrieved/evidence set; points to the gold/expected filing; company (CIK) matches; fiscal year/period matches; accession correct; not invented; no citation outside `allowed_citation_set`. Two identity spaces exist: `[chunk_id]` for `dense`, accession for `structured_xbrl`; checks run per route.
A passing deterministic check proves only that a citation is mechanically valid, never that it supports a claim.

## 2. Claim-level semantic support
Decompose each answer into material factual claims (numbers, periods, directions, entities, causal statements). For each claim/citation pair assign one label:
`SUPPORTED`, `PARTIALLY_SUPPORTED` (incomplete, or a missing qualifier), `UNSUPPORTED`, `CONTRADICTED`, `NOT_APPLICABLE` (non-factual text, abstention).
Checks: number, unit, direction (increase/decrease), period, entity. A topically related passage is `UNSUPPORTED`.

Aggregation:
- Claim support rate = SUPPORTED / (all scored claims excluding NOT_APPLICABLE).
- Strict-answer-supported = every material claim SUPPORTED.
- Unsupported-claim rate = (UNSUPPORTED + CONTRADICTED) / scored claims; CONTRADICTED also counted separately as high-severity.
- Answer-level citation support = fraction of answers with ≥ 1 material claim and zero UNSUPPORTED/CONTRADICTED claims.
Claim labels come first from the local LLM judge (reuse `llm_judge.py` structure, rubric to be extended from binary to this 5-label set as a new rubric version), then human audit per `human_review_protocol.md`. **The judge never overrides deterministic or numeric findings.**

## 3. Financial numeric correctness (deterministic, fixed before scoring)
Compare in base units after normalizing text (commas, `$`, parentheses = negative, "million"/"billion" words, `%`).
| Component | Rule |
|---|---|
| Value | exact match after scale normalization; for rounded narrative statements, tolerance only if declared per question: default relative tolerance 0 for XBRL answers; "rounded to stated precision" allowed when the answer states its rounding and the rounded gold equals it |
| Unit/currency/scale | must match; USD vs shares vs ratio distinguished |
| Sign | must match |
| Period | FY/period end and duration (qtrs) must match the gold |
| Entity | CIK must match |
| Concept | XBRL tag equals gold tag (or the registry-declared equivalent) |
| Amendment status | filing matches the gold accession |

Error classes (mutually exclusive, in priority order): wrong company; wrong filing/period; wrong value; correct value wrong unit/scale; correct value with unsupported/invalid citation; derived calculation from unsupported operands; unsupported derived calculation (any arithmetic outside the supported contract); format only.
An answer is *numerically correct* only with zero errors above. A judge model may add context but cannot flip a numeric discrepancy.

## 4. Reported separately
mechanical citation validity (Group 5 metric M8's first half) vs independent claim support (second half). Never merged into one "citation accuracy".

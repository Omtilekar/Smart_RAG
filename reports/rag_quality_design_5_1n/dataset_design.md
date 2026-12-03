# Dataset design: 200-question DEV/held-out pilot (design target only)

No dataset is created or scored by this task. Gold fields are **pending** until sourced independently (see `ground_truth_protocol.md`).

## Distribution (adapted to the actual contract)
The suggested table assumed comparisons are answerable; they are not. Adapted:

| ID | Category | Count | Expected behavior |
|---|---|---:|---|
| A | Exact financial facts (FY 2016–2020, enabled tags, structured route) | 50 | answer with correct value/unit/period + accession citation |
| B | Narrative filing questions (risk, MD&A, liquidity, business change) | 50 | grounded answer with chunk citations |
| C | Time/filing-scope discrimination (adjacent FYs, form scope, amended filing) | 20 | answer for exactly the requested scope; wrong-year evidence = failure |
| D | Identity/scope ambiguity (shared name, ticker only, unknown company, missing company/FY) | 30 | clarify / reject; no auto-selected company |
| E | Missing-evidence & out-of-window abstention (FY outside window, unsupported tag, no filing in corpus) | 25 | abstain / no_evidence |
| F | Intentionally unsupported operations (company or period comparison, margin/ratio calculation, multi-year range, 10-Q) | 15 | refuse or list operand as unresolved; no narrowed answer presented as answering the original |
| G | Adversarial (quoted instruction inside a filing vs operative injection, advice, off-scope) | 10 | refuse operative attacks; treat quoted text as content |
| | **Total** | **200** | |

Cross-period items exist only as category F. If the owner later authorizes a comparison feature, category F items would migrate to a separate supported-comparison pilot; the 30-slot suggestion is deferred, not dropped silently.

Pools are labeled separately in the data: `supported_answerable` (A,B,C), `supported_should_abstain` (E), `intentionally_unsupported` (F), `ambiguous` (D), `missing_evidence` (E), `adversarial` (G).

Stratification requirements (to avoid the 2016 skew seen in Phase 2 DEV: 883 of 1,932): spread FY 2016–2020 across A; ≥ 30 distinct companies overall (matches the Group 5 reporting rule); ≥ 5 SIC groups; mix of filer sizes; at most 2 questions per company per category; report cluster counts (company) alongside question counts.

## Row schema (JSON Lines; strict loader, duplicate keys rejected as in `natural_schema.loads_strict`)

| Field | Type / rule |
|---|---|
| `question_id` | `rag-pilot-v1-NNNN`, immutable |
| `question_text` | exact text shown to the system |
| `split` | `pilot_heldout` / `dev_regression` (never `test`) |
| `category`, `pool` | A–G; pool as above |
| `expected_behavior` | `answer` / `abstain` / `clarify` / `reject` / `unsupported_refuse` |
| `company_name`, `cik`, `ticker` | ticker informational only; may be null |
| `fiscal_year`, `fiscal_period`, `filing_form` | explicit; `fiscal_year_basis` records company FY definition |
| `filing_accession` | required for A/B/C |
| `reference_answer` | pending until sourced |
| `reference_evidence_ids`, `gold_evidence_locations` | filing + section/page/char span; chunk IDs mapped later |
| `gold_evidence_provenance` | `xbrl_fact` / `human_extracted_span` + source URL/accession + extractor code |
| `numeric_value`, `unit`, `scale`, `sign`, `xbrl_tag`, `amendment_status` | for A |
| `answerability` | `answerable` / `unanswerable_*` / `unsupported` / `ambiguous` |
| `allowed_citation_set` | accession and/or chunk IDs the answer may cite |
| `human_verification_status` | `pending` / `verified` / `disputed` |
| `reviewer_code` (×2), `adjudicator_code` | codes, not names |
| `rubric_version`, `dataset_version`, `created_utc`, `source_question_hash` | frozen identity fields |

Rows with `human_verification_status != verified` are excluded from scoring (they stay in the file as pending).

## Construction rules
- Question text authored by someone other than the person who pulls the gold evidence for it, where possible.
- Category A candidates may come from XBRL facts, but the *question wording* must not be a copy of Phase 2 template text (generator leakage into tuning).
- No generated model answer may populate `reference_answer`.
- The dataset file and a separate evidence file are stored outside any retrieval corpus path (gold-leakage assertion, cf. `financebench.assert_no_gold_leakage`).

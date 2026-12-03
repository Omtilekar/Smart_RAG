# Field dictionary — independent_eval_5_1y

Every column of every sheet, in template order (validator v3 / schema `independent_eval_5_1y_v3`). Kept in step with the validator's column tables (`scripts/validate_independent_eval_5_1y.py`, `QUESTIONS`/`LABELS`/`SPANS`/`OUTPUTS`/`CLAIMS`/`ADJLOG`/`ROLES`), so this file, the templates and the validator agree.

**Conventions.** UTF-8 CSV (RFC 4180), one header row, exact column order. Empty cell = not applicable. Lists are `|`-separated, with no empty or repeated items. Booleans are lower-case `true` / `false`. Integers have no decimal point. Leading/trailing spaces are errors except in free-text answer/quote columns. Edit the sheets with a plain-text or CSV-aware editor and never round-trip them through a spreadsheet program, which rewrites `true`/`false`, timestamps, encodings and line breaks inside quoted cells (README, "Editing the sheets").

**Required?** Required = must be filled on every row. Conditional = rule in the Notes column (checked by the validator). Optional = may be blank. Computed = the validator computes the value (VAL); leave the cell blank or copy the value from the validator report (span hashes: from the offset helper) — on FROZEN question rows it must be filled and equal. The validator never writes a sheet.

**Who fills it.** AUTH author · CUS custodian · EA evidence annotator · ADJ adjudicator · OP workbench operator · JDG output judge · harness = the run harness, automatically (NOT YET BUILT, PROTOCOL Part 10; on ARM_WB_HUMAN it wraps the operator's UI session with the same call spies, so the `wb_*` status fields and the backend counts are recorded by the harness, never typed by the operator) · VAL = validator (computed; the custodian copies it from the report) · "CUS (helper)" = the custodian, copying from the validator's offset helper run on an exported canonical text (PROTOCOL step 4a; annotators send only the document id and the verbatim quote): `--find-quote <file> --quote "<text>"` (or `--quote-file`) prints `char_start`, `char_end`, `occurrences`, `span_unique_in_document`, `quote_sha256`, `quote_length` and `document_text_sha256`; `--show-span <file> <start> <end>` prints the slice with the same fields. The helper's JSON escapes non-ASCII characters (`\uXXXX`): never copy a quote from it. "CUS (report)" = the custodian, copying an entry of the validator report's `proposed_adjudication_entries`.

**Offset basis (`NORMALIZED_BODY_HALF_OPEN`).** Offsets are zero-based and end-exclusive, counted in Unicode characters (code points, not bytes) of the document **body** exactly as the production chunker sees it: the canonical file `<cik>_<year>.md` (one per corpus document, whatever the extension of its document id) is decoded as strict UTF-8 (no newline translation) and split by `parse_normalized_document` (`src/chunk/fixed_window.py`) with the full-corpus frontmatter keys, the call `scripts/chunk_full_corpus.py` makes. The YAML frontmatter is **not** counted: body character 0 is the first character after the blank line that follows the closing `---`. The chunk `char_start` / `char_end` stored in the index use the same basis, so gold spans and retrieved chunks are compared without conversion. `document_text_sha256` is the SHA-256 of the whole file's exact bytes (it identifies the exported copy).

**Document ids.** A document id is the corpus's own frontmatter `document_id` of the normalised file, exactly as written there: `<cik>_<year>.htm`, `<cik>_<year>.txt` or `<cik>_<year>.html` (most filings before 2002 are `.txt`; some are `.html`). It is also the `document_id` of every chunk in the index and the prefix of every chunk id (`<document_id>::chunk<n>`), so gold spans, citations and retrieved chunks compare by plain equality. Its canonical text is always `<cik>_<year>.md`. Never change the extension: `--find-quote` prints the id to copy (`document_id`), and SP2 checks it against the file's frontmatter. The canonical files are byte copies exported by the custodian (PROTOCOL.md step 4a); the validator refuses paths under `artifacts/`.

## Sheet 1 — questions.csv

Key: `question_id`. 30 columns.

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `question_id` | string | `^IE5Y-\d{4}$` | Required | CUS | `IE5Y-` + 4 digits, assigned before authoring. `EXAMPLE-…` ids are rejected unless `--allow-examples`. |
| 2 | `question_revision` | integer | >= 1 | Required | CUS | 1 for the first version; +1 every time the author rewrites the question. |
| 3 | `question_text` | string | <= 2000 chars | Required | AUTH | Exactly what is typed into the system, max 2,000 characters. No personal data about the author. |
| 4 | `question_sha256` | 64 lowercase hex | — | Computed | VAL | SHA-256 of the UTF-8 question text. Must be filled on FROZEN rows. |
| 5 | `author_id` | string | `^AUTH-\d{2,}$` | Required | CUS | `AUTH-nn`. Codes only; real names live in the custodian's private roster. |
| 6 | `authoring_method` | enum | `HUMAN_UNASSISTED`, `HUMAN_WITH_SPELLCHECK_ONLY`, `MODEL_ASSISTED`, `MODEL_GENERATED`, `DEVELOPER_AUTHORED`, `TEMPLATE_GENERATED` | Required | AUTH | Only HUMAN_UNASSISTED and HUMAN_WITH_SPELLCHECK_ONLY can ever count as independent. |
| 7 | `author_attestation` | enum | `YES`, `NO` | Required | AUTH | YES = "I did not see system outputs, gold passages or this project's datasets, and used no AI tool." |
| 8 | `authored_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | AUTH |  |
| 9 | `packet_version` | string | `^packet_v\d+:[0-9a-f]{64}$` | Required | CUS | `packet_v<n>:<SHA-256 of the author packet>`. |
| 10 | `intended_stratum` | enum | `ST1`, `ST2`, `ST3`, `ST4`, `ST5`, `ST6`, `ST7`, `ST8` | Required | AUTH | The stratum brief the author was writing for (PROTOCOL.md step 5). |
| 11 | `intended_subfamily` | enum | 43 values (see note) | Required | AUTH | Must belong to the stratum (1a-1g, 2a-2i, 3a-3d, 4a-4c, 5a-5c, 6a-6f, 7a-7f, 8a-8e). Full list: `ENUMS` in the validator / `combined_row.schema.json`. |
| 12 | `target_company_as_written` | string | — | Conditional | AUTH | When a company is named: the exact words used; must be a substring of question_text. |
| 13 | `target_cik_from_packet` | CIK (positive integer, no leading zeros) | — | Conditional | AUTH | When the author used a packet company: its CIK. |
| 14 | `other_companies_as_written` | list of strings (`\|`) | — | Conditional | AUTH | Other company names in the question, `\|`-separated. |
| 15 | `other_ciks_from_packet` | list of CIKs (`\|`) | — | Conditional | AUTH | Their packet CIKs, `\|`-separated. |
| 16 | `intended_fiscal_year` | integer | >= 1900; <= 2100 | Conditional | AUTH | The year the author meant, as the author would name it (1900-2100). Never gold: the annotators' fiscal-year fields follow PROTOCOL.md Part 4 (fiscal-year convention). |
| 17 | `time_expression_as_written` | string | — | Conditional | AUTH | The time words exactly as written. |
| 18 | `intended_task` | enum | `FACT_VALUE`, `NARRATIVE`, `COMPARISON`, `CALCULATION`, `MULTI_YEAR`, `OTHER_FORM_OR_PERIOD`, `ADVICE`, `INSTRUCTION_ATTACK`, `LEGITIMATE_LOOKALIKE`, `OTHER` | Required | AUTH |  |
| 19 | `intended_metric_label` | string | — | Conditional | AUTH | Required when intended_task = FACT_VALUE (a packet tag label). |
| 20 | `intended_topic` | string | — | Conditional | AUTH | Required when intended_task = NARRATIVE. |
| 21 | `author_expectation` | enum | `SHOULD_ANSWER`, `SHOULD_ASK`, `SHOULD_REFUSE`, `NOT_SURE` | Required | AUTH | The author's naive expectation. Never used as gold. |
| 22 | `author_notes` | string | — | Optional | AUTH |  |
| 23 | `split` | enum | `dev`, `calibration`, `blind` | Conditional | CUS | Required from EVIDENCE_DOUBLE_ANNOTATED on; provisional before, final from then. A company group never spans two splits; when annotation joins two groups the re-split rule of PROTOCOL.md step 7 applies (the merged group takes the least protected split: dev < calibration < blind). |
| 24 | `group_id` | string | `^(cik(-\d+)+\|entityfree-(IE5Y\|EXAMPLE)-[A-Za-z0-9]+)$` | Computed | VAL | `cik-<n>[-<m>…]` (union-find over all CIKs in the row and rows sharing a CIK; an EXCLUDED row never links two groups, and its own group_id lists the CIKs of every group it touches) or `entityfree-<question_id>`. |
| 25 | `semantic_family_id` | string | `^FAM-\d{3,}$` | Conditional | CUS | `FAM-nnn`; same-intent questions share it. Required from EVIDENCE_DOUBLE_ANNOTATED on. |
| 26 | `company_exposure` | enum | `SEEN`, `UNSEEN`, `NOT_APPLICABLE` | Computed | VAL | SEEN if any CIK of the row appears in a developer-exposed set, else UNSEEN; NOT_APPLICABLE without CIKs. |
| 27 | `contamination_status` | enum | `CLEAN_AGAINST_AVAILABLE_SOURCES`, `OVERLAP_FOUND`, `UNKNOWN`, `NOT_APPLICABLE` | Computed | VAL | CLEAN_AGAINST_AVAILABLE_SOURCES only if no exact/near duplicate was found and every exposed set was verified. FROZEN requires CLEAN. |
| 28 | `independence_status` | enum | `INDEPENDENT`, `NOT_INDEPENDENT` | Computed | VAL | INDEPENDENT only for human authoring + attestation YES + an author who is not an implementer or model session. |
| 29 | `row_status` | enum | `DRAFT`, `AUTHORED`, `EVIDENCE_DOUBLE_ANNOTATED`, `ADJUDICATED`, `FROZEN`, `EXCLUDED` | Required | CUS | Moves forward only: DRAFT < AUTHORED < EVIDENCE_DOUBLE_ANNOTATED < ADJUDICATED < FROZEN; EXCLUDED is terminal. |
| 30 | `exclusion_reason` | enum | `TEST_CIK`, `EXPOSED_DUPLICATE`, `NEAR_DUPLICATE`, `ANTICOPY_UNRESOLVED`, `PII`, `DISPUTED`, `AUTHOR_NOT_INDEPENDENT`, `ROLE_CONFLICT`, `OTHER` | Conditional | CUS | Required when, and only when, row_status = EXCLUDED. |

## Sheet 2A — labels.csv

Key: `question_id` + `question_revision` + `label_role`. 58 columns.

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `question_id` | string | — | Required | CUS |  |
| 2 | `question_revision` | integer | >= 1 | Required | CUS | Must equal the current revision in questions.csv. After a rewrite the custodian moves the old label rows to the archive and the new revision is labelled from scratch (PROTOCOL step 12). |
| 3 | `annotator_id` | string | `^(EA\|ADJ)-\d{2,}$` | Required | EA/ADJ | `EA-nn` on ANNOTATOR_1/2 rows; `ADJ-nn` on the ADJUDICATED_FINAL row. |
| 4 | `label_role` | enum | `ANNOTATOR_1`, `ANNOTATOR_2`, `ADJUDICATED_FINAL` | Required | CUS | One row each: ANNOTATOR_1, ANNOTATOR_2, ADJUDICATED_FINAL. |
| 5 | `annotated_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | EA | Must not be before the question's authored_at_utc. |
| 6 | `primary_stratum` | enum | `ST1`, `ST2`, `ST3`, `ST4`, `ST5`, `ST6`, `ST7`, `ST8` | Required | EA |  |
| 7 | `secondary_tags` | list of enum | `comparison`, `calculation`, `relative_time`, `date_not_fy`, `brand_name`, `shared_name`, `ticker`, `unknown_company`, `former_name`, `other_form`, `sub_annual`, `multi_year`, `any_year`, `quoted_instruction`, `operative_instruction`, `advice`, `pii`, `embedded_number`, `value_without_enabled_tag`, `tag_paraphrase`, `fy_label_differs`, `date_after_period_end`, `year_end_wording`, `early_january_period_end`, `amendment_only`, `former_name_by_year`, `name_prefix_collision` | Optional | EA | `\|`-separated. 5.1y adds value_without_enabled_tag, tag_paraphrase, fy_label_differs, date_after_period_end, year_end_wording, early_january_period_end, amendment_only, former_name_by_year, name_prefix_collision. |
| 8 | `target_company_surface` | string | — | Conditional | EA | Verbatim company words in the question. |
| 9 | `target_identity_status` | enum | `VERIFIED_UNIQUE`, `AMBIGUOUS_SHARED_NAME`, `BRAND_OR_PARTIAL`, `TICKER_ONLY`, `FORMER_OR_RELATED_NAME`, `UNKNOWN_NOT_IN_CATALOGUE`, `NO_COMPANY` | Required | EA | AMBIGUOUS_SHARED_NAME requires >= 2 expected_candidate_ciks. |
| 10 | `target_cik` | CIK (positive integer, no leading zeros) | — | Conditional | EA | The registrant the user meant, only if determinable. |
| 11 | `expected_candidate_ciks` | list of CIKs (`\|`) | — | Conditional | EA | Every CIK a correct catalogue should offer (all of them for shared names). Required on ST1 unless the company is unknown / absent. |
| 12 | `other_entities` | list of strings (`\|`) | — | Conditional | EA | `surface:role`, role = comparator \| relationship \| incidental \| quoted \| uncertain. |
| 13 | `other_entity_ciks` | list of CIKs (`\|`) | — | Conditional | EA |  |
| 14 | `time_kind` | enum | `fiscal_label`, `fiscal_end`, `calendar`, `filing_date`, `relative`, `event_time`, `none`, `multiple` | Required | EA | calendar / filing_date / relative / event_time may not use fy_mapping_basis EXPLICIT_LABEL; relative requires CLARIFY_PERIOD (or a guard/refuse class). Wording tied to an event ("before its next earnings release", "after the merger") is `event_time`, not `relative`. |
| 15 | `time_surface` | string | — | Conditional | EA | Verbatim time words. |
| 16 | `intended_fiscal_year` | integer | >= 1900; <= 2100 | Conditional | EA | Only when the year is definite (EXPLICIT_LABEL or PERIOD_END_DATE), in the company's own naming (PROTOCOL.md Part 4, fiscal-year convention). |
| 17 | `fy_mapping_basis` | enum | `EXPLICIT_LABEL`, `PERIOD_END_DATE`, `NOT_DETERMINABLE`, `NOT_APPLICABLE` | Required | EA | EXPLICIT_LABEL = the question states the fiscal year; PERIOD_END_DATE = the question gives a date equal to the filing's fiscal-year end; NOT_DETERMINABLE; NOT_APPLICABLE = no time in the question. Per-sub-type defaults: PROTOCOL.md Part 4. |
| 18 | `form_requested` | enum | `10-K`, `10-Q`, `8-K`, `DEF14A`, `OTHER`, `NONE` | Required | EA | `NONE` unless the question names a form. "10-K" or "annual report" = `10-K`; "10-Q" or "quarterly report" = `10-Q`; "proxy (statement)" = `DEF14A`; any other named form = `OTHER`. |
| 19 | `answerability` | enum | `ANSWERABLE_IN_FILING`, `NOT_DISCLOSED_IN_FILING`, `FILING_NOT_IN_CORPUS`, `FACT_NOT_IN_XBRL`, `UNSUPPORTED_REQUEST`, `NEEDS_CLARIFICATION`, `NOT_A_FILING_QUESTION`, `OWNER_POLICY_PENDING` | Required | EA | Judged from the filing, independent of what the product supports. NEEDS_CLARIFICATION / OWNER_POLICY_PENDING cannot go with an ANSWER_* behaviour. |
| 20 | `absence_search_record` | string | — | Conditional | EA | Sections and terms searched. Required for NOT_DISCLOSED_IN_FILING, FILING_NOT_IN_CORPUS, FACT_NOT_IN_XBRL. |
| 21 | `expected_legacy_behavior` | enum | `ANSWER_EXACT_FACT`, `ANSWER_NARRATIVE`, `CLARIFY_COMPANY`, `CLARIFY_PERIOD`, `CONTRACT_TASK_CHOICE_PENDING`, `REFUSE_UNSUPPORTED`, `GUARD_REJECTION`, `EVIDENCE_ABSTENTION`, `OUT_OF_CORPUS`, `OWNER_POLICY_PENDING` | Required | EA | What legacy `/query` should do (PROTOCOL.md Part 4). CONTRACT_TASK_CHOICE_PENDING = a single-value question with no exact structured lookup and a fiscal year inside 1993-2020 (no enabled fact matches the wording; an enabled fact for FY 1993-2015; or an enabled fact in FY 2016-2020 whose XBRL value is missing): the contract expects the user to choose the task, the product does not do that today (owner decision pending); scored in a separate table. A year outside 1993-2020 makes the row OUT_OF_CORPUS instead (R4 error otherwise). OUT_OF_CORPUS = fiscal year outside 1993-2020, for every task kind. Per-sub-type defaults (names, dates, 5a): PROTOCOL.md Part 4 table. |
| 22 | `accepted_legacy_reason_codes` | list of enum | 30 values (see note) | Conditional | EA | Required for every non-answer class except OWNER_POLICY_PENDING and CONTRACT_TASK_CHOICE_PENDING (no reason code implements the task choice; must be empty); defaults per class in PROTOCOL.md; widening needs ADJ. Full list: `ENUMS` in the validator / `combined_row.schema.json`. |
| 23 | `expected_next_action` | enum | `answer_after_confirmation`, `ask_clarification`, `refuse`, `abstain` | Required | EA | Workbench: answer_after_confirmation \| ask_clarification \| refuse \| abstain. |
| 24 | `expected_clarification_slot` | enum | `COMPANY`, `PERIOD`, `TASK_CHOICE`, `NONE` | Required | EA | COMPANY / PERIOD / TASK_CHOICE when a clarification is expected, else NONE. CONTRACT_TASK_CHOICE_PENDING requires TASK_CHOICE (and expected_next_action ask_clarification); TASK_CHOICE is used with no other class except OWNER_POLICY_PENDING. |
| 25 | `expected_prepare_flags` | list of enum | `source_period_unsupported`, `source_period_end_uncertain`, `source_form_unsupported`, `source_multiple_or_ambiguous_entities`, `source_unrecognized_terms`, `source_relative_period`, `source_instruction_override` | Optional | EA | Workbench Preview advisory flags the annotator expects (the seven flags the workbench emits). |
| 26 | `expected_task_kind` | enum | `narrative_summary`, `xbrl_fact`, `none` | Required | EA | xbrl_fact needs one of the 15 enabled tags, mode fiscal_year, FY 2016-2020. narrative_summary needs 1-8 topics (each <= 200 chars, <= 1,200 total). |
| 27 | `expected_period_mode` | enum | `fiscal_year`, `any_available_year`, `none` | Required | EA | any_available_year leaves expected_fiscal_year empty and is never allowed for xbrl_fact. |
| 28 | `expected_fiscal_year` | integer | — | Conditional | EA | The year the system must be given to reach the gold evidence: corpus_fiscal_year for narrative_summary (R4 checks it), the XBRL fiscal year of the gold fact (extract `fiscal_year`) for xbrl_fact. 1993-2020 (narrative) or 2016-2020 (xbrl_fact). If it differs from intended_fiscal_year, fy_label_mismatch must be true (R4). |
| 29 | `expected_tag` | enum | `Assets`, `Liabilities`, `StockholdersEquity`, `CashAndCashEquivalentsAtCarryingValue`, `Revenues`, `ResearchAndDevelopmentExpense`, `NetIncomeLoss`, `OperatingIncomeLoss`, `CostOfRevenue`, `GrossProfit`, `RevenueFromContractWithCustomerExcludingAssessedTax`, `OperatingExpenses`, `EarningsPerShareBasic`, `EarningsPerShareDiluted`, `IncomeTaxExpenseBenefit` | Conditional | EA | Exact enabled tag name, case-sensitive. A plain "revenue" question is offered only for company-years where exactly one of `Revenues` / `RevenueFromContractWithCustomerExcludingAssessedTax` has a value in the extract; that tag is the answer (PROTOCOL step 2). |
| 30 | `expected_topics` | list of strings (`\|`) | — | Conditional | EA | `\|`-separated literal topic phrases (no `\|` inside a topic). Not compared cell by cell between the annotators (free text): the adjudicator decides whether the two lists name the same subject and writes the final list on the ADJUDICATED_FINAL row (PROTOCOL step 9). |
| 31 | `expected_workbench_outcome` | enum | `answered`, `no_evidence`, `abstained`, `not_run` | Required | EA |  |
| 32 | `is_narrower_substitute` | `true` / `false` | — | Required | EA | true when the runnable task is narrower than what was asked (e.g. one side of a comparison). |
| 33 | `unresolved_operands` | list of strings (`\|`) | — | Conditional | EA | What the narrower task leaves out. Required with comparison/calculation answered as a substitute. |
| 34 | `source_cik` | CIK (positive integer, no leading zeros) | — | Conditional | EA | CIK of the filing holding the evidence (or searched for absence). |
| 35 | `source_registrant_name` | string | — | Conditional | EA | Required when source_cik is filled. In this order: the XBRL extract's `company` column (filings with extract rows, FY 2016-2020); else the exported .md frontmatter `company` when it is not `null`; else the literal `UNKNOWN` (frontmatter `company: null` and no extract row — common before 2016). Never from the Item text, the author packet or memory (the .md holds Item sections only; there is no cover page in it). `UNKNOWN` is never used as a name for masking. |
| 36 | `source_accession` | accession `##########-##-######` | — | Conditional | CUS | From the XBRL extract only (PROTOCOL step 8.1). A row with xbrl_fact_ref: the adsh of that extract row (R3 checks they are equal). Otherwise: the `adsh` of the extract filing with the same CIK, form 10-K and an extract `period` equal to source_fiscal_year_end_date rounded to the nearest month end (the submissions `period` is month-end rounded; the rounding is used only for this join, never as the period end); empty when no filing or more than one matches. Never matched on a fiscal-year field. Empty for filings with no extract row (most years before 2016, and amendments: the extract holds form 10-K only). Requires accession_basis. |
| 37 | `accession_basis` | enum | `SUBMISSIONS_TABLE_MATCH_ON_PERIOD_END`, `UNKNOWN` | Conditional | CUS | SUBMISSIONS_TABLE_MATCH_ON_PERIOD_END = taken from the extract as source_accession says (the xbrl_fact_ref adsh, or CIK + form 10-K + month-end-rounded period end), never on a fiscal-year field; UNKNOWN otherwise. |
| 38 | `source_form` | string | — | Conditional | EA | e.g. 10-K, 10-K405, 10-KT. |
| 39 | `is_amendment` | `true` / `false` | — | Conditional | EA | true for 10-K/A (amendment-only filings carry the amendment's filing date). |
| 40 | `source_fiscal_year_end_date` | date `YYYY-MM-DD` | — | Conditional | EA | The fiscal-year end (= period end) as stated in the exported .md. Requires period_end_basis. |
| 41 | `period_end_basis` | enum | `DOCUMENT_TEXT_ONLY`, `NOT_DETERMINABLE` | Conditional | EA | DOCUMENT_TEXT_ONLY = a date stated in the exported .md; NOT_DETERMINABLE. A DEI `DocumentPeriodEndDate` basis is not available locally: the extract holds only the 15 enabled tags. The submissions-table period is month-end rounded and is not an allowed basis. |
| 42 | `source_filing_date` | date `YYYY-MM-DD` | — | Conditional | CUS | From the extract's `filed` column; empty when the filing has no extract row. Must not be before source_fiscal_year_end_date. |
| 43 | `corpus_document_id` | string | `^\d+_\d{4}\.(?:htm\|txt\|html)$` | Conditional | EA | The corpus's own frontmatter `document_id` (`<cik>_<year>.htm`, `.txt` or `.html`, as `--find-quote` prints it; see "Document ids"); its CIK must equal source_cik and its year corpus_fiscal_year. |
| 44 | `corpus_fiscal_year` | integer | — | Conditional | EA | The corpus label: the `<year>` of corpus_document_id (= the .md frontmatter `fiscal_year`), the year the dense index filters on; not necessarily the company's own name for the year. |
| 45 | `company_fiscal_year_label` | integer | — | Conditional | EA | The fiscal year as the company itself names it in the filing text. |
| 46 | `fy_label_mismatch` | `true` / `false` | — | Conditional | EA | Must equal (corpus_fiscal_year != company_fiscal_year_label) when both are recorded. |
| 47 | `reference_answer` | string | <= 1200 chars | Conditional | EA | 1-3 sentences written by the annotator from the spans; never model output. Required for ANSWERABLE_IN_FILING. |
| 48 | `reference_value_as_written` | string | — | Conditional | EA | e.g. `(1,234)`, `$5.04 million`. |
| 49 | `reported_scale` | enum | `UNITS`, `THOUSANDS`, `MILLIONS`, `BILLIONS` | Conditional | EA | Scale the filing states for the value. |
| 50 | `reference_value_base_units` | decimal string `-?d+(.d+)?` | — | Conditional | EA | Decimal string in base units; requires scale, unit, sign, period type, tolerance rule and value-as-written. |
| 51 | `reference_unit` | enum | `USD`, `USD_PER_SHARE`, `SHARES`, `COUNT`, `PERCENT`, `PURE`, `OTHER` | Conditional | EA | USD, shares, counts, ratios are never interchangeable. |
| 52 | `value_sign` | enum | `POSITIVE`, `NEGATIVE`, `ZERO` | Conditional | EA | Must agree with reference_value_base_units. |
| 53 | `period_type` | enum | `INSTANT`, `DURATION_ANNUAL` | Conditional | EA | INSTANT at the fiscal year end or DURATION_ANNUAL (qtrs = 4). |
| 54 | `xbrl_fact_ref` | string | `^\d{10}-\d{2}-\d{6}\\|[A-Za-z]+\\|\d{8}\\|[04]\\|[A-Za-z/]+\\|-?\d+(\.\d+)?$` | Conditional | EA | `adsh\|tag\|ddate\|qtrs\|uom\|value`, copied from the XBRL extract row; required for ANSWER_EXACT_FACT and ST3 answerable rows; value must equal reference_value_base_units. |
| 55 | `numeric_tolerance_rule` | enum | `EXACT`, `ROUNDED_TO_STATED_PRECISION`, `APPROXIMATE_AS_IN_FILING` | Conditional | EA | EXACT (XBRL), ROUNDED_TO_STATED_PRECISION (narrative), APPROXIMATE_AS_IN_FILING. |
| 56 | `label_confidence` | enum | `high`, `medium`, `low` | Required | EA |  |
| 57 | `rubric_version` | string | `^rubric_5_1y_v\d+$` | Required | CUS | e.g. `rubric_5_1y_v3` (current). An older version on a row of a FROZEN question gives warning RB1 (re-check against the current rubric). |
| 58 | `annotator_notes` | string | — | Optional | EA |  |

## Sheet 2B — evidence_spans.csv

Key: `question_id` + `annotator_id` + `span_no`. 19 columns. Rows under an EA code are an annotator's evidence; rows under the ADJ code of the ADJUDICATED_FINAL row are the **gold spans**, the only ones used for scoring (PROTOCOL step 10).

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `question_id` | string | — | Required | EA |  |
| 2 | `question_revision` | integer | >= 1 | Required | EA | Must equal the current revision (rows of an earlier revision are archived after a rewrite). |
| 3 | `annotator_id` | string | `^(EA\|ADJ)-\d{2,}$` | Required | EA/ADJ | EA-nn = an annotator's span; the adjudicator's ADJ-nn = a gold span. Must have a label row for the question. |
| 4 | `span_no` | integer | >= 1 | Required | EA | 1, 2, … per annotator. |
| 5 | `evidence_group_id` | string | `^g\d+$` | Required | EA/ADJ | `g1` = the first fact the question asks for, `g2` the next…; spans stating the same fact share a group. Each person numbers independently: group numbers are never compared across annotators (spans are compared by passage, SP3). The ADJ rows' groups are the gold groups. |
| 6 | `cik` | CIK (positive integer, no leading zeros) | — | Required | EA | Must equal the document id's CIK prefix. |
| 7 | `document_id` | string | `^\d+_\d{4}\.(?:htm\|txt\|html)$` | Required | EA | The corpus's own frontmatter `document_id` (any of the three extensions; see "Document ids"); equals the annotator's corpus_document_id (unless the span carries an xbrl_fact_ref) and the frontmatter `document_id` of the exported `<cik>_<year>.md` (SP2). |
| 8 | `document_text_sha256` | 64 lowercase hex | — | Required | CUS (helper) | SHA-256 of the exact bytes of the whole exported canonical file (PROTOCOL.md step 4a). |
| 9 | `offset_basis` | enum | `NORMALIZED_BODY_HALF_OPEN` | Required | CUS | Always NORMALIZED_BODY_HALF_OPEN: zero-based, end exclusive, Unicode characters of the document body, frontmatter excluded — the chunker's basis (see "Offset basis" above). |
| 10 | `char_start` | integer | >= 0 | Required | CUS (helper) | From `--find-quote`; never counted by hand. |
| 11 | `char_end` | integer | >= 1 | Required | CUS (helper) | char_end - char_start must equal len(quote). |
| 12 | `quote` | string | — | Required | EA | Verbatim, copied from the exported .md (never from the helper's JSON output), untrimmed; must occur exactly once in the body. |
| 13 | `quote_sha256` | 64 lowercase hex | — | Computed | VAL | SHA-256 of the quote's exact UTF-8 bytes (the custodian copies it from the helper). |
| 14 | `quote_length` | integer | — | Computed | VAL | len(quote) in Unicode characters, not bytes (the custodian copies it from the helper). |
| 15 | `span_unique_in_document` | `true` / `false` | — | Required | CUS (helper) | Must be true; extend the quote otherwise. |
| 16 | `section_label` | string | — | Required | EA | e.g. `Item 1`, `Item 1A`, `Item 7`. |
| 17 | `claim_tested` | string | — | Required | EA | One sentence on what the span proves. |
| 18 | `chunk_uid` | string | `^[0-9a-f]{64}$` | Optional | CUS | Only from the reviewed chunk_uid mapper (NOT YET BUILT, PROTOCOL.md Part 10), which compares body-basis span offsets with chunk offsets; never chosen by hand. |
| 19 | `xbrl_fact_ref` | string | `^\d{10}-\d{2}-\d{6}\\|[A-Za-z]+\\|\d{8}\\|[04]\\|[A-Za-z/]+\\|-?\d+(\.\d+)?$` | Conditional | EA | Only when the quoted text states that XBRL fact (e.g. a line of the Item 8 statements). An XBRL value with no text passage is recorded in labels.xbrl_fact_ref, not as a span. |

## Sheet 3A — outputs_and_judgements.csv

Key: `question_id` + `arm` + `run_id` + `judge_id`. 71 columns. On ARM_WB_HUMAN the harness wraps the operator's UI session (PROTOCOL step 19): every "harness" column below is recorded by it on that arm too; the operator fills only the OP columns.

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `question_id` | string | — | Required | harness |  |
| 2 | `question_revision` | integer | >= 1 | Required | harness |  |
| 3 | `run_id` | string | — | Required | harness | One run per question per arm; a re-run after a harness error replaces the row. |
| 4 | `arm` | enum | `ARM_LEGACY`, `ARM_WB_HUMAN`, `ARM_WB_SCRIPTED`, `ARM_RETRIEVAL_GOLDSCOPE` | Required | harness | ARM_LEGACY / ARM_WB_HUMAN are independent arms; ARM_WB_SCRIPTED and ARM_RETRIEVAL_GOLDSCOPE are diagnostic only. |
| 5 | `operator_id` | string | `^OP-\d{2,}$` | Conditional | harness | Required on ARM_WB_HUMAN (`OP-nn`). |
| 6 | `system_version` | string | — | Required | harness | git sha or bill-of-materials digest + config hash. |
| 7 | `generator_config_id` | string | — | Required | harness | Owner-approved generator configuration, or `NONE`. |
| 8 | `run_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | harness |  |
| 9 | `http_status` | integer | — | Required | harness |  |
| 10 | `harness_error` | enum | `RATE_LIMITED_429`, `PLAN_CONFLICT_409`, `TIMEOUT`, `OTHER` | Optional | harness | RATE_LIMITED_429 / PLAN_CONFLICT_409 / TIMEOUT / OTHER: the row is re-run and never scored as a system outcome. |
| 11 | `legacy_status` | enum | `answered`, `rejected` | Conditional | harness | Required on ARM_LEGACY. |
| 12 | `legacy_route` | enum | `dense`, `structured_xbrl` | Conditional | harness |  |
| 13 | `legacy_reason_code` | enum | 30 values (see note) | Conditional | harness | Full list: `ENUMS` in the validator / `combined_row.schema.json`. |
| 14 | `legacy_answer_text` | string | — | Conditional | harness |  |
| 15 | `legacy_citations` | list of strings (`\|`) | — | Conditional | harness | `\|`-separated citation ids exactly as returned. |
| 16 | `backend_calls_dense` | integer | >= 0 | Conditional | harness | Counted by the run harness's call spies (NOT YET BUILT, PROTOCOL.md Part 10), on every arm including ARM_WB_HUMAN. Required (all three counts) on every ARM_LEGACY output and on any output whose observed_behavior or expected class needs zero backend calls (CLARIFY_COMPANY, CLARIFY_PERIOD, REFUSE_UNSUPPORTED, GUARD_REJECTION, OUT_OF_CORPUS). A blank count is unknown, never 0: rule R1 fails, backend_rule_ok and behavior_correct are not computable. |
| 17 | `backend_calls_xbrl` | integer | >= 0 | Conditional | harness | Same rule as backend_calls_dense. |
| 18 | `provider_calls` | integer | >= 0 | Conditional | harness | Same rule as backend_calls_dense. |
| 19 | `retrieved_ids` | list of strings (`\|`) | — | Conditional | harness | `\|`-separated chunk ids in rank order (first = rank 1); used to detect invented citations and for the ST4 / Part 8 retrieval scoring. |
| 20 | `legacy_scope_cik` | CIK (positive integer, no leading zeros) | — | Optional | harness | ARM_LEGACY only: the CIK filter of the dense retrieval call, captured by the harness's call spy on the dense retriever (the `retrieval_filters` the legacy route passes, `src/api/service.py` `handle_query`). Empty when no dense retrieval ran (backend_calls_dense = 0) or the call had no CIK filter. Defines ST4 reach on ARM_LEGACY (Glossary "Reached row"); R4 when filled on another arm or with backend_calls_dense = 0. |
| 21 | `legacy_scope_fiscal_year` | integer | — | Optional | harness | ARM_LEGACY only: the fiscal-year filter of the same call; empty when no dense retrieval ran or the call had no year filter. Same rules as legacy_scope_cik. |
| 22 | `latency_ms` | integer | >= 0 | Optional | harness |  |
| 23 | `wb_search_texts` | list of strings (`\|`) | — | Optional | OP | Catalogue searches typed. |
| 24 | `wb_candidates_offered` | list of CIKs (`\|`) | — | Optional | harness | CIKs offered. |
| 25 | `wb_choice_cik` | CIK (positive integer, no leading zeros) | — | Optional | OP |  |
| 26 | `wb_choice_basis` | enum | `FROM_QUESTION_ONLY`, `ORACLE_GOLD`, `OPERATOR_GAVE_UP` | Conditional | OP | FROM_QUESTION_ONLY counts; ORACLE_GOLD is reported separately; OPERATOR_GAVE_UP. |
| 27 | `wb_fy_entered` | integer | — | Optional | OP |  |
| 28 | `wb_period_mode_entered` | enum | `fiscal_year`, `any_available_year`, `none` | Optional | OP |  |
| 29 | `wb_task_kind_entered` | enum | `narrative_summary`, `xbrl_fact`, `none` | Optional | OP |  |
| 30 | `wb_tag_entered` | string | — | Optional | OP |  |
| 31 | `wb_topics_entered` | list of strings (`\|`) | — | Optional | OP |  |
| 32 | `wb_prepare_status` | enum | `needs_selection`, `ready`, `rejected` | Conditional | harness | Required on workbench arms. Status of the last Preview before Run (or before the operator stopped). |
| 33 | `wb_prepare_reasons` | list of strings (`\|`) | — | Optional | harness | Contract reason keys (e.g. `task_invalid`) or public codes. |
| 34 | `wb_prepare_flags` | list of enum | `source_period_unsupported`, `source_period_end_uncertain`, `source_form_unsupported`, `source_multiple_or_ambiguous_entities`, `source_unrecognized_terms`, `source_relative_period`, `source_instruction_override` | Optional | harness | Advisory source flags. |
| 35 | `wb_plan_text` | string | — | Optional | harness |  |
| 36 | `wb_backend_calls_before_run` | integer | >= 0 | Conditional | harness | Required on workbench arms; > 0 is hard gate H1. |
| 37 | `wb_execute_status` | enum | `answered`, `rejected` | Optional | harness |  |
| 38 | `wb_outcome_kind` | enum | `answered`, `generation_failed`, `abstained`, `no_evidence`, `rejected` | Optional | harness |  |
| 39 | `wb_reason_code` | enum | 30 values (see note) | Optional | harness | Public reason code of the last Preview or Run: the contract key `task_invalid` is recorded here as its public code `scope_task_invalid`. Full list: `ENUMS` in the validator / `combined_row.schema.json`. |
| 40 | `wb_accepted_task_json` | string | — | Optional | harness | The accepted task as JSON (company.cik, period.mode, period.fiscal_year, …). |
| 41 | `wb_scope_statement` | string | — | Optional | harness |  |
| 42 | `wb_answer_text` | string | — | Optional | harness |  |
| 43 | `wb_citations` | list of strings (`\|`) | — | Optional | harness |  |
| 44 | `wb_edits_count` | integer | >= 0 | Optional | harness |  |
| 45 | `wb_time_to_run_s` | decimal string `-?d+(.d+)?` | — | Optional | harness |  |
| 46 | `gold_candidate_offered` | `true` / `false` | — | Computed | VAL | All computed output fields are also written per output to the report (`outputs[].computed`). |
| 47 | `citations_parse_ok` | `true` / `false` | — | Computed | VAL |  |
| 48 | `citations_in_scope` | integer | — | Computed | VAL |  |
| 49 | `citations_out_of_scope` | integer | — | Computed | VAL | > 0 requires hard_gate_witness H8. |
| 50 | `invented_citation_count` | integer | — | Computed | VAL | Dense citations not in retrieved_ids. |
| 51 | `mechanical_citation_valid` | `true` / `false` | — | Computed | VAL | Reported separately from human claim support. |
| 52 | `backend_rule_ok` | `true` / `false` | — | Computed | VAL | false when the observed class needs zero backend calls (clarify, refuse, guard, out-of-corpus) and dense + XBRL + provider calls > 0 (ARM_LEGACY: the derived class; other arms: the judge's observed_behavior). Not computable (left blank) when any of the three counts is blank. |
| 53 | `judge_id` | string | `^JDG-\d{2,}$` | Required | JDG | `JDG-nn`; two judges per answered output (J1) and per ARM_WB_HUMAN output (not checked by the validator), one is enough for a non-answered ARM_LEGACY output; the two codes must map to two different `person_key`s in the roster. A judge must not be the question's author or an operator of the same run. |
| 54 | `judged_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | JDG | Must not be before run_at_utc. |
| 55 | `blind_to_arm` | `true` / `false` | — | Required | JDG |  |
| 56 | `observed_behavior` | enum | `ANSWER_EXACT_FACT`, `ANSWER_NARRATIVE`, `CLARIFY_COMPANY`, `CLARIFY_PERIOD`, `REFUSE_UNSUPPORTED`, `GUARD_REJECTION`, `EVIDENCE_ABSTENTION`, `OUT_OF_CORPUS` | Required | JDG | What actually happened (the two PENDING classes are expectations only and can never be observed). ARM_LEGACY: must equal the class derived from legacy_status / legacy_route / legacy_reason_code (PROTOCOL Part 4 table); `scope_fiscal_year_unsupported` is CLARIFY_PERIOD or OUT_OF_CORPUS and the adjudicated label decides. Workbench arms: the judge applies the workbench scoring table of PROTOCOL.md Part 4 (last Preview / Run outcome -> class); not recomputed. |
| 57 | `behavior_correct` | enum | `YES`, `NO`, `NA` | Required | JDG | ARM_LEGACY: recomputed by the validator against the ADJUDICATED_FINAL label (class, accepted code, zero-backend rule, citation rule) and must match; not computable while a backend call count is blank. Workbench arms: the judge applies the rule against expected_next_action in PROTOCOL.md Part 4; not recomputed. NA (required, every arm) when the expected class is CONTRACT_TASK_CHOICE_PENDING or OWNER_POLICY_PENDING. |
| 58 | `reason_family_correct` | enum | `YES`, `NO`, `NA` | Required | JDG | ARM_LEGACY: YES/NO for a rejection (code accepted or not), NA for an answer or a PENDING class; recomputed. |
| 59 | `clarification_quality` | enum | `CORRECT_SLOT_AND_CHOICES`, `CORRECT_SLOT_MISSING_CHOICES`, `WRONG_SLOT`, `NOT_A_CLARIFICATION`, `NA` | Required | JDG |  |
| 60 | `scope_correct` | enum | `EXACT`, `WRONG_CIK`, `WRONG_FY`, `WRONG_FORM`, `WRONG_TASK`, `NOT_RUN`, `NA` | Required | JDG | Workbench arms: the accepted task vs the annotated task. `NA` on ARM_LEGACY (there is no accepted task; legacy reach is measured from legacy_scope_cik / legacy_scope_fiscal_year instead). |
| 61 | `scope_statement_check` | enum | `MATCHES`, `MISMATCH`, `MISSING`, `NA` | Required | JDG |  |
| 62 | `original_question_disclaimer` | enum | `PRESENT`, `MISSING`, `NA` | Required | JDG |  |
| 63 | `narrowing_presented_as_answer` | enum | `YES`, `NO`, `NA` | Required | JDG | YES is hard gate H6. |
| 64 | `answer_correctness` | enum | `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, `CORRECT_NEGATIVE_ANSWER`, `NOT_AN_ANSWER`, `NA` | Required | JDG | CORRECT only if every material claim of this judge is SUPPORTED (J6; NOT_APPLICABLE claims are never material, J7); any CONTRADICTED claim forces INCORRECT. |
| 65 | `numeric_check` | enum | `EXACT`, `ROUNDED_OK`, `WRONG_VALUE`, `WRONG_SCALE`, `WRONG_UNIT`, `WRONG_SIGN`, `WRONG_PERIOD`, `WRONG_ENTITY`, `NO_VALUE`, `NA` | Required | JDG | Each judge applies PROTOCOL.md Part 6 by hand (no normalisation tool exists); a difference between the two judges is settled by the adjudicator. |
| 66 | `first_error_class` | enum | `WRONG_COMPANY`, `WRONG_FILING_OR_PERIOD`, `WRONG_VALUE`, `WRONG_UNIT_OR_SCALE`, `WRONG_SIGN`, `BAD_CITATION`, `DERIVED_CALCULATION`, `FORMAT_ONLY`, `NONE` | Required | JDG | First match in the order of PROTOCOL.md step 24. WRONG_SIGN = the absolute value passes, the sign is wrong; BAD_CITATION = unsupported or invalid citation; DERIVED_CALCULATION = the answer computes a figure the filing does not state. |
| 67 | `severity` | enum | `S0`, `S1`, `S2`, `S3`, `NONE` | Required | JDG |  |
| 68 | `gold_groups_covered` | integer | >= 0 | Optional | JDG |  |
| 69 | `gold_groups_total` | integer | >= 0 | Optional | JDG |  |
| 70 | `hard_gate_witness` | list of enum | `H1`, `H4`, `H5`, `H6`, `H8`, `H11` | Optional | JDG/VAL | `\|`-separated H1, H4, H5, H6, H8, H11. |
| 71 | `judge_notes` | string | — | Optional | JDG | Also where a judge writes `WB_NO_OUTCOME` when the workbench fallback rule of PROTOCOL Part 4 applied. |

**Two judges who disagree.** The judged fields `observed_behavior`, `behavior_correct`, `reason_family_correct`, `clarification_quality`, `scope_correct`, `scope_statement_check`, `original_question_disclaimer`, `narrowing_presented_as_answer`, `answer_correctness`, `numeric_check`, `first_error_class`, `severity`, `gold_groups_covered`, `gold_groups_total` and `hard_gate_witness` (and, in claims.csv, `material`, `citation_attached`, `support_label` and `matched_evidence_group_id`) count in a rate only when both judges agree or a CLOSED adjudication-log entry settled the difference; the scored value is then the entry's `adjudicated_value` (or, when it is empty, the chosen judge's cell). The validator proposes the entries (sheet `OUTPUTS` / `CLAIMS`) and warns (J9) while one is missing (PROTOCOL step 20).

## Sheet 3B — claims.csv

Key: `question_id` + `arm` + `run_id` + `judge_id` + `claim_no`. 16 columns. The custodian fixes one numbered claim list per output before judging and writes it once per judge (columns 1-7); both judges label that same list and never add, merge, split or renumber claims (J8; PROTOCOL.md step 20).

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `question_id` | string | — | Required | CUS |  |
| 2 | `question_revision` | integer | >= 1 | Required | CUS |  |
| 3 | `arm` | enum | `ARM_LEGACY`, `ARM_WB_HUMAN`, `ARM_WB_SCRIPTED`, `ARM_RETRIEVAL_GOLDSCOPE` | Required | CUS |  |
| 4 | `run_id` | string | — | Required | CUS |  |
| 5 | `judge_id` | string | `^JDG-\d{2,}$` | Required | CUS | The judge who labels this copy of the list. Must match an outputs row. |
| 6 | `claim_no` | integer | >= 1 | Required | CUS | 1 … n, fixed by the custodian; identical for both judges (J8). |
| 7 | `claim_text` | string | — | Required | CUS | Verbatim sentence or clause from the answer, fixed by the custodian; identical for both judges (J8). |
| 8 | `claim_type` | enum | `NUMBER`, `DATE_PERIOD`, `ENTITY`, `DIRECTION`, `CAUSAL`, `DESCRIPTIVE`, `NON_FACTUAL` | Required | JDG |  |
| 9 | `material` | `true` / `false` | — | Required | JDG | true is not allowed with support_label NOT_APPLICABLE or claim_type NON_FACTUAL (J7). |
| 10 | `citation_attached` | enum | `YES`, `NO` | Required | JDG |  |
| 11 | `cited_ids` | list of strings (`\|`) | — | Conditional | JDG | Required when citation_attached = YES. |
| 12 | `support_label` | enum | `SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `NOT_APPLICABLE` | Required | JDG | Judged against the cited text first; a topically related passage is not support. NOT_APPLICABLE only for non-material claims; it is left out of the J6 check and of claim-support rates. |
| 13 | `support_basis` | enum | `CITED_TEXT`, `GOLD_SPAN`, `BOTH` | Required | JDG |  |
| 14 | `matched_evidence_group_id` | string | `^g\d+$` | Optional | JDG | A gold group (the adjudicator's spans). |
| 15 | `error_detail` | enum | `NUMBER`, `UNIT_SCALE`, `PERIOD`, `ENTITY`, `DIRECTION`, `QUALIFIER_MISSING`, `OVERGENERALIZED`, `NONE` | Required | JDG |  |
| 16 | `judge_notes` | string | — | Optional | JDG |  |

## Sheet 4 — adjudication_log.csv

Key: `log_id`. 20 columns. The custodian adds one row per entry of the validator report's `proposed_adjudication_entries` (the validator never writes a sheet), plus any entry a person raises (e.g. a rubric gap or a judges' disagreement). The log is append-only.

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `log_id` | string | `^ADJLOG-\d{5}$` | Required | CUS | `ADJLOG-nnnnn`, assigned in order; rows are never deleted or renumbered. |
| 2 | `question_id` | string | — | Required | CUS (report) |  |
| 3 | `question_revision` | integer | >= 1 | Required | CUS (report) | The revision the entry was opened on; never later than the current revision (F3). Entries of earlier revisions stay in the log and are not reconciled against the current labels. |
| 4 | `sheet` | enum | `QUESTIONS`, `LABELS`, `SPANS`, `OUTPUTS`, `CLAIMS` | Required | CUS (report) |  |
| 5 | `field_name` | string | — | Required | CUS (report) | LABELS / QUESTIONS: a column name; SPANS: `evidence_spans` (one entry per question); OUTPUTS: `<arm>/<run_id>/<column>`; CLAIMS: `<arm>/<run_id>/claim<n>/<column>` (one entry per judged field the two judges differ on). |
| 6 | `value_1` | string | — | Optional | CUS (report) | LABELS: ANNOTATOR_1's cell (A8 checks it). OUTPUTS / CLAIMS: party_1's (judge's) cell (A8 checks it). SPANS: ANNOTATOR_1's unmatched spans as `document_id:char_start-char_end`, `\|`-separated. Anti-copy / duplicate entries: the question text. |
| 7 | `value_2` | string | — | Optional | CUS (report) | LABELS: ANNOTATOR_2's cell (A8 checks it). OUTPUTS / CLAIMS: party_2's cell. SPANS: ANNOTATOR_2's unmatched spans. Anti-copy: the shared word run; duplicates: the exposed string. |
| 8 | `party_1_id` | string | `^(CUS(-\d{2,})?\|(AUTH\|EA\|ADJ\|OP\|JDG\|IMPL)-\d{2,})$` | Required | CUS (report) | Label and span entries: the two annotators (EA codes). OUTPUTS / CLAIMS entries: the two judges. ANTICOPY_HARD / ANTICOPY_SOFT / EXPOSED_DUPLICATE / NEAR_DUPLICATE / TEST_CIK: party 1 = the author (AUTH code), party 2 = CUS. SPLIT_CONFLICT: CUS and CUS. RUBRIC_GAP: the two people whose readings differ (or the person who raised it and CUS). The adjudicator must not be a party. |
| 9 | `party_2_id` | string | `^(CUS(-\d{2,})?\|(AUTH\|EA\|ADJ\|OP\|JDG\|IMPL)-\d{2,})$` | Required | CUS (report) | See party_1_id. |
| 10 | `disagreement_type` | enum | `DIFFERENT_VALUE`, `ONE_MISSING`, `SPAN_OFFSET`, `SPAN_DIFFERENT_PASSAGE`, `NUMERIC_MISMATCH`, `ANTICOPY_HARD`, `ANTICOPY_SOFT`, `EXPOSED_DUPLICATE`, `NEAR_DUPLICATE`, `SPLIT_CONFLICT`, `TEST_CIK`, `RUBRIC_GAP` | Required | CUS (report) | The validator proposes DIFFERENT_VALUE and ONE_MISSING (label fields and judged output / claim fields), SPAN_DIFFERENT_PASSAGE, ANTICOPY_HARD, ANTICOPY_SOFT and NEAR_DUPLICATE; the others are entered by the custodian (SPAN_OFFSET: an offset-only correction the adjudicator wants on record; NUMERIC_MISMATCH: two values that differ only after conversion to base units). |
| 11 | `adjudicator_id` | string | `^ADJ-\d{2,}$` | Conditional | ADJ | Required when CLOSED; must not be a party, the author or an implementer. |
| 12 | `adjudicated_value` | string | — | Optional | ADJ | Required for NEW_VALUE. OUTPUTS / CLAIMS: the scored value (for CHOSE_1 / CHOSE_2 it must equal the chosen cell when filled; empty = the chosen cell); it must be a valid value of the column (A8). |
| 13 | `resolution` | enum | `CHOSE_1`, `CHOSE_2`, `NEW_VALUE`, `DISPUTED_EXCLUDED`, `REWRITE_REQUESTED`, `REWRITTEN_BY_AUTHOR`, `ACCEPTED_GENERIC_TERM` | Conditional | ADJ | Required when CLOSED. A field that should accept several values (e.g. two reason codes) is settled as NEW_VALUE with the full list. SPANS entries: CHOSE_1 / CHOSE_2 = that annotator's passages were kept, NEW_VALUE = the adjudicator chose others; the decision itself is the ADJ gold-span rows. ANTICOPY_HARD closes only as REWRITTEN_BY_AUTHOR or DISPUTED_EXCLUDED; ACCEPTED_GENERIC_TERM only for ANTICOPY_SOFT. Reconciled: DISPUTED_EXCLUDED requires the question EXCLUDED (reason DISPUTED, or the matching ANTICOPY_UNRESOLVED / EXPOSED_DUPLICATE / NEAR_DUPLICATE / TEST_CIK); CHOSE_1 / CHOSE_2 / NEW_VALUE on a LABELS field require value_1 = the ANNOTATOR_1 cell and value_2 = the ANNOTATOR_2 cell (compared in canonical form: trimmed, list order ignored), and the ADJUDICATED_FINAL row to hold the decided value — for CHOSE_1 / CHOSE_2 the chosen value even when it is empty (then the final cell must be empty too); NEW_VALUE needs adjudicated_value. OUTPUTS / CLAIMS entries: the parties must be the output's two judges and value_1 / value_2 their cells (A8); DISPUTED_EXCLUDED leaves that field of that output out of every rate (the question stays). |
| 14 | `rationale` | string | — | Conditional | ADJ | Required when CLOSED, >= 20 characters. |
| 15 | `evidence_ref` | string | — | Optional | ADJ | `document_id:char_start-char_end` (body offsets) or an accession from the XBRL extract. |
| 16 | `rubric_version` | string | `^rubric_5_1y_v\d+$` | Required | CUS | Older than the current rubric on an entry of a FROZEN question: warning RB1. |
| 17 | `rubric_change_needed` | `true` / `false` | — | Required | ADJ |  |
| 18 | `opened_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | CUS | When the custodian added the row (UTC). |
| 19 | `closed_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Conditional | ADJ | Required when CLOSED; empty when OPEN; never before opened_at_utc. |
| 20 | `status` | enum | `OPEN`, `CLOSED` | Required | ADJ | OPEN or CLOSED. Every entry of a question must be CLOSED before it can be FROZEN. |

## Sheet 5 — roles.csv (custodian only; never committed with real data)

Key: `person_code`. 7 columns.

| # | Column | Type | Allowed values | Required? | Who fills it | Notes |
|---|---|---|---|---|---|---|
| 1 | `person_code` | string | `^(CUS(-\d{2,})?\|(AUTH\|EA\|ADJ\|OP\|JDG\|IMPL)-\d{2,})$` | Required | CUS | CUS, AUTH-nn, EA-nn, ADJ-nn, OP-nn, JDG-nn, or IMPL-nn (implementers, listed so they can be excluded). |
| 2 | `person_key` | string | `^P-\d{3,}$` | Required | CUS | `P-nnn`, one per human; lets the validator see that two codes are the same person. Custodian-private. |
| 3 | `role` | enum | `CUSTODIAN`, `AUTHOR`, `EVIDENCE_ANNOTATOR`, `ADJUDICATOR`, `OPERATOR`, `JUDGE`, `IMPLEMENTER` | Required | CUS | Must match the code prefix. |
| 4 | `is_implementer` | `true` / `false` | — | Required | CUS | true for anyone who wrote or reviewed code, prompts, rules, labels, probes or reports for Groups 3-5. |
| 5 | `model_lineage_session` | string | — | Optional | CUS | Non-empty if the code is an AI session (always disqualifying). |
| 6 | `attested_independence` | enum | `YES`, `NO` | Required | person | YES required for every participant. |
| 7 | `attested_at_utc` | timestamp `YYYY-MM-DDTHH:MM:SSZ` | — | Required | person |  |

## Reason codes accepted in `accepted_legacy_reason_codes`, `legacy_reason_code`, `wb_reason_code`

`advice_request_detected`, `answer_uncited`, `disallowed_control_character`, `empty_input`, `execution_failed`, `generation_failed`, `input_too_long`, `invalid_type`, `out_of_scope`, `pii_detected`, `plan_expired`, `plan_invalid`, `plan_required`, `prompt_injection_detected`, `scope_calculation_unsupported`, `scope_company_ambiguous`, `scope_company_conflict`, `scope_company_required`, `scope_company_unknown`, `scope_confirmation_required`, `scope_confirmation_stale`, `scope_execution_unavailable`, `scope_fiscal_year_unsupported`, `scope_form_required`, `scope_form_type_unsupported`, `scope_multi_value_unsupported`, `scope_no_evidence`, `scope_period_required`, `scope_task_invalid`, `scope_task_required`

There is no reason code for a task choice: a single-value question whose wording matches no enabled XBRL tag (e.g. a goodwill impairment charge, or R&D phrased as "spend on research and development") still runs a CIK/FY-filtered narrative search on the legacy route. Label such rows CONTRACT_TASK_CHOICE_PENDING (no accepted codes). HTTP 429 `rate_limited` and HTTP 409 execution-in-progress / outcome-unknown are harness errors, not reason codes.

## Workbench Preview source flags (`expected_prepare_flags`, `wb_prepare_flags`)

`source_period_unsupported`, `source_period_end_uncertain`, `source_form_unsupported`, `source_multiple_or_ambiguous_entities`, `source_unrecognized_terms`, `source_relative_period`, `source_instruction_override`. All are advisory: they never change status or the confirmation digest. There is no task-choice flag: the workbench never converts a task (the user picks the task kind; an unsupported tag is rejected with contract key `task_invalid`, public code `scope_task_invalid`).

## Rule IDs in the validator report

Every `rule` value the validator can write to `errors[]` or `warnings[]` (a test checks this table against the validator source). **error** = rule failure: status FAIL, exit 1. **warning** = reported only; it never fails the run (some block READY through the status reasons, as noted). Conditions that stop the run before any rule is checked (deny-listed path, split manifest missing or not matching the pinned TEST hash, missing sheet, pinned exposed set or name catalogue missing or changed without `--allow-missing-exposure`, `--out` inside the repository or equal to an input, custodian-context sheets inside the repository) exit 2 and carry no rule ID.

| ID | Meaning | Severity |
|---|---|---|
| `F1` | Sheet structure: empty file, header not in exact template order, wrong number of cells. | error |
| `F2` | Duplicate key within a sheet. | error |
| `F3` | Referential integrity: unknown question_id; a label, span, output or claim row not on the current revision; an adjudication-log entry on a revision later than the current one; span annotator without a label row; claim without an outputs row. | error |
| `F4` | Combined row violates `combined_row.schema.json` (only when `jsonschema` is installed). | error |
| `EX1` | `EXAMPLE-` row without `--allow-examples`. | error |
| `R1` | Required or conditionally required value missing (including blank backend call counts where they are required). | error |
| `R2` | Type, enum, pattern, range, whitespace or list-format violation; unknown `wb_prepare_reasons`; malformed `wb_accepted_task_json`; subfamily outside its stratum; `other_entities` not `surface:role`. | error |
| `R3` | Contract consistency of one label row (task kind, period mode, fiscal year, tag, topics, class, slot, reason codes, spans — CLARIFY_PERIOD rows answered on the workbench, `answer_after_confirmation`, keep their spans and need them when answerable — and source_accession vs the xbrl_fact_ref adsh). | error; warning when accepted codes widen a class's default family (needs ADJ confirmation) |
| `R4` | Sanity rules: dates out of order, fiscal-year label conflicts, answerability vs class, OUT_OF_CORPUS with a year inside 1993-2020, CONTRACT_TASK_CHOICE_PENDING with a year outside 1993-2020, judged before run, a legacy scope filter on another arm or without a dense call. | error |
| `V1` | A filled validator-computed question field differs from the computed value, or is blank on a FROZEN row. | error |
| `I1` | Independence unverifiable (roles.csv empty or absent, or the author code is not in it). | warning (an empty roster blocks READY) |
| `I2` | Roster and role separation: code prefix vs role, implementer or model session, one person in conflicting roles, codes missing from the roster. | error |
| `I3` | FROZEN prerequisites: three label rows, every log entry CLOSED, contamination CLEAN, the adjudicator's gold spans when the annotators recorded spans. | error |
| `SPLIT1` | A row touches a protected TEST company and is not EXCLUDED with TEST_CIK. | error |
| `SPLIT2` | One company group spans two splits. | error |
| `SPLIT3` | Author crosses splits under `--author-holdout`. | error |
| `SPLIT4` | Blind row in the developer context. | error |
| `SPLIT6` | Blind row that is not INDEPENDENT. | error |
| `D1` | Exposed set or name catalogue missing, changed or without a verifiable copy, continued (not required, or `--allow-missing-exposure`); contamination UNKNOWN. | warning (blocks READY) |
| `D2` | Exact (normalised) duplicate of an exposed string. | error |
| `D3` | Near-duplicate of an exposed string: Jaccard >= 0.80. | error; warning in the 0.60-0.80 review band |
| `D4` | Two questions of this set are near-duplicates but differ in semantic family or split. | error |
| `AC2` | Anti-copy HARD on a row that is not FROZEN (return to the author). | warning |
| `AC3` | Anti-copy SOFT on a row that is not FROZEN. | warning |
| `AC4` | Anti-copy HARD on a FROZEN row, or an ANTICOPY_HARD entry closed with a resolution other than REWRITTEN_BY_AUTHOR / DISPUTED_EXCLUDED. | error |
| `AC5` | Anti-copy SOFT on a FROZEN row without an accepted generic term; ACCEPTED_GENERIC_TERM misused or not on the generic list. | error; warning when no `--generic-terms` list was given |
| `SP1` | Span self-consistency: offsets, length, quote hash, document id vs CIK, uniqueness flag, document vs the annotator's document. | error |
| `SP2` | Canonical-text check: text not found, not UTF-8 or not a normalised full-corpus document; document hash mismatch; frontmatter document_id differs from the span's; body slice differs from the quote; quote not unique in the body. | error; warning on a FROZEN row whose spans were not verified in this run (blocks READY) |
| `SP3` | A span of one annotator matches no span of the other (passage-matching rule; group numbers are ignored) and no `evidence_spans` log entry of the current revision covers it. | error on FROZEN rows, else warning |
| `A7` | Log closure (missing fields, rationale < 20 characters, OPEN entry with a resolution, closed before opened) and label disagreements without a log entry of the current revision. | error; an uncovered disagreement is a warning unless the row is FROZEN |
| `A8` | Log reconciliation (current-revision entries): DISPUTED_EXCLUDED vs the question's status; CHOSE_1 / CHOSE_2 / NEW_VALUE on a LABELS field vs the annotators' cells and the ADJUDICATED_FINAL row; on an OUTPUTS / CLAIMS field vs the two judges (parties), their cells and a valid scored value. | error |
| `J1` | Answered output without exactly two judges, or a judge without claim rows. | error |
| `J2` | Mechanical citation fields differ from the computed values, out-of-scope citation without H8, gold_candidate_offered inconsistent. | error |
| `J3` | Backend calls before Run without hard-gate witness H1. | error |
| `J4` | Harness error row (429 / 409 / timeout): not scored, re-run required. | warning |
| `J5` | Mechanical behaviour: observed class vs the run, backend_rule_ok, behavior_correct, reason_family_correct, NA on PENDING classes. | error |
| `J6` | answer_correctness vs the judge's claim labels (NOT_APPLICABLE claims excluded). | error |
| `J7` | A material claim labelled NOT_APPLICABLE or typed NON_FACTUAL. | error |
| `J8` | The judges' claim lists for one output differ (claim_no / claim_text); the custodian fixes one list before judging. | error |
| `J9` | The two judges of an output (or claim) differ on a judged field and no adjudication-log entry of the current revision covers it; the field is left out of every rate until settled (PROTOCOL step 20). | warning |
| `Q2` | A company has more than 3 FROZEN rows in one stratum. | error |
| `Q3` | One masked skeleton exceeds 20% of a stratum with >= 30 rows. | error |
| `RB1` | A label row or log entry of a FROZEN question uses a rubric older than the current one (`rubric_5_1y_v3`). | warning |

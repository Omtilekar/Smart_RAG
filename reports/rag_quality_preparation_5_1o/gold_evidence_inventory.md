# Gold evidence inventory

## Exact facts (A, 50 rows)
- **Source:** `eligible_facts()` under the frozen truth contract. It applies `configs/eval_tags.yaml` for qtrs, period type and unit, and only the 15 enabled tags.
- **Selection:** seeded hash order, 10 rows per fiscal year 2016–2020, tags rotated, one company per row. Companies come from outside the tuning CIKs.
- **Recorded per row:**
  - accession (`adsh`), CIK, company
  - fiscal year and period end (`ddate`), qtrs
  - tag, value and unit
  - scale: base units, no scaling
  - amendment handling: 10-K only
- **Document link:** `gold_document_ids` is the index document at `cik_fiscal_year` with form 10-K. Only December year-end filers qualify, because the corpus year was verified against XBRL fiscal year on that case only.
- **Limit:** the value comes from the same XBRL table family the structured route reads. A human must confirm value, scale, period and entity against the filing document before approval.
- **Reference answers:** `reference_value` and `reference_unit` are filled. `reference_answer` text is null.

## Narrative (B, 12 rows)
- Each row has a real 10-K chunk from the production table, picked by metadata (ordinal range, token count, seeded order) and not by similarity retrieval.
- Each row has a verbatim quote and its character offsets. The builder asserts the quote appears in the chunk. All 12 passed, and offsets were exact.
- The tested claim is noted in `claim`. No reference answer was written.
- The question text was drafted by this Claude Code session. That makes it `llm_assisted_draft_unreviewed`. It is never gold until two humans approve it.

| Evidence | Value |
|---|---|
| Rows with a document link | 62 |
| Rows with spans | 12 |
| Rows with chunk IDs | 0 (derive from reviewed spans later) |

## Negative rows
- **E, 15 rows:** gap-year filers with no 10-K for that CIK and fiscal year in `submissions` and no chunks in the index.
- **E, 10 rows:** supported company and year where the enabled tag has no XBRL fact that year, though other tags exist.
- **C, D, F, G (75 rows):** contract-derived. A negative row is not evidence-verified just because it is expected to fail, so they stay `DRAFT`. D rows carry candidate CIKs for the human check.

## Index facts that limit evidence (verified read-only)
1. **`accession` is null in every indexed chunk.** The index cannot confirm which filing a chunk belongs to. Linking is by `document_id = <cik>_<fiscal_year>.<ext>`.
2. **`period_end` and `filed_date` are null,** and `section_title` is null.
3. `content_type` is `prose` for the chunks sampled.
4. About half of the XBRL-era FY2018 filers sampled (73 of 150) have no 10-K chunks in the index. Pool B A and B rows are limited to indexed companies.
5. **Fiscal-year alignment is verified only for December filers.** A spot check of CIK 7084 found `7084_2018.htm` is the year ended December 31, 2018. Non-December year-ends are not verified.
6. Document ids mix extensions across the corpus (`.txt` for older years, `.htm` for XBRL-era examples seen). The reviewer should confirm the linked document is the intended filing.

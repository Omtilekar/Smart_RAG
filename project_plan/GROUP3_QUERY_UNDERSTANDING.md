# Group 3 Task 3.1 (new workstream) — Deterministic query understanding

Not the historical Phase 3 Task 3.1. Code: `src/router/understanding.py`; tests:
`tests/test_query_understanding.py`. **Nothing in `src/api` calls it yet** — Gate B is open.

## Before: actual contracts (audited)

| Piece | Input → output | Unknown / failure | Source | Caller |
|---|---|---|---|---|
| `CompanyGazetteer.resolve` | text → `[(UPPER name, cik)]` | `[]`; substring match, no word boundary, no spans | `submissions` table in `data/xbrl.duckdb` (`build_production_gazetteer`) | `classify_intent` |
| `extract_fiscal_years` | text → every `19xx/20xx` token, in order, duplicates kept | `()` | regex only | `classify_intent` |
| `extract_form_type` | text → first match, upper-cased | `None` | regex | `classify_intent` |
| `resolve_xbrl_concept` | text → first registry tag whose `label` is a substring (disabled tags included) | `None` | `configs/eval_tags.yaml` | `classify_intent` |
| `extract_item_reference` (`src/nav`) | text → first canonical Item | `None` | `_CANONICAL_ITEMS` | `run_phase3_nav.py` only |
| `classify_intent` | → `RoutingDecision` (tuples of CIKs/years, concept, form) | six intents | above | `src/api/service.py` |
| `build_predicate` / `ProductionDenseRetriever.retrieve` | scalar `cik`, `fiscal_year` ints | `None` = unscoped | — | not passed by the router |

Findings that motivated the new layer: multiple CIKs/years are returned, but nothing marks them
ambiguous; two gazetteer names that differ only in case (different CIKs) collapse to the first
match; bare years are treated as fiscal years; filing year, calendar-date year and FY are not
distinguished; `Net income` does not match the label `Net income (loss)`; disabled registry
tags can match. The service uses only `_resolved_single_cik_and_year` (exactly one CIK and one
year) for the XBRL route, and the dense route gets no filters.

**Production index:** only `cik` and `fiscal_year` carry BTree scalar indexes
(`SCALAR_INDEX_COLUMNS`). `form_type` and `section_id` are columns but were deliberately not
indexed (Task 3.9 found them non-discriminative/absent), so form type and Item are extracted for
routing/navigation only and are **never** part of the filter proposal.

Historical offline baseline (comparison only, unchanged): 1,658/1,932 = 85.82 %, macro-F1
0.8871 over six evaluated intents. The other four target intents have no trustworthy labels.

## After

`QueryUnderstandingExtractor(gazetteer, registry).extract(text) -> QueryUnderstanding` (frozen):
`company_mentions`, `resolved_ciks` (unambiguous, order of appearance), `fiscal_years` (explicit
`FY2020`, `FY20`, `fiscal [year] 2020`, lists, ranges ≤10 years), `filing_years`,
`unqualified_years` (never used as a filter), `form_type`, `section_items`, `xbrl_concepts`
(enabled registry tags; labels also match without a trailing parenthetical), `ambiguities`
(code + detail), `extraction_reasons` (rule ids). No confidence numbers.

Ambiguity codes: `ambiguous_company_name`, `overlapping_company_mentions`, `unknown_cik`,
`unqualified_year_basis`, `filing_year_not_mapped_to_fiscal_year`, `calendar_date_not_fiscal_year`,
`unusable_year_range`, `fiscal_year_outside_supported_window`, `unrecognized_form_type`,
`multiple_form_types`, `non_canonical_item`, `multiple_concepts`, `ambiguous_concept_label`,
`concept_not_enabled`, `input_truncated`.

Matching is NFKC + casefold + punctuation-squashed, whole-word, longest-span-first with
deterministic tie-breaks. Spans are not reported against the original text.

Additive change to `rules.py`: `CompanyGazetteer.entries()` and `known_ciks()`. `resolve` and
`classify_intent` are untouched.

## Filter handoff (`propose_retrieval_filter` → `ProposedRetrievalFilter`)

| Understood scope | status | filter |
|---|---|---|
| one CIK + one explicit in-window FY | `scoped` | cik + fiscal_year |
| one CIK, no explicit FY | `scoped` | cik only |
| no CIK, one explicit in-window FY | `scoped` | fiscal_year only (low selectivity; Gate B decides if worth using) |
| ≥2 CIKs or ≥2 FYs | `multi_value` | none; `candidate_ciks/years` attached |
| ambiguous name / unknown CIK / partial overlap | `ambiguous` | none; candidates attached |
| FY outside 2016–2020 | `unsupported_year` | none |
| nothing reliable | `unscoped` | none |

Only ints reach `retriever_kwargs()`; no user text is ever interpolated into a predicate.

## Gate B touchpoints (not done here)

- `src/api/service.py`: call the extractor once per request; pass `retriever_kwargs()` to
  `ProductionDenseRetriever.retrieve`.
- `multi_value` needs either per-CIK fan-out + merge or an explicit unsupported/clarify route; the
  scalar API cannot express it.
- The ~33 s unscoped exact scan (vs ~61–77 ms scoped, local smoke, not an SLA) **remains open** for
  `unscoped`/`ambiguous`/`unsupported_year` queries.
- Gazetteer: names come from SEC submissions (legal names such as `APPLE INC.`); there are no
  short aliases ("Apple"), and `build_production_gazetteer` keeps one CIK per exact name string.
  Matching cost is O(entries × query length) per request; index/prefilter before wiring.
- Decide whether bare years should be treated as fiscal years (legacy router does, this layer does not).

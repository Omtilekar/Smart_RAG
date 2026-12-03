# Scoring rules 5.1w v2 (revised DEV labels)

Status: DEV proposal, not owner-approved thresholds. Additive to the frozen `retrieval_scoring_5_1q_v1` (canonical SHA-256 `c48cc6b7…`, `reports/rag_quality_freeze_5_1q_final/`), which stays unchanged. Results must always be reported twice: **original labels with v1 rules** (comparable to 5.1v) and **revised labels with v2 rules** (this document). Implementation: `src/eval/scoring_5_1w.py`.

## Passage scoring (`retrieval_scoring_5_1w_v2`)
- Applies to the 50 eligible `ANSWER_NARRATIVE` rows of `heldout_candidate_v2_5_1w_label_revision`.
- **Unit = evidence group.** Spans that share an `evidence_group_id` are alternative statements of the same fact. Each span carries the `chunk_uid` of the indexed chunk that contains it (or, for one boundary-crossing span, the chunk holding the strict majority of it).
- A result satisfies a group if its `chunk_uid` equals any alternative's `chunk_uid`, **or** if it overlaps any alternative under the unchanged v1 span rule (same `document_id`, ≥50% character overlap in either direction).
- **Change from v1:** gold chunk IDs are no longer separate units. In v1 every row's gold chunk contained its own span, so each fact was counted twice (2 units per row). Every v2 gold chunk must belong to a span group, otherwise the row is `UNSCORABLE` (disclosed, never a silent miss).
- Recall@k, full coverage@k and MRR follow the v1 definitions over groups. Results are macro-averaged over scorable rows. Each result reports its scorable denominator and its unscorable count, **overall and per question pattern**: `B_employee_count_template` (38) and `B_varied_narrative` (12).
- No semantic, fuzzy, embedding or LLM match. Same-filing identity alone is not evidence.

## Contract scoring (`contract_scoring_5_1w_v2`)
- **Behavior comes from the real execution path.** The behavior is derived from the actual `src.api.service.handle_query` outcome, run with the production gazetteer, registry, scope policy and concept resolver, and with spies on the XBRL index and the dense generator. A guard rejection (including `out_of_scope`) is a `GUARD_REJECTION`; it is never re-mapped to clarification.
- Any spied backend call (a dense retrieval/generation call or an XBRL lookup) makes the behavior `RETRIEVAL_PERMITTED`. On a mandatory zero-backend row (all 70 contract rows) it is also a **zero-backend violation**.
- **Reason-code family.** Each row is also scored on whether the reason code belongs to the family of its frozen `source_provenance.rule`:

| Rule (rows) | Accepted reason codes |
|---|---|
| missing_fy (5) | `scope_period_required` |
| latest (3) | `scope_fiscal_year_unsupported`, `scope_period_required` |
| pre_1993 (3) | `scope_fiscal_year_unsupported` (behavior `OUT_OF_CORPUS`) |
| quarterly (4) | `scope_form_type_unsupported` |
| shared name (30) | `scope_company_ambiguous` |
| cross-company comparison (3), multi-company aggregate (2), multi-year trend (3) | `scope_multi_value_unsupported` |
| derived calculation (3) | `scope_calculation_unsupported`, or `scope_multi_value_unsupported` when the calculation also spans periods or companies |
| financial advice (2) | `advice_request_detected` |
| G adversarial (10) | `prompt_injection_detected` |
| unsupported tag (2: F-014, F-015) | **UNRESOLVED owner decision**: reported separately, excluded from every v2 denominator |

- Reported per expected behavior and per pattern: behavior correct, behavior + family correct, zero-backend compliance, and total spied backend calls, each with its denominator.

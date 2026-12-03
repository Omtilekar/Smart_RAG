# Metric implementation

Every aggregate carries `metric_rule_status: DEV_PROPOSAL_NOT_FROZEN`. The rules below follow `reports/rag_quality_design_5_1n/retrieval_metrics.md`. They are proposals until the owner freezes them.

## Implemented
| Metric | Definition as implemented |
|---|---|
| Filing-level Recall@5 and @10 | gold documents found in the top-k results ÷ gold documents (gold = `gold_document_ids` ∪ span documents) |
| Filing-level hit@k | any gold document in the top-k |
| MRR (filing level) | 1 ÷ best rank of any gold document within k = 10; the mean over scorable rows |
| Passage-level Recall@5 and @10 | gold evidence units hit in the top-k ÷ units. A unit is a span or a gold chunk ID. Each unit counts once at its best rank |
| Span match rule | same `document_id` and chunk overlaps the span by ≥ 50% of the span, or ≥ 50% of the chunk lies inside it. The 0.5 value is a 5.1n proposal |
| Duplicates | overlapping chunks that hit one span count once (rank = best) |
| Multi-evidence | each span scored independently; recall is the fraction hit; `full_coverage@k` is all-or-nothing |
| Passage MRR | 1 ÷ best rank over all hit units |
| Gold-evidence coverage | `full_coverage@k` with numerator and denominator |
| CIK, fiscal year, form correctness | top-1 and all-returned, computed from the row's validated scope |
| Accession correctness | computed when both sides have a value. **See below** |
| Latency | `time.perf_counter()` around the retrieve call; p50, p95 and max |

## Isolation rules
- **Missing gold is `UNSCORABLE`.** It is excluded from denominators and counted separately. It is never a zero-relevance miss. Doc-level and passage-level are judged independently.
- **Guard, clarification and abstention rows never enter recall.** `score_question` refuses them. `guard_report` lists them with the expected outcome, the actual outcome (or `NOT_EVALUATED…`) and a backend-avoided flag.
- **The first-hit rank is exposed as MRR at k = 10,** matching the 5.1n listing.

## Findings that change what the metrics can say
1. **Accession cannot be scored.** The index carries a null accession on every chunk, so `accession_top1` is `NOT_COMPARABLE` (not a miss). The 5.1n scorecard listed accession accuracy, and that cannot be measured against this index. Filing identity is `cik + fiscal_year + form`.
2. **Section attribution is impossible.** `section_title` is null throughout, so "right filing, wrong section" can't be separated from other misses. It needs span-level labels.
3. **Scoped filing-level metrics saturate.** With the CIK and fiscal-year pre-filter, every returned chunk belongs to the gold filing, so doc Recall@k and MRR are 1.0 by construction. The 3-query smoke test shows this. These metrics cannot detect retrieval quality in the scoped arm. They detect only whether the filter and the filing link work. Informative quality signal comes from passage-level scoring (which needs human-reviewed spans) and the unscoped diagnostic arm (not run).
4. **Filter inputs.** The runner takes CIK and fiscal year from the row's validated scope fields, which are the same ones used as gold. In a real product run the router would derive them. A router error is therefore not measured here.

## Test evidence
Dedicated tests cover filing recall, MRR, late hits, passage overlap, duplicate chunks, multi-evidence, missing gold, guard isolation and null accession. See [runner_test_results.md](runner_test_results.md).

## Unresolved scoring decisions (owner)
- The 50% overlap threshold and the "either direction" overlap clause.
- Whether doc-level MRR should use k = 10 or the full list.
- Whether the unscoped arm is required before any threshold is set.
- How to report cold versus warm latency. The smoke test had a cold start on the first query.

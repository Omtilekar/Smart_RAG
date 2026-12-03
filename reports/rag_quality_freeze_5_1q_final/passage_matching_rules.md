# Passage matching rules

These rules preserve `retrieval_scoring_5_1q_v1`, canonical SHA-256 `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`. They apply only to the 50 eligible `ANSWER_NARRATIVE` Tier B rows. The 70 contract rows and all 80 quarantined rows are excluded from passage denominators.

## Evidence units and matching

- A gold chunk ID is one evidence unit and matches only the identical retrieved `chunk_uid`.
- A source-span unit matches only in the same `document_id`, with exact coordinates or at least 50% character overlap in either direction between the returned chunk and gold span.
- Spans sharing an `evidence_group_id` are alternatives for one unit. Different groups are distinct units. Gold chunk IDs are additional distinct units.
- A retrieved result can satisfy multiple distinct units when the frozen annotations say it does; each unit is counted once at its earliest matching rank.
- Duplicate retrieved chunk IDs and overlapping returned chunks never create additional hits for an already-hit unit. Rank order is preserved; duplicates are not re-ranked away.
- Same-filing identity alone is not passage evidence. No semantic, fuzzy, embedding, or LLM judge match is permitted.
- No results produce zero hits for otherwise scorable evidence. Missing or malformed gold source evidence produces `UNSCORABLE`, is disclosed, and is excluded rather than silently scored as a miss.

## Metrics

For row `q`, let `Gq` be its distinct gold evidence units and `Hq(k)` the units with an earliest matching result at rank at most `k`.

| Metric | Per-row numerator / denominator | Aggregate denominator |
|---|---|---|
| Passage Recall@5 | `|Hq(5)| / |Gq|` | Macro mean over scorable eligible Tier B rows; expected maximum denominator 50 |
| Passage Recall@10 | `|Hq(10)| / |Gq|` | Macro mean over scorable eligible Tier B rows; expected maximum denominator 50 |
| Passage MRR | `1 / r`, where `r` is the first matching unit rank at or before 10; otherwise 0 | Macro mean over scorable eligible Tier B rows |
| Gold-evidence coverage@k | 1 when `Hq(k) = Gq`, otherwise 0 | Fully covered scorable rows / all scorable eligible Tier B rows |
| Per-category passage recall | Sum of row recall values | Scorable eligible rows in that category |

The current eligible passage subset contains only category B narrative rows, so its per-category denominator is 50 if every row remains scorable. Every result must report both the actual scorable denominator and excluded/unscorable count. Filing-level CIK/year metrics are diagnostic because the scoped filter can saturate them; they cannot substitute for passage results.

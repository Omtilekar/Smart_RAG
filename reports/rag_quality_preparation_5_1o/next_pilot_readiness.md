# Readiness for a scored retrieval pilot

**Not ready.** The following are the preconditions, each with its current status.

| # | Precondition | Status |
|---|---|---|
| 1 | Owner approves the 200-question target and the category F reinterpretation | approved as a design target in this task's brief; the narrative shortfall (38) still needs a decision: complete it, or shrink the pilot and report it |
| 2 | Name the custodian, ≥ 2 annotators and an adjudicator | **missing** (owner is the interim custodian only) |
| 3 | Human review of all A, B and E rows (87), then C, D, F and G rows (75) | **not started** (0 reviews recorded) |
| 4 | Humans write B reference answers | **not started** |
| 5 | Complete B to 50 rows with new reviewed spans | 12 of 50 drafted |
| 6 | Resolve the metric rules: 50% overlap, MRR k, the unscoped arm | **pending owner** |
| 7 | Freeze acceptance thresholds ([matrix](threshold_approval_matrix.md)) | **pending owner** |
| 8 | Freeze dataset, evidence and rubric hashes; record the digest in a place the runner's author does not control | **missing** (the digest today is computed locally) |
| 9 | Owner approval record that satisfies `check_scored_gate` | **missing** |
| 10 | Implement scored-mode execution, which today refuses by design | **not implemented** |
| 11 | Independent authentication of the 5.1k checkpoint (pending since 5.1l) | **pending**; results would be "checkpoint-content verified, not independently authenticated" |
| 12 | Protected-TEST text-overlap decision | `UNKNOWN` today; needs a policy-approved way to compare without exposing TEST |

## Design gaps to settle before the pilot
- **Scoped filing metrics saturate.** They give no signal. Decide whether the pilot is passage-level plus an unscoped diagnostic arm.
- **The index lacks accession and section metadata.** Re-indexing is out of scope here. Without it, accession and section-level error analysis are unavailable, so use span-level labels.
- **Router validity is not measured.** The runner takes scope fields from the row. Measuring end-to-end scope extraction needs a separate arm that sends the question through the router with generation disabled.
- **Sample bias.** A and B come only from indexed December year-end filers. Say so wherever results are reported.
- **Latency:** measure cold versus warm, scoped versus unscoped, on a defined sample. Only a 3-query warm smoke exists.

## Recommended next tasks
1. **5.1p: Reviewer packet generator and narrative expansion.** Blind review packets, a record importer that validates the `GOLD_APPROVED` rule, and 38 more narrative candidates. It also adds section-level span discovery that needs no new index.
2. **Owner decision session:** thresholds, matching rules, annotators, and the router-in-the-loop question.
3. Only then: a scored retrieval pilot task with its own allow-list.

Do not run generation, judge or cloud evaluation until retrieval-miss analysis is done (5.1n stages 6–8).

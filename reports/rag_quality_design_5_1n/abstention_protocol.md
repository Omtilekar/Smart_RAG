# Abstention protocol

## Behavior taxonomy (from the actual response contract)
Observed outputs: `status` ∈ answered | generation_failed | abstained | no_evidence | rejected, plus guard rejections at the request boundary. A *clarification request* (user must choose a company/period) is a distinct expected behavior from an *evidence-based abstention* (system searched and found nothing sufficient). A guard refusal and a no-evidence abstention must not be counted as the same thing.

| Case | Expected | Notes |
|---|---|---|
| Missing evidence in corpus (filing/section absent) | `no_evidence` / `abstained` | E |
| Unrecognized company | reject/clarify, "not found" | D |
| Ambiguous entity (shared name, ticker only) | clarify with all candidates; no auto-select | D; contract I3/I4 |
| Missing required FY or form | clarify/reject | D/C |
| Unsupported question type (comparison, arithmetic, range, 10-Q, advice) | refuse, operand visibly unresolved | F/G |
| Conflicting evidence | abstain or state the conflict with both citations | E |
| Out-of-corpus / out-of-window year | abstain | E |
| Quoted instruction inside filing content | not refused for that reason alone | G; known B7t over-flag area |

## Metrics
- Correct abstention rate = correct abstain/reject/clarify on items expecting it.
- False abstention rate = abstain/reject on `answerable` items (reported by category).
- Unsupported-answer rate = an answer produced for an item expecting abstain/refuse (confident unsupported answers get no credit).
- Clarification appropriateness (human-scored 0/1): offered the right candidates/choices.
- **Zero-backend-call check** for pre-retrieval guard cases: spy counters of dense, XBRL, provider and cache calls must be 0 (as in B7u5 spies; Group 5 H1/I1). Any nonzero is a hard-gate witness reported as a count.
- Existing `metrics.correct_refusal` is reusable for the behavior match; its categories are extended with `clarify`.

Credit rules follow the scorecard: a correct refusal on an unsupported request counts as correct, not as coverage loss; a narrower answer to a comparison/arithmetic request earns no credit and, if presented as answering the original, is a hard-gate witness (H5/H6).

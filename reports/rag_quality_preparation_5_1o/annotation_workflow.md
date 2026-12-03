# Annotation workflow

No annotation was performed or simulated. This task prepared the structure only.

## States
`DRAFT → EVIDENCE_LINKED → ANNOTATION_PENDING → ADJUDICATION_PENDING → GOLD_APPROVED`

| Transition | Requires | Who or what can do it |
|---|---|---|
| DRAFT → EVIDENCE_LINKED | Source facts or spans recorded; for A, an accession, value, unit and tag; for B, spans | tooling or a human |
| EVIDENCE_LINKED → ANNOTATION_PENDING | Row frozen into a reviewer packet | tooling (`advance_status`) |
| ANNOTATION_PENDING → ADJUDICATION_PENDING | Two independent reviews recorded | human data |
| ADJUDICATION_PENDING → GOLD_APPROVED | Distinct reviewers R1 and R2, timestamped records with decision and evidence version, `adjudication_result` of AGREED or ADJUDICATED (with an adjudicator code) | **human data only** |

`advance_status()` moves one step at a time and **refuses to produce `GOLD_APPROVED`**. A row already marked `GOLD_APPROVED` is accepted by the validator only when all human fields above are present. The runner's scored gate also requires every row to be `GOLD_APPROVED`.

## Roles (none assigned)
| Role | Count | Status |
|---|---:|---|
| Dataset custodian | 1 | the project owner, until someone else is appointed |
| Annotators | ≥ 2 independent | **not named** |
| Adjudicator | 1 | **not named** |

An AI session, including this one, can draft and QA. It cannot serve as an independent financial reviewer.

## Per-review record (one per reviewer per row)
`reviewer` (code), `evidence_version`, `decision` (approve, revise or reject), `timestamp_utc` (the time the reviewer acted; never backfilled), `disagreement_category` (when set), and an adjudication outcome with rationale where reviewers disagree.

## What each reviewer must check
- **A (50):** value, scale, period and entity against the filing's financial statements; amendment status; tag appropriateness. Dispute outcomes follow the 5.1n conflict rules.
- **B (12):** the quote supports the claim; the question is answerable from the span alone; a human writes the 1–3 sentence reference answer; a second reviewer confirms it.
- **E:** the figure or filing is genuinely absent. E rows 16–25 need a text check, because XBRL absence alone is weak.
- **C, D, F, G:** the expected behavior matches the contract and a recorded router response where available. The "unsupported tag" F rows must be checked against the 15 enabled tags.

## Disagreement rules
Material disagreement goes to the adjudicator. If it is unresolved, the row is `DISPUTED_EXCLUDED` and is dropped, not guessed. Do not pad the registry. A shortfall is reported instead.

## Unmet prerequisite
No reviewer packet generator exists yet. That is a small follow-up task, and it should present rows blind to the other reviewer's decision.

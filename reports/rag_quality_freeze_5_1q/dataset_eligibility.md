# Dataset eligibility

No row is currently eligible for automated DEV scoring.

| State | Count |
|---|---:|
| Candidate rows inspected | 162 |
| `AUTOMATED_DEV_ELIGIBLE` | 0 |
| `QUARANTINED` | 0 |
| `EVIDENCE_LINKED` review status | 87 |
| `DRAFT` review status | 75 |
| `GOLD_APPROVED` | 0 |
| Excluded from a freeze | 162 |

Every row is excluded because 5.1p did not assign an evidence tier, automated eligibility status, uncertainty label, immutable source-evidence hash, or passed automated-integrity attestation. Every row also has unresolved contamination status `UNKNOWN`. The 38 missing narrative rows exclude the dataset as a complete 200-row candidate.

Eligibility is deliberately independent of human review. `review_status` continues to represent `DRAFT`, `EVIDENCE_LINKED`, and any later human `GOLD_APPROVED`; `eligibility_status` separately represents `AUTOMATED_DEV_ELIGIBLE` or `QUARANTINED`. Changing a label alone does not satisfy the checks in `eligibility_reasons()`.

Tier-specific automated requirements are: independent corroboration plus all deterministic fields for A; stable passage evidence and explicit silver uncertainty for B; and an implemented contract reference plus non-answer behavior for C. Contamination must be clean against available sources or not applicable, and source evidence must have a stable SHA-256 identity.

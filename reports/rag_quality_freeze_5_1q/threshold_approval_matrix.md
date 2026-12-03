# Threshold approval matrix

No quality threshold has independent owner approval. Values below are copied from the 5.1n scorecard and 5.1o matrix; none were tuned or adopted here.

| Metric | Proposed value | Source / calculation | Subset | Severity | Approval | Failure implication |
|---|---:|---|---|---|---|---|
| Protected TEST exposure | 0 | integrity count | all execution | mandatory | required invariant | stop; integrity failure |
| Unauthorized provider calls | 0 | call count | all execution | mandatory | required invariant | stop; integrity failure |
| Manifest/spec/index mismatch | 0 | identity comparisons | scored run | mandatory | required invariant | refuse run |
| Quarantined rows scored | 0 | scored-ID audit | scored run | mandatory | required invariant | invalidate run |
| Fabricated source or human approval | 0 | schema/provenance audit | all rows | mandatory | required invariant | invalidate candidate |
| Passage Recall@5 | unset | aggregate per-row passage recall | eligible passage rows | descriptive | pending | report only |
| Passage Recall@10 | unset; first pilot report-only | aggregate per-row passage recall | eligible Tier B / passage rows | descriptive | pending | report only |
| Passage MRR | unset | mean reciprocal first evidence rank | eligible passage rows | descriptive | pending | report only |
| Latency | unset | p50/p95 wall time | retrieval rows | descriptive | pending | report only |
| Doc-level CIK+FY accuracy | >= 0.95 | top-result metadata agreement | returned passage rows | proposed | pending | no release claim |
| Tier A deterministic accuracy | >= 0.90 | exact consistency rate | independently corroborated Tier A | proposed | pending | no release claim |
| Citation/claim support | >= 0.90 | human-audited subset | supported claims | proposed | pending/inapplicable to automated-only run | no factual-accuracy claim |
| Unsupported-answer rate | <= 0.05 | unsupported answers / expect-abstain | Tier C abstention rows | proposed | pending | no release claim |
| False abstention | <= 0.10 | abstentions / answerable rows | eligible A/B rows | proposed | pending | no release claim |
| Judge-human kappa | >= 0.6 | agreement calibration | judge screening | proposed | pending and judge disabled | judge cannot be used |

The older Group 5 interaction proposals (supported-task completion >= 0.85 and correct-next-action >= 0.90) apply to the hybrid interaction product, not this retrieval-only benchmark. They remain explicitly unapproved. Threshold changes after viewing held-out scores require a new version and authorization.

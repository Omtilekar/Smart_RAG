# Threshold approval matrix

No quality threshold has external owner approval. Values are copied unchanged from the 5.1n scorecard and 5.1o/earlier 5.1q matrices; none was tuned or adopted during this freeze.

| Metric | Definition / eligible subset | Existing proposal | Provenance | Status | Blocks quality go/no-go? |
|---|---|---|---|---|---|
| Passage Recall@5 | Macro passage recall over scorable Tier B rows (up to 50) | Unset | 5.1o matrix | Pending | Yes, unless owner selects descriptive-only |
| Passage Recall@10 | Macro passage recall over scorable Tier B rows (up to 50) | Report only for first pilot; no floor | 5.1n scorecard | Pending | Yes, unless descriptive-only |
| Passage MRR | Mean reciprocal first evidence rank over scorable Tier B rows | Unset | 5.1q matrix | Pending | Yes, unless descriptive-only |
| Gold-evidence coverage | Fully covered / scorable Tier B rows | Unset | 5.1q scoring policy | Pending | Yes, unless descriptive-only |
| Doc-level CIK+FY accuracy | Returned sets with correct CIK/FY / returned passage rows | >= 0.95 | 5.1n scorecard | Proposed, pending | Yes |
| Tier A deterministic accuracy | Exact consistency on independently corroborated Tier A rows | >= 0.90 | 5.1n scorecard | Pending; no eligible Tier A rows | Not applicable to this subset |
| Citation/claim support | Supported claims / audited claims | >= 0.90 | 5.1n scorecard | Pending; human audit absent | Not computable here |
| Unsupported-answer rate | Unsupported answers / expect-abstain rows | <= 0.05 | 5.1n scorecard | Pending; no eligible explicit-abstention denominator | Not computable here |
| False abstention | Abstentions / answerable rows | <= 0.10 | 5.1n scorecard | Pending; 50 answerable Tier B rows | Yes for quality interpretation |
| Judge-human kappa | Agreement calibration before judge screening | >= 0.6 | 5.1n scorecard | Pending; judge disabled | Judge cannot be used |
| Latency p50/p95 | Frozen cold/warm timing protocol | Unset | 5.1o matrix | Pending | Yes, unless descriptive-only |

Mandatory integrity gates remain zero-tolerance: protected TEST access, provider/generation calls, parent/freeze/scoring/index identity mismatches, quarantined rows in a scored denominator, fabricated source evidence, or fabricated approval. Those are safety gates, not proposed quality thresholds.

Before Task 5.1r, the owner must either accept/amend the proposed values before seeing results or explicitly choose `DESCRIPTIVE_ONLY_NO_QUALITY_GATE`. The latter permits a descriptive retrieval-only DEV run but cannot support a quality pass/fail claim. Recall@5 and latency thresholds must not be invented after results are observed.

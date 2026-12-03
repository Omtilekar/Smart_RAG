# Automated-only DEV scoring policy

Status: **proposal requiring owner acceptance before Task 5.1r**.

1. Independently corroborated Tier A checks may be reported as exact automated consistency, not human ground truth.
2. Tier B passage and claim measurements are silver-label estimates. They cannot establish definitive factual accuracy.
3. Tier C measurements are contract-conformance results and are isolated from passage metrics.
4. Uncertain or missing evidence may support exploratory diagnostics only. Every eligible, excluded, unscorable, and quarantined count must be disclosed.
5. Protected TEST, generation, model judging, and provider calls are outside this authorization.
6. No production release decision follows solely from this benchmark.
7. A model judge cannot override an objective numerical contradiction.
8. Filtered and unfiltered retrieval are distinct arms. Passage metrics are primary for filtered retrieval; filing metrics are diagnostic.
9. Thresholds must be approved before results are observed. Unset thresholds remain descriptive.
10. A locally recomputed dataset or approval digest never authenticates itself. Future execution requires externally supplied trusted dataset and authorization digests.

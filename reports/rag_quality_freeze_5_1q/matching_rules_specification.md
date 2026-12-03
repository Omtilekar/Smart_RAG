# Matching rules specification

Machine-readable version: `retrieval_scoring_5_1q_v1`; canonical SHA-256 `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`. Status: **proposal pending owner acceptance**.

## Filing identity

A filing comparison requires CIK, fiscal year, form, and actual document identity. Accession is `NOT_COMPARABLE` because production chunks do not contain it. CIK/year alone must never be presented as accession identity.

## Passage matching

- Stable chunk evidence matches only an exact `chunk_uid`.
- A source span matches a returned chunk only in the same document when boundaries are exact or the intersection covers at least 50% of the gold span or returned chunk.
- Spans sharing `evidence_group_id` are acceptable alternatives for one evidence unit. Distinct groups and stable chunk IDs are separate required units for multi-evidence coverage.
- Duplicate returned chunks cannot score one gold unit more than once.
- Missing passage evidence is `UNSCORABLE`, disclosed in the denominator report, and never silently converted to a miss or success.
- Semantic/topic similarity is disabled. No retriever output, answer text, LLM, or judge can prove its own relevance.

## Metrics and arms

Filtered retrieval reports passage Recall@5, passage Recall@10, passage MRR, full gold-evidence coverage, and per-category evidence success as primary metrics. Filing metrics are diagnostic because CIK/year filters saturate them. Any later unfiltered run is a separate arm and cannot be pooled with filtered scores.

Tier C reports expected clarification, refusal, abstention, routing, and zero-backend-call conformance separately. Correctly bypassed retrieval is not a passage failure.

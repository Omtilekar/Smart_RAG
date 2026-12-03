# Bounded runner implementation

The scored path is implemented as a new explicit entrypoint, `scripts/run_5_1r_benchmark.py`. The existing `src/eval/retrieval_runner.py` remains unchanged: preparation stays its default, mechanics remains limited to permitted fixtures/regression data, and its legacy scored mode continues to refuse. This avoids weakening the older gate or changing the frozen scoring specification.

## Sequence

1. Recompute the 5.1q freeze from all 200 source/evidence records using read-only XBRL and immutable chunk data.
2. Match current Git, scoring, index, eligible IDs, quarantined IDs, rule hashes, counts, denominators, limitations, and runtime policy to the signed payload.
3. Verify the Ed25519 envelope against the externally bound owner signer.
4. Only after authentication, open the production exact-cosine retriever and build the actual deterministic application guard/scope evaluator.
5. Validate the 200/120/80 inventory and exact Tier B/Tier C arms, validate a safe output path, and atomically consume the approval in the external ledger.
6. Execute each of 50 Tier B questions once at top 10 with CIK/fiscal-year filters. Reuse the frozen `score_question`, aggregation, overlap, duplicate, alternative-evidence, and unscorable rules.
7. Execute each of 70 Tier C questions once through the real input guard, production gazetteer, query-understanding extractor, and `ScopePolicy`. This path does not call retrieval or use a per-ID answer table. Stable guard/scope reason codes are mapped to contract outcomes; unexpected retrieval permission is reported as a mismatch.
8. Write create-new-only `retrieval_results.jsonl`, `contract_results.jsonl`, and `run_manifest.json`. Question text is never logged.

## Bounds

The signed payload fixes 120 questions, 50 retrieval calls, no retries, concurrency one, 120 seconds per call, 7,200 seconds total, 50 MiB output, 28 GiB process RSS, and 7.5 GiB allocated GPU memory. Cancellation, total timeout, resource breach, or per-query timeout stops new work. Remaining rows are recorded `NOT_EXECUTED`; the approval remains consumed.

An in-flight native query cannot be forcibly killed safely by Python. It may finish after a timeout, but no second query or retry is issued. This exact limitation is signed as the timeout policy.

## Result separation

Retrieval records contain evidence identities, ranks, scores, filters, first-query/process-warm labels, latency, backend count, error state, and frozen passage scores. Contract records contain expected/actual behavior, stable reason code, correctness, zero backend calls, latency, and errors. Contract outcomes never enter retrieval denominators.

The run manifest reports Recall@5/@10, passage MRR, full coverage, explicit scorable/unscorable counts, no-result count, call count, process-first/process-warm latency, per-contract behavior rates, 67-case mandatory-zero-backend compliance, and provider/TEST status. A top-k miss is never called missing-index evidence: confirmed missing count remains zero and the live-membership status is explicitly unknown because no separate full-index membership probe is authorized.

No generation, judge, cloud API, unfiltered fallback, tuning, index write, DuckDB write, or TEST loader exists in the scored modules.

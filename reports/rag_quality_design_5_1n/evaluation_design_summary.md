# Evaluation design summary — Task 5.1n

**Verdict: CONDITIONAL — DESIGN HAS OPEN DEPENDENCIES.** The protocol is fully specified, but a clean held-out question set, independent gold evidence, reviewers, thresholds, and cloud approvals do not exist yet.

## Findings
1. **Capabilities found:** exact-fact (structured XBRL, FY 2016–2020, 15 enabled tags) and bounded narrative (FY 1993–2020) paths, typed refusal/abstain statuses, Ollama and OpenRouter providers, and eval modules for metrics, citation integrity, an Ollama judge, run logging and FinanceBench alignment. Index facts verified from metadata: 91,086 filings, 10,487,096 × 1024-d Qwen3 vectors, exact-flat LanceDB, 25,937 CIKs (847 documents without chunks).
2. **Contract limits shape the design:** comparisons, arithmetic, ranges, multi-company, 10-Q, advice are unsupported, so the suggested 30 comparison questions became 15 *intentionally unsupported* refusal tests; the pilot is re-balanced to 200 (A 50, B 50, C 20, D 30, E 25, F 15, G 10).
3. **Reuse:** `metrics.py`, `citation_integrity.py`, `llm_judge.py` (as secondary judge), `run_logging.py`, `test_access.py`, `financebench.py`; Group 5 hard gates.
4. **Key evidence concerns:** Phase 2 DEV (1,932) was used for tuning and is skewed to FY2016, so it is regression material, not held-out. The Phase 2 narrative rows are LLM-assisted/pending review, not gold. The existing judge study had no human validation. FinanceBench passage alignment is weak (evidence_recall@10 0.264 on 77 evaluable). Retrieval latency was never benchmarked beyond a smoke diagnostic (~34 s p50, 5 queries).
5. **Models:** local gpt-oss:20b and qwen3.5:9b installed; 8 GB VRAM GPU; no cloud model ID chosen or verified.

## Decisions required from the owner
1. Approve the adapted 200-question distribution and the category-F reinterpretation.
2. Approve (or amend) matching rules, rounding policy, thresholds, and the "local approaches cloud" margin, all before any run.
3. Provide gold sources: named custodian, ≥ 2 annotators, adjudicator.
4. Decide cloud use: model, data-sharing, retention, and spend caps; otherwise local-only.
5. Confirm no preapproved quality thresholds exist elsewhere.
6. Decide whether the legacy `/query` route is a secondary arm.
7. Authorize independent authentication of the 5.1k checkpoint (pending since 5.1l).

## Status
- Protected TEST: not opened. No provider calls, no scored runs, no code, tests, Git, or data changes. 5.1k candidate untouched.
- Independent checkpoint authentication: **pending**; no independent human sign-off.
- Next task: **5.1o — pilot dataset and gold-evidence sourcing** (schema freeze, non-overlap audit, annotator setup), followed by the retrieval-only runner.

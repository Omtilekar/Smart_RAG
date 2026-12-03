# Test results

All benchmark tests used synthetic question fixtures; no held-out question was executed in testing.

1. `.venv/Scripts/python.exe -m pytest tests/test_rag_quality_5_1s_local_dev.py tests/test_rag_quality_5_1r_authorization.py tests/test_rag_quality_5_1q_final.py tests/test_rag_quality_5_1q.py tests/test_rag_quality_5_1p.py tests/test_rag_quality_5_1o.py -q`: **121 passed in 30.35s**, zero failures/skips.
2. After adding reproducibility metadata: `.venv/Scripts/python.exe -m pytest tests/test_rag_quality_5_1s_local_dev.py tests/test_rag_quality_5_1r_authorization.py tests/test_test_access.py tests/test_production_retriever.py tests/test_metrics.py tests/test_input_guards.py tests/test_input_guards_static_safety.py tests/test_input_guard_integration.py tests/test_b7i_input_and_scope.py -q`: **250 passed in 7.02s**, zero failures/skips; one existing Starlette/httpx deprecation warning.

Coverage: deliberate CLI and missing acknowledgment; environment cannot authorize; signed/local isolation; TEST refusal; dataset/scoring/index pins; ID/content/span/evidence/tier/pool/expected-outcome tampering; extra/missing/duplicate/quarantine IDs; fixed output path and replay; cancellation and inherited native-timeout handling; separate B/C scoring; network denial and Python production-write denial; guard/scope mapping and provider-free evaluator source controls. Existing signed-path negative signature, trust, expiry and replay tests passed.

The full repository suite was not run. No test claims OS-level native filesystem isolation or independently authenticated local intent.

Runtime validation outcome: BLOCKED. Unit tests did not exercise Windows asyncio socketpair initialization under the network hook. No further tests or benchmark retries were run after this mandatory runtime failure.

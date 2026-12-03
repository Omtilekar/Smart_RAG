# Test results

All evaluation fixtures were synthetic. No held-out question execution. Counts overlap across commands and must not be summed.

- Receipt + 5.1s + signed 5.1r: 57 passed in 5.80s.
- Windows boundary: 13 passed in 4.68s.
- Related regression selection below: 335 passed in 10.96s, one existing Starlette/httpx deprecation warning, zero failures/skips.
- New CLI lifecycle: 7 passed in 2.50s, zero failures/skips.

Related command:

```text
.venv/Scripts/python.exe -m pytest tests/test_local_run_receipts.py tests/test_local_runtime_boundary.py tests/test_rag_quality_5_1s_local_dev.py tests/test_rag_quality_5_1r_authorization.py tests/test_rag_quality_5_1q_final.py tests/test_rag_quality_5_1q.py tests/test_rag_quality_5_1p.py tests/test_rag_quality_5_1o.py tests/test_test_access.py tests/test_production_retriever.py tests/test_metrics.py tests/test_input_guards.py tests/test_input_guards_static_safety.py tests/test_input_guard_integration.py tests/test_b7i_input_and_scope.py -q
```

Mandatory live preflight subsequently failed at the production-directory mkdir guard. Passing tests do not imply production startup passed. The full repository suite was not run, and no further tests or retries occurred after this blocker.

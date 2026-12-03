# Test results

Focused filesystem/network/receipt/CLI command:

```text
.venv/Scripts/python.exe -m pytest tests/test_local_runtime_boundary.py tests/test_local_run_receipts.py tests/test_rag_quality_5_1t_cli.py -q
```

Result: **39 passed in 10.71 seconds**, zero failures/skips.

Related evaluation and security command:

```text
.venv/Scripts/python.exe -m pytest tests/test_local_run_receipts.py tests/test_local_runtime_boundary.py tests/test_rag_quality_5_1t_cli.py tests/test_rag_quality_5_1s_local_dev.py tests/test_rag_quality_5_1r_authorization.py tests/test_rag_quality_5_1q_final.py tests/test_rag_quality_5_1q.py tests/test_rag_quality_5_1p.py tests/test_rag_quality_5_1o.py tests/test_test_access.py tests/test_production_retriever.py tests/test_metrics.py tests/test_input_guards.py tests/test_input_guards_static_safety.py tests/test_input_guard_integration.py tests/test_b7i_input_and_scope.py tests/test_phase_4_4_full_corpus_vector_index.py -q
```

Result: **375 passed in 15.16 seconds**, zero failures/skips; one pre-existing Starlette/httpx deprecation warning.

The related selection includes the focused tests, so counts must not be added. The full repository suite was not run. No held-out question was executed in tests.

Passing coverage included frozen dataset/evidence/scoring integrity; formal signed authorization; local/signed isolation; receipt lifecycle, replay, concurrency, and crash behavior; protected TEST refusal; bounded scoring mechanics; output path controls; Windows network restrictions; filesystem mutation denial; LanceDB pinned-table write denial; DuckDB read-only update denial; and production retriever contracts.

After the single authorized attempt failed, no tests or benchmark retries were run. A read-only `pip check` reported no broken declared requirements, but the exact runtime `ImportError` message was intentionally not recorded by the benchmark runner.

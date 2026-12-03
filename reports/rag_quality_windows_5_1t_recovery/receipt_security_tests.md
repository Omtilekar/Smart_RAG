# Receipt security tests

`tests/test_local_run_receipts.py`: lifecycle, unique UUIDs, duplicate IDs, authorization reuse, terminal replay, exact claim/acknowledgment mismatch, protected TEST policy refusal, required lock, cross-process concurrent lock rejection, atomic no-overwrite event publication, and os._exit crash recovery to INTERRUPTED.

Combined receipt + existing local/signed suites: **57 passed in 5.80s**. Separate synthetic CLI tests: **7 passed in 2.50s**, covering explicit new-run selection, preflight-only nonconsumption, completed/failed finalization and repeated invocation refusal.

No held-out question was executed. Existing signed-mode isolation tests passed. Previous real receipts and report hashes remain unchanged. No production database was written by these tests; all lifecycle records were temporary fixtures.

# Windows path security tests

Focused command:

```text
.venv/Scripts/python.exe -m pytest tests/test_local_runtime_boundary.py tests/test_local_run_receipts.py tests/test_rag_quality_5_1t_cli.py -q
```

Result: **39 passed in 10.71 seconds**, zero failures/skips.

Coverage included:

- Exact existing protected directory with `exist_ok=True`.
- Equivalent Windows drive-case/separator spelling resolved by filesystem identity.
- Missing directory, outside directory, similar-prefix directory, relative traversal, and file-as-directory rejection.
- Symlink/reparse escape rejection when supported by the host.
- Existing-directory `exist_ok=False` and all attempted new-directory creation.
- Production-root file create, overwrite, append, delete, and rename.
- Pinned LanceDB-table mutation denial and unchanged fixture file size/mtime inventory.
- DuckDB insert denial on a read-only handle.
- Existing Windows Proactor socket-pair exception plus external/loopback/UDP/DNS/provider denials.
- Protected TEST read denial and receipt replay/concurrency/lifecycle controls.

The production path inspection found no symlink or reparse component. Junction handling uses the same Windows reparse-point bit check; the host's temporary symlink test may skip only if Windows refuses creating the test link.

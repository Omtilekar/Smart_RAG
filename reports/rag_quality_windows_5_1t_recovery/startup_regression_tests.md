# Startup regression tests

Windows Proactor initialization under the repaired guard: PASS. Temporary local LanceDB connect/create/open/count: PASS (one synthetic vector row); production fixture files remained unchanged.

Full boundary suite: **13 passed in 4.68s**. No held-out question or model/provider was invoked. Temporary storage was outside production roots.

Production read-only startup preflight: BLOCKED. LanceDB 0.37.1 db.py:735 unconditionally calls Path(uri).mkdir(parents=True, exist_ok=True). The production-root write guard rejected os.mkdir before the filesystem syscall. The temporary fixture test did not expose this because its database path was intentionally writable.

The correct missing regression is opening an existing temporary database placed under a protected root. No fix or extra attempt was made after the production preflight gate failed.

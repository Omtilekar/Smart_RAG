# Filesystem boundary security

The allowance is a capability-scoped no-op, not a write permission. It applies only when all conditions hold:

1. The call originates in the installed LanceDB 0.37.1 `LanceDBConnection.__init__` code object.
2. The stack contains the explicitly approved local DEV `preflight` or `main` code object.
3. The requested path is the exact approved production index root by canonical path and `samefile` identity.
4. The path is absolute, already exists, is a real directory, and contains no symlink/reparse component.
5. LanceDB requested exactly `parents=True, exist_ok=True`.
6. `Path.mkdir` has not already been replaced.

When these checks pass, the wrapper returns without invoking a filesystem operation. All other calls delegate to the original `Path.mkdir`; the audit hook continues to deny production-root mutations.

Tested denials include missing and outside directories, similar textual prefixes, relative traversal, existing files as directories, symlink/reparse escape, existing directory with `exist_ok=False`, new directory creation with either `exist_ok` value, file creation/modification/append/delete/rename, protected TEST reads, arbitrary local/external TCP, UDP, DNS, provider-style HTTP/HTTPS, and direct socket-pair use outside Windows Proactor initialization.

The local retrieval path now exposes only a table pinned to its current version. A mutation attempt against that pinned handle failed. DuckDB contract/source access uses `read_only=True`; a synthetic insert through a read-only handle failed.

Residual limits:

- Python audit hooks cannot contain hostile native code or a separate process.
- The no-op validation and subsequent native database open are separate operations, leaving a residual time-of-check/time-of-use race against an actor with filesystem mutation privileges.
- The table is pinned, but the initial latest-version discovery briefly creates a normal table handle that is not returned to benchmark code.
- Full OS ACL isolation or an immutable snapshot would provide stronger guarantees, but global production permissions were not changed in this task.

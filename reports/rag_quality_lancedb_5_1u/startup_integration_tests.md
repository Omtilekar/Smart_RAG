# Startup integration tests

Temporary integration passed under the repaired network and filesystem guards:

- Windows `ProactorEventLoop` initialized.
- A temporary LanceDB database opened.
- A one-row table was created before protection and reopened afterward through the exact existing-directory no-op.
- The table was pinned to its current version and returned one row.
- A table write was rejected.
- The fixture's enumerated file sizes and mtimes were unchanged.
- No external network request or provider call occurred.

Real production preflight then passed:

- Full frozen evidence/source recomputation succeeded.
- The production root passed canonical and reparse checks.
- LanceDB opened without any directory operation.
- The table was opened pinned to its current version.
- Production schema, scalar indexes, chunk identity, and row count validated.
- Fresh row count: **10,487,096**.
- The production inventory was unchanged across startup.
- No held-out question was executed and no receipt was consumed.

The later authorized run failed while importing the embedding stack, after production table startup but before model construction completed. This is a separate runtime dependency/startup failure, not a LanceDB startup failure.

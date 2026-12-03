# Network boundary security

The sole network exception is the observed Windows standard-library internal signaling pair, verified by code-object identities, object identity, socket family/type and the listener's actual endpoint. There is no hostname allowlist or generic localhost allowance.

Denied operations tested: external TCP to a reserved test address; external UDP sendto; getaddrinfo/gethostbyname; arbitrary localhost ports 11434/8000; local HTTP and alternate HTTPS client paths; direct socketpair outside asyncio; protected TEST file reads; production-root writes. Replacing the module entry point or installing a permissive audit hook cannot remove the existing hook. Network tests raise at Python audit entry before OS connection/transmission; no real provider request was sent.

The immutable closure captures policy/code identities. This is a Python-level cooperative guard, not protection against arbitrary malicious Python introspection, ctypes/native sockets or another process. Stronger native containment requires OS-level isolation. No generation/judge execution path was added. The actual runtime uses only the production embedding/retrieval and deterministic guard components.

13 focused boundary tests passed. The negative matrix uses temporary files and reserved destinations. Fixture API use follows the official LanceDB examples at https://github.com/lancedb/lancedb/blob/main/docs/web/snippets/tables.mdx.

Current limitation: production-root os.mkdir denial also rejects LanceDB's idempotent initialization call on an already existing directory. The guard was not relaxed after this mandatory preflight failure.

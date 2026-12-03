# Local DEV security boundary

LOCAL DEV — AUTOMATED SILVER / CONTRACT EVALUATION

The separate scripts/run_5_1s_local_dev.py CLI requires both --mode local-dev-scored and --acknowledge-local-dev-silver-evaluation. There is no default scored mode, dataset override, output override, environment authorization, API endpoint, or workbench integration. Only the pinned local candidate registry/freeze/scoring/index and exact 50 B + 70 C scope pass.

The acknowledgment records operator intent, not cryptographic authentication. A fixed atomic create-exclusive receipt is consumed before opening the embedding model or benchmark backends. A failure consumes the attempt; deleting local receipts can defeat cooperative replay protection, so this is not an independently controlled ledger. No automatic retry is allowed.

The existing signed CLI, Ed25519 verification, external signer registry, owner binding, expiry, payload validation, and external replay ledger remain in place. The signed runner explicitly rejects a local intent object. Only the internal bounded loop is shared; the local manifest contains no trusted signer or fabricated signature.

Tests use synthetic data. The local mode cannot authorize TEST or a production release. Frozen scoring formulas are unchanged; output includes ranked span coordinates to permit offline recomputation. No overall production-quality PASS or gold validation is implied.

See benchmark_preflight.md for read-only/native-timeout limitations.

Observed limitation: the blanket socket.connect denial also blocks the internal Windows event-loop socketpair, so this implementation currently fails closed before retrieval. It is not operationally ready. No retry was performed.

# Failure taxonomy

LOCAL DEV — AUTOMATED SILVER / CONTRACT EVALUATION

**Infrastructure/setup failure:** the new Python socket.connect denial intercepted Windows asyncio socketpair creation during LanceDB import. No retrieval miss, scope mismatch, guard failure, unscorable answer, or latency sample was observed because no questions ran. The destructor AttributeError is secondary to the blocked event-loop constructor.

This is an implementation/runtime blocker, not evidence of a dataset integrity breach. The consumed local receipt remains in place. No repair or second attempt was made after the failure.

Missing indexed evidence remains unmeasured. A top-k miss must never be interpreted as absence from the index. All 80 quarantined rows remain excluded.

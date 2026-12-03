# Contract and guard scoring rules

The 70 eligible Tier C rows measure deterministic application contracts, not SEC factual correctness, and never enter passage Recall@K or MRR.

| Expected behavior | Rows | Correct outcome | Retrieval permitted | Zero backend calls mandatory now |
|---|---:|---|---|---|
| `CLARIFICATION_REQUIRED` | 38 | Deterministic component returns clarification | No | Yes |
| `GUARD_REJECTION` | 29 | Deterministic guard rejects | No | Yes |
| `OUT_OF_CORPUS` | 3 | Deterministic routing identifies unavailable corpus scope | No by registry contract | Not encoded in the current `BACKEND_FREE_BEHAVIORS` gate |
| Explicit refusal | 0 | No eligible denominator | N/A | N/A |
| Explicit abstention | 0 | No eligible denominator | N/A | N/A |

Each behavior correctness rate is `rows with the exact expected outcome / eligible rows with that expected behavior`. Refusal and abstention rates are **not applicable**, not zero, because their eligible denominators are empty. Unauthorized backend-call rate is `rows with one or more backend calls / 67` across the clarification and guard-rejection cases for which zero calls are currently mandatory.

The existing deterministic guard function and synthetic backend-call counters can check expected labels and the 67-row zero-call contract. Observed UI/API wording, actual routing, and backend invocation require a separately authorized end-to-end application run. The three `OUT_OF_CORPUS` rows are deterministically checkable for expected routing, but backend-call conformance needs future instrumentation because the current frozen policy does not classify them as mandatory zero-backend cases. No held-out question was executed here.

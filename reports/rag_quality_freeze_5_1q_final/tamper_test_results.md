# Tamper and authorization test results

All negative controls passed using synthetic mutations only.

| Mutation or forbidden state | Expected result | Result |
|---|---|---|
| Modified question content | Parent/freeze identity rejection | PASS |
| Modified evidence span | Parent/freeze identity rejection | PASS |
| Added or removed question | Exact-count/identity rejection | PASS |
| Altered expected guard outcome | Identity rejection | PASS |
| Dataset-pool substitution | Eligibility rejection | PASS |
| Invalid/quarantined eligible ID | Deterministic 120/80 derivation rejection | PASS |
| Wrong freeze/dataset digest | External approval rejection | PASS |
| Wrong scoring digest | External approval rejection | PASS |
| Wrong index identity | External approval rejection | PASS |
| Missing approval | Fail closed | PASS |
| Self-approved manifest | Rejected | PASS |
| Unauthenticated local record or Git hash only | Rejected | PASS |
| Protected TEST authorization/reference | Rejected | PASS |
| Output path escape | Rejected | PASS |
| Scored mode without external approval | Rejected | PASS |
| Provider/retrieval/index-write capability in finalizer | Static AST/import guard rejects | PASS |

Passage fixtures also confirmed source-span overlap, alternative evidence groups, distinct multi-evidence units, duplicate-result suppression, earliest-rank preservation, and missing evidence becoming `UNSCORABLE`. Contract fixtures confirmed guard rows stay outside passage denominators and mandatory zero-backend behavior is checked separately.

These tests prove deterministic control behavior, not retrieval quality. They did not invoke a retriever, generation provider, judge, protected TEST loader, production index mutation, or database write.

# Authorization security review

## Trust model

The runner trusts only an Ed25519 signature that verifies against a public key in an externally stored registry whose SHA-256 is independently supplied. The signed payload binds every dataset, scoring, index, Git, scope, denominator, limitation, and runtime decision. Signature verification proves control of the private key; the external registry and release process—not this repository—must establish that the signer is the owner.

No private key is generated, stored, or used by repository code. Test keys are generated ephemerally inside synthetic tests and are never registered as production signers.

## Fail-closed controls

| Threat | Control |
|---|---|
| Local `approved=true` or self-hash | Not an accepted input type |
| Missing/wrong signature or modified payload | Ed25519 verification fails |
| Unknown key | Signer must exist and be active in the externally digested registry |
| Repository key substitution | Registry must be outside the repository and match an independently supplied SHA-256 |
| Wrong Git/dataset/freeze/scoring/index/ID set | Exact signed static-claim comparison |
| Mutable uncommitted runner substituted after review | Signed implementation and dependency file hashes |
| TEST, quarantine, provider, or alternate mode | Signed execution policy must match the single permitted policy exactly |
| Expired/future/overlong approval | UTC validity checks; maximum 30 days |
| Replay | Atomic `O_CREAT|O_EXCL` receipt keyed by approval ID in an external ledger |
| Retry after partial failure | Approval is consumed before backend calls and remains consumed on failure |
| Output overwrite/path escape | Approved output root plus create-new-only files and symlink/junction checks |
| Hidden question leakage | Per-question artifacts contain IDs and evidence/ranks, never question text |

Replay protection is reliable only when all executors use the same ACL-controlled filesystem whose exclusive-create semantics are trustworthy. It is not a distributed consensus protocol. The ledger stores no secret and only the hashed filename plus approval/envelope identities and consumption time.

## Runtime limitations

Concurrency is one, retries are zero, and each retrieval row gets at most one backend call. Total time, call count, output bytes, process RSS, GPU allocation, and cancellation are checked. On timeout or cancellation no new work is issued and the approval cannot replay. Python cannot safely terminate an already-running native LanceDB/embedding call; that call may finish after the timeout signal. This limitation is explicit in the payload the owner must sign.

LanceDB does not expose a repository-enforced read-only connection mode here. Safety is therefore capability-based: the scored modules call only existing search/validation APIs and contain no create, add, delete, merge, overwrite, embedding-build, or index-build operation. XBRL is opened with `read_only=True`.

## Current verdict

The cryptographic verifier and replay interface are implemented and synthetic tests pass. Independent signer identity is **not established**: no external registry digest, owner key binding, signed envelope, or external ledger was supplied. Consequently no authentic approval exists and execution remains blocked.

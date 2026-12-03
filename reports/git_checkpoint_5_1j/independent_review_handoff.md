# Review and repair handoff

**Independent authentication and human sign-off remain pending.** This workflow authored the candidate and cannot independently attest it. No checkpoint was created.

Repair the verifier and candidate specification as a new reviewed candidate identity so that both states are explicit and verifiable: (1) a provisional overlay on baseline `8cce38c45f5b70fa015a4a99106b5807a7408470`, and (2) a clean checkout of the subsequently authorized checkpoint, with the baseline as the actual commit parent and candidate files tracked in that commit. Authenticate the committed Git tree or an independently supplied digest; do not relax path, content, modes, parent, or tamper checks. Define line-ending behavior for canonical JSON and the patch under `core.autocrlf=true`. Add meaningful tests that exercise a real isolated committed checkout, not just the pre-commit overlay. Resolve or explicitly assess staged patch whitespace diagnostics and perform an appropriately scoped secret scan.

Reconstruct from the repaired package, rerun all required gates, independently authenticate the identity and request a separately authorized controlled checkpoint. Protected TEST and production/network release remain not ready.

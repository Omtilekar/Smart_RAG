# Owner approval instructions

No approval has been issued. These steps must be performed by the owner or an independently controlled release system; the evaluator must not create or use the private signing key.

1. Review `reports/rag_quality_freeze_5_1q_final/freeze_candidate_manifest.json`, all 120 IDs in `eligible_subset.md`, all 80 exclusions in `quarantine_audit.md`, and the passage, contract, threshold, and coverage reports.
2. Review `owner_approval_payload.json`. Confirm the exact identities, 50/70 denominators, zero quarantined authorization, descriptive-only policy, silver/no-human-gold limitations, missing-evidence policy, metadata/filter limitations, zero-cloud policy, and runtime/cancellation bounds.
3. In the owner-controlled system, assign a unique `approval_id`, select the already trusted Ed25519 signer ID, and set UTC issue/not-before/expiry times. Do not exceed 30 days.
4. Canonicalize the completed payload exactly as documented in `approval_payload_schema.md` and sign those bytes with the owner-controlled Ed25519 private key. The private key must never enter this repository, runner, report directory, command line, or environment.
5. Build the signed envelope shown in the schema. Store it outside the repository and outside the runner's writable report directory.
6. Maintain an external trust registry such as:

```json
{
  "schema_version": "owner_trust_registry_v1",
  "signers": {
    "OWNER_SIGNER_ID": {
      "algorithm": "Ed25519",
      "owner_identity": "INDEPENDENTLY VERIFIED OWNER IDENTITY",
      "public_key_pem": "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----\n",
      "status": "ACTIVE"
    }
  }
}
```

The signer-to-owner association and registry SHA-256 must be established and delivered independently—for example by the owner-controlled release system. Merely placing this registry on disk does not establish trust.

7. Provision an ACL-controlled ledger directory outside the repository and report directory. It must support atomic exclusive file creation and be shared by every executor that could consume this approval.
8. From the independently controlled release context, run exactly once:

```text
.venv\Scripts\python.exe scripts\run_5_1r_benchmark.py --approval-envelope <external-signed-envelope.json> --trusted-signer-registry <external-trust-registry.json> --trusted-registry-sha256 <independently-supplied-sha256> --ledger-dir <external-ledger-directory>
```

The script revalidates the frozen dataset and identities before loading the model/index. It consumes the approval atomically before backend calls, never retries, and writes only new result artifacts. A failed or interrupted run burns the approval; issue a new approval ID only after reviewing the failure.

Do not use `owner_approval_payload.json` directly as proof. It is unsigned and contains placeholders. Do not sign after observing benchmark results, change thresholds after execution, reuse an approval, or authorize TEST/providers/quarantined rows through side channels.

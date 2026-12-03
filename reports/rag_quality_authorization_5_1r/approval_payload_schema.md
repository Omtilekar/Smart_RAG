# Owner approval payload schema

Schema: `rag_quality_owner_approval_5_1r_v1`. The unsigned instance is `owner_approval_payload.json`. Every field is mandatory; unknown fields are rejected.

## Canonical form

The owner signs the UTF-8 bytes produced by JSON serialization with keys sorted recursively, separators `,` and `:`, no insignificant whitespace, `ensure_ascii=false`, and non-finite numbers forbidden. The signature covers the payload object only. Changing one byte of its canonical content invalidates the signature.

The prepared file contains five placeholders that the owner/release system must replace before signing:

- `approval_id`: unique 8–128 character identifier using letters, digits, `.`, `_`, `:`, or `-`.
- `owner_signer_id`: identifier already bound to the owner in the independently controlled trust registry.
- `issued_at_utc`, `not_before_utc`, and `expires_at_utc`: RFC3339 UTC timestamps. The validity interval must be positive and at most 30 days.

## Bound claims

The payload binds:

- Project `production-rag`, purpose `rag_quality_5_1r_retrieval_only_dev`, and Git checkpoint `11513fea1576cf7111321e7fb712776f67d2bdcd`.
- Exact SHA-256 identities of the uncommitted authorization module, bounded runner, scored entry script, frozen scoring runner, and dependency file. This closes the gap between the checkpoint and new untracked implementation.
- Parent dataset, parent registry, 120-row freeze, scoring specification, production index, exact eligible-ID set, and exact quarantined-ID set digests.
- Parent/eligible/quarantine inventory of 200/120/80; authorization of exactly 50 Tier B retrieval and 70 Tier C contract rows; authorization of zero quarantined rows.
- Tier counts, passage/contract rule file hashes, scoring-rule hash, and explicit denominators: passage 50 maximum, clarification 38, guard rejection 29, out-of-corpus 3, mandatory-zero-backend 67.
- Missing/malformed evidence treatment, missing-index treatment, and duplicate-hit policy.
- `DESCRIPTIVE_ONLY_NO_QUALITY_GATE`; no post-result quality threshold may be inferred.
- Automated silver labels, no human gold, narrative topic bias, absent accession/section metadata, and CIK/year filter saturation.
- One retrieval-only scored DEV execution; read-only index/structured data; no TEST, quarantine, generation, judge, or cloud/provider access.
- Bounds: 120 questions, 50 retrieval calls, zero retries, concurrency one, 120 seconds per question, 7,200 seconds total, 50 MiB output, 28 GiB process RSS, and 7.5 GiB allocated GPU memory.
- Timeout behavior: stop issuing work and never retry; an already-running native query may finish because Python cannot forcibly cancel it safely.

## Signed envelope

The independently produced input is:

```json
{
  "algorithm": "Ed25519",
  "envelope_schema_version": "signed_owner_approval_envelope_v1",
  "payload": { "...": "the completed exact payload" },
  "signature_base64": "BASE64_ED25519_SIGNATURE_OVER_CANONICAL_PAYLOAD",
  "signer_id": "THE_SAME_TRUSTED_SIGNER_ID"
}
```

The verifier accepts only Ed25519. It loads the public key from an external `owner_trust_registry_v1` file, requires the registry to reside outside the repository, and requires its exact SHA-256 from the independent release boundary. A repository key, locally selected replacement registry, plain approval JSON, self-computed hash, or environment flag is not authority.

The verifier rejects missing/extra fields, duplicate JSON keys, non-finite values, malformed signatures, unknown/inactive signers, non-Ed25519 keys, payload tampering, identity/count/policy mismatch, future or expired approvals, validity over 30 days, and replay.

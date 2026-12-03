# External owner approval handoff

**This file is a handoff template, not approval.** Task 5.1r remains unauthorized.

The owner must review the dataset scope, exact eligible IDs, matching rules, metric denominators, quarantine policy, automated-only/no-human-gold limitations, thresholds, and retrieval-only permission. Approval must be stored in a separately controlled system and authenticated either by a verified detached signature or a verified authenticated Git object with documented reviewer identity. A Git hash alone, a local file, a manifest flag, or an environment variable is insufficient.

## Identities to approve

- Freeze candidate digest: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- Parent manifest canonical digest: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- Parent registry digest: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- Eligible question-ID digest: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`
- Scoring specification digest: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- Production index identity: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`
- Dataset classification: `CANDIDATE_HELDOUT`; protected TEST authorization must remain false.

## Owner record template

Complete this record outside this repository, canonicalize as UTF-8 JSON with sorted keys and compact separators, authenticate it, and provide both its trusted SHA-256 and the trusted freeze digest to the later runner.

```json
{
  "accepts_automated_only_limitations": true,
  "accepts_matching_rules": true,
  "accepts_metric_denominators": true,
  "accepts_no_human_gold": true,
  "accepts_quarantine_exclusion": true,
  "approval_provenance": "DETACHED_SIGNATURE_VERIFIED",
  "approval_schema_version": "eligible_subset_owner_approval_v1",
  "dataset_classification": "CANDIDATE_HELDOUT",
  "eligible_question_ids_digest_sha256": "ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384",
  "freeze_candidate_digest_sha256": "e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f",
  "index_identity_hash": "158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501",
  "owner_authorizes_retrieval_only_dev_run": true,
  "parent_registry_digest_sha256": "791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe",
  "protected_test_authorized": false,
  "provenance_reference": "REPLACE_WITH_OWNER_CONTROLLED_SIGNATURE_OR_OBJECT_REFERENCE",
  "scoring_specification_sha256": "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf",
  "threshold_decision": "REPLACE_WITH_ACCEPT_PROPOSED_OR_DESCRIPTIVE_ONLY_NO_QUALITY_GATE"
}
```

For authenticated Git provenance, use `AUTHENTICATED_GIT_OBJECT_VERIFIED` only after verifying the object signature, signer identity, review authority, and exact record bytes. The later process must independently obtain the trusted approval-record digest and freeze digest from that external boundary. Recompute the candidate with the manifest commands, compare every bound identity, and call `check_external_approval`; any mismatch keeps scored mode closed.

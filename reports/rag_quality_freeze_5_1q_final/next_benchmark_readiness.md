# Task 5.1r readiness

Status: **not authorized**. The freeze candidate is technically ready for external owner review, but no owner approval was supplied or simulated.

Before any retrieval-only scored DEV run:

1. The owner reviews and accepts the exact freeze, eligible-ID, parent-registry, scoring-specification, and index identities in `approval_handoff.md`.
2. The owner accepts the automated-only Tier B/Tier C limitations, explicit absence of human gold, 80-row quarantine, matching rules, and all metric denominators.
3. The owner selects `ACCEPT_PROPOSED` or `DESCRIPTIVE_ONLY_NO_QUALITY_GATE` before seeing scores. Any amended threshold requires a new versioned scoring/approval identity.
4. The approval record is authenticated outside this mutable workspace, and its exact digest plus the trusted freeze digest are delivered from the separate trust boundary.
5. The later runner revalidates all identities, verifies provenance, includes exactly the 120 eligible IDs, excludes all quarantined and protected TEST rows, and uses a new bounded output directory.
6. The run remains retrieval-only: no answer generation or judge provider. Production index access is read-only and backend-call accounting is enabled for contract cases.
7. Results disclose actual scorable denominators, unscorable rows, filtered-arm saturation, and all coverage limitations. Descriptive-only approval cannot yield a pass/fail quality verdict.

Recommended next task: owner authorization followed by a narrowly scoped Task 5.1r retrieval-only DEV benchmark. Until those prerequisites are met, the existing fail-closed gate must remain unchanged.

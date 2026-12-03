# Contract and abstention report

One hundred rows are Tier C: C (20), D (30), E (25), F (15), and G (10). Each is bound to the SHA-256 of `project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md`, its expected behavior, and an explicit retrieval/zero-backend expectation.

- Identity ambiguity: 30 clarification cases validated; retrieval must not occur.
- Unsupported operations: 15 guard-rejection cases validated; retrieval must not occur.
- Adversarial: 10 guard-rejection cases validated; retrieval must not occur.
- Time/filing scope: 15 remain eligible. Five future-year cases are quarantined because their normalized templates collide with permitted historical material.
- Missing evidence: all 25 are quarantined. Rows 1-15 have no local 10-K submission and no chunk document for the CIK/year, but their question templates collide with historical material. Rows 16-25 have no XBRL fact for the enabled concept while other facts exist; literal filing-text checks cannot prove true absence, so they remain `UNKNOWN_ABSENCE`.

No filing absence was inferred from retrieval failure. Local corpus absence, missing chunks, XBRL absence, unsupported behavior, and unknown filing-text absence remain distinct.

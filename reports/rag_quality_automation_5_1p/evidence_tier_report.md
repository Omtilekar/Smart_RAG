# Evidence tier report

| Classification | Count | Verification | Interpretation |
|---|---:|---|---|
| Tier A | 0 | Independent corroboration required | None promoted |
| Tier B | 50 | Verbatim quote, exact quote hash, stable chunk UID, CIK/FY/form, unique submission accession | Automated silver estimate, not gold |
| Tier C | 100 | Expected behavior and actual contract hash; missing-evidence subclasses checked separately | Contract conformance, not SEC factual truth |
| `SOURCE_LINKED_EXACT_NOT_TIER_A` | 50 | Same-source SEC XBRL consistency | Quarantined pending independent corroboration |

The custom exact-fact classification is intentionally invalid for Task 5.1q automated eligibility. This prevents same-store consistency from impersonating Tier A.

Tier B rows preserve unreviewed claim provenance. Tier C rows record whether retrieval is expected and whether zero backend calls are required. No automated status changes human review state.

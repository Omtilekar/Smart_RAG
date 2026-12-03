# Evidence tier attestation

| Tier | Attested rows | Available precursor | Result |
|---|---:|---|---|
| A - deterministically verified | 0 | 50 exact-fact rows | Not Tier A: same XBRL store family as product; no independent corroboration |
| B - automatically evidence-linked | 0 | 12 narrative rows with exact spans | Not assigned by 5.1p; claims are unreviewed silver drafts and stable chunk IDs are absent |
| C - contract-derived | 0 | 100 rows in categories C-G | Not assigned by 5.1p; implemented-contract traceability was not attested row by row |
| Unassigned | 162 | all 5.1o candidate rows | Excluded |

Tier A promotion requires positive checks for CIK, fiscal year, reporting period, form, concept, numeric value, unit, scale, source identity, and genuinely independent corroboration. A second query against the product's source store is not independent.

Tier B is always reported as a silver-label estimate. The evidence pointer and claim provenance do not establish factual truth, and source-selection bias remains material.

Tier C is scored only as contract conformance. Guard, clarification, refusal, and correct abstention cases do not enter passage Recall or MRR denominators when retrieval is correctly bypassed.

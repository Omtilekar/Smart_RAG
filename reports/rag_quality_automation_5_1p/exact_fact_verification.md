# Exact-fact verification

| Result | Count |
|---|---:|
| Existing exact-fact rows | 50 |
| Same-source consistency passed | 50 |
| Primary-fact conflicts | 0 |
| Unit/value/magnitude/sign conflicts | 0 |
| Independently corroborated | 0 |
| Tier A | 0 |
| Quarantined | 50 |

Each row was checked against the read-only XBRL facts store for accession, company, CIK, fiscal year, FY reporting period, form 10-K, concept, value, unit, magnitude, sign, `ddate`, and `qtrs`. Primary facts exclude segment/coreg facts. The verification source is the same SEC bulk-data family used by the product, so these results prove consistency only.

No filing-document table extraction or distinct external source was available to establish independent corroboration. Amendment/conflict handling remains bound to the selected 10-K accession and primary fact; no conflict was silently resolved.

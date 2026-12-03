# Tamper test results

Focused result: **43 passed, 0 failed, 0 skipped**. Related portable regression: **281 passed, 5,454 deselected, 0 failed, 0 skipped**, with one unrelated deprecation warning. No real dataset retrieval occurred.

| Negative case | Expected behavior | Result |
|---|---|---|
| Modified question text | dataset digest mismatch | PASS |
| Replaced source-evidence hash | dataset digest mismatch | PASS |
| Modified expected behavior | dataset digest mismatch | PASS |
| Changed dataset pool | dataset digest mismatch / loader classification rejection | PASS |
| Unexpected additional row | dataset digest mismatch | PASS |
| Missing/changed required row | same canonical row-set binding | PASS by mechanism |
| Removed quarantine status | dataset digest mismatch | PASS by mechanism |
| Tier A promotion without independent corroboration | eligibility rejection | PASS |
| Tier B without silver uncertainty | eligibility rejection | PASS |
| Tier C without implemented contract | eligibility rejection | PASS |
| Altered scoring threshold/spec | scoring-spec digest mismatch | PASS |
| Wrong scoring-spec version | authorization gate rejection | PASS by gate |
| Wrong index identity | authorization gate rejection | PASS |
| Locally recomputed/untrusted approval | external authorization digest rejection | PASS |
| Protected TEST classification/hash/path/row | loader rejection | PASS (existing 5.1o tests) |

Canonical hashing covers the complete sorted row objects, so source evidence, expected behavior, eligibility/quarantine status, pool, row additions, and row removals are bound together. This is tamper detection, not independent authentication.

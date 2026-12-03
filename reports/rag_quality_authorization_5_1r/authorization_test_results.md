# Authorization and bounded-run test results

Synthetic keys and synthetic question fixtures only were used. Synthetic public keys exist only in temporary test data and are not trusted production keys.

| Control | Result |
|---|---|
| Valid Ed25519 envelope | PASS |
| Missing/wrong signature and modified payload | PASS — rejected |
| Unknown/inactive or registry-digest-mismatched signer | PASS — rejected |
| Wrong dataset, scoring, index, Git, eligible set, or quarantine set | PASS — rejected |
| Unauthorized execution policy/mode | PASS — rejected |
| Future/expired/overlong approval | PASS — rejected |
| Atomic approval consumption and replay | PASS — second use rejected |
| Unsafe output escape/overwrite | PASS — rejected before consumption |
| Tier B Recall/MRR/coverage mechanics | PASS |
| Tier C correctness and zero-backend isolation | PASS |
| No denominator blending | PASS |
| Per-question exception without retry | PASS |
| Per-question timeout and cancellation | PASS — remaining work not issued |
| RSS/GPU bound before backend access | PASS — rejected |
| At-most-once backend execution | PASS |
| No provider/TEST imports and read-only XBRL construction | PASS |

Focused command covering the new suite plus freeze, TEST, production-retriever, and 5.1k controls: **105 passed**, one existing Starlette/httpx deprecation warning.

Related evaluation/security selection: **366 passed, 5,418 deselected**, with the same warning. These tests prove control behavior only; they did not load the embedding model, open the production index, execute held-out questions, measure quality, or authenticate an owner.

# Repair summary

Starting and ending branch/HEAD: `main` / `8cce38c45f5b70fa015a4a99106b5807a7408470`. No staging, commit, tag, push, or history rewrite. The working tree was already dirty; its historical prompt deletions and unrelated edits were preserved.

Task diff: `src/api/query_contract.py` (proposal diagnostics and advice refusal), `src/guards/input.py` (exact imperative `disregard` word match), and `tests/test_b7t_proposal_policy.py` (one temporal-comparison negative case). No other test expectation was edited, skipped, or marked xfail. `git diff --check` passes. Task source/test diff: 3 files, 40 insertions, 16 deletions.

The proposal diagnostic now demotes ordinary uses of one-word registrant names; normalizes explicit `fiscal yr`, colon, and two-digit FY labels before the existing extractor; recognizes six bounded personal recommendation phrasings; detects operative override phrases while excluding explicitly reported `said` quotes from the *advisory* flag; recognizes `years back`; treats `most recent` as an item description when anchored by a fixed FY 10-K; and distinguishes explicit company comparison cues from possessive relationships and relative-to-prior-year language. Existing typed CIK selection, task parsing, confirmation digest, plan store, and executor were not changed.

The input guard now matches the whole word `disregard`, retaining imperative rejection without blocking `disregarded` in historical filing prose. The guard's other injection, advice, PII, length, and domain checks remain in their original order.

This is deterministic, bounded heuristic repair. Other linguistic paraphrases may still be misclassified by the advisory layer; typed authorization remains the execution boundary. The frozen B7u5/B7v identity checks require a new reviewed candidate snapshot to describe this repaired working tree. Their historical records were not rewritten.

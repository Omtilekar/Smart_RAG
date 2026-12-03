# Automated verification results

Build command:

`python scripts/build_5_1p_automation.py`

The deterministic verifier checked schema, 200-row category targets, unique IDs, evidence-record coverage, record hashes, source metadata, narrative quote/chunk linkage, exact-fact consistency, Tier A independence, Tier C contracts, negative-evidence uncertainty, contamination, eligibility, file hashes, local manifest digest, pool isolation, and scoring-spec continuity. Result: **0 verification errors**.

Synthetic mutation tests cover valid A/B/C, false Tier A promotion, missing narrative source/span, evidence-hash mismatch, wrong CIK/year/form, unit mismatch, conflicting facts, uncertain absence, contamination, invalid eligibility, manifest/file tampering, protected TEST rejection, scored-mode refusal, provider absence, and read-only source construction.

Test results: **55 focused passed** and **293 related passed**; no failures or skips. The related run deselected 5,454 tests and emitted one unrelated Starlette deprecation warning.

The generated verification artifact records 50/50 same-source exact consistency, 0 independent exact corroborations, 0 exact conflicts, 15 local source/chunk absences, 10 unknown text absences, and 20 known template collisions.

No real retrieval score was calculated. No question text was sent to an application, embedding model, generator, judge, or provider.

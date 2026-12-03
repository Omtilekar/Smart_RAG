# Task 5.1p automated evidence recovery

## Verdict

**CONDITIONAL - AUTOMATED EVIDENCE GAPS**

The 162 Task 5.1o rows were retained with their IDs and question text. Twelve existing narrative rows received corrected stable chunk bindings, and 38 deterministic source-linked narrative rows were added, producing the intended 200-row category distribution. No row is `GOLD_APPROVED`.

Evidence classification is deliberately conservative: 50 Tier B silver narratives, 100 Tier C contract-derived rows, zero Tier A rows, and 50 exact facts classified `SOURCE_LINKED_EXACT_NOT_TIER_A`. All exact facts passed same-XBRL-store consistency, but none has independent corroboration.

Automated eligibility: 120 eligible and 80 quarantined. Quarantine comprises 50 exact facts without independent evidence, 20 known historical template collisions, and 10 missing-evidence rows whose filing-text absence remains unknown.

## Safety and Git state

- Start/end branch and HEAD: `main`, `11513fea1576cf7111321e7fb712776f67d2bdcd`.
- Staged entries: 0. Existing 11 modified tracked files and 111 intentionally deleted historical prompts were preserved.
- Source access: `data/xbrl.duckdb` with `read_only=True`; immutable normalized/chunk artifacts read only; production LanceDB not opened or modified.
- Production index identity recorded from the frozen configuration: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`, 10,487,096 rows, exact cosine, Qwen3-Embedding-0.6B. Accession, period end, filed date, and section title remain unavailable for comparison.
- Protected TEST content: not opened. Scored held-out retrieval: not run. Generation/judge/provider calls: 0. DuckDB/index writes: 0.
- Task 5.1q scoring digest remains `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`; the runner file remained unchanged.

Local unauthenticated candidate-manifest digest: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`. This is integrity metadata, not owner authorization or a freeze.

## Tests

- Focused 5.1o/5.1p/5.1q: **55 passed**, 0 failed, 0 skipped.
- Related evaluation/security selection: **293 passed**, 5,454 deselected, 0 failed, 0 skipped; one unrelated Starlette deprecation warning.

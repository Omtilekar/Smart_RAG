# Task 5.1q final summary

## FREEZE CANDIDATE READY — OWNER AUTHORIZATION REQUIRED

The complete 200-row Task 5.1p registry and its evidence records were independently revalidated. Deterministic policy derived **120 eligible** and **80 quarantined** rows without changing eligibility, parent artifacts, or scoring rules.

Eligible distribution:

- Categories: narrative 50; time/filing scope 15; identity ambiguity 30; unsupported operations 15; adversarial 10.
- Tiers: Tier B 50; Tier C 70; Tier A 0.
- Behaviors: narrative answer 50; clarification 38; guard rejection 29; out-of-corpus 3.

The exclusion-reason combinations are 50 uncorroborated exact facts, 20 known contamination collisions, and 10 unknown filing-text absences. By category, the 80 rows are 50 exact facts, 5 time/filing-scope cases, and 25 missing-evidence cases, as detailed in `quarantine_audit.md`. Reasons are preserved as row-level lists so any future overlap remains explicit. The rows remain auditable in the parent registry and are excluded from all eligible denominators.

Key identities:

- Parent dataset canonical digest: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- Parent registry digest: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- Eligible-ID digest: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`
- Freeze candidate digest: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- Scoring specification digest: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- Production index identity: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`

Passage Recall@5, Recall@10, MRR, and full-evidence coverage use only scorable Tier B narrative rows (maximum denominator 50), with exact chunk/span matching and no duplicate or semantic-judge credit. Contract behavior uses separate denominators of 38 clarification, 29 guard rejection, and 3 out-of-corpus rows; the current mandatory zero-backend denominator is 67. No quality thresholds are approved. Recall@5, MRR, coverage, and latency remain unset; Recall@10 is report-only. The owner must accept the proposals or select descriptive-only interpretation before a run.

Tests: 68 focused/5.1o/5.1p/5.1q tests passed; the broader related suite passed 306 tests with 5,454 deselected and one deprecation warning. All freeze tamper and approval negative controls passed.

Git safety: starting and ending branch `main`, HEAD `11513fea1576cf7111321e7fb712776f67d2bdcd`, with 0 staged entries, 11 pre-existing modified tracked paths, and 111 pre-existing tracked deletions. Those owner changes and historical prompt deletions were preserved. No commit, stage, reset, tag, push, deploy, or production behavior change occurred.

Protected TEST content was not opened; only its manifest identity was recorded. The production index was not opened. DuckDB evidence validation used read-only access. No held-out retrieval, answer generation, judge, cloud call, or local LLM/provider call occurred.

Blocker: an externally authenticated owner record matching `approval_handoff.md` does not yet exist. A locally computed digest is not authority, and Task 5.1r remains fail-closed. Recommended next task is explicit external owner authorization, then a bounded retrieval-only DEV benchmark.

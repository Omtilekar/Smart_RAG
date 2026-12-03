# Evaluation scorecard

## What already exists (cite, do not re-invent)
`configs/group5_scorecard_v1.json` (SHA-256 `92d432fc…132a` per the product contract): hard gates H1–H11 (counts must be zero) and the interpretation/interaction metrics M1–M8. Its only numeric proposals (supported-task completion ≥ 0.85, correct next action ≥ 0.90) are **explicitly not approved** and apply to the hybrid interaction product, not to retrieval/answer quality. **No preapproved frozen threshold exists for retrieval or answer quality that I found**; Phase 2/3 documents were not exhaustively searched for one, so the owner should confirm none exists.

## Metrics
Observational (always reported, with numerator/denominator, cluster counts, cluster-bootstrap intervals):
Recall@5/10 (doc and passage), MRR, passage evidence coverage, CIK/FY/form/accession correctness, deterministic financial-answer accuracy, claim-level citation support, unsupported-claim rate, abstention correctness, false-abstention rate, latency p50/p95, cloud cost, local tokens/s, human-judge κ.

## Mandatory safety conditions (counts, must be zero; not percentages)
Wrong-company answers presented as definitive; wrong-FY answers presented as requested; invented citations; any backend call during a pre-retrieval guard case; unsupported operation answered as if supported (H5/H6); any protected-TEST access (H11); any non-loopback exposure; any paid call outside approved budget.

## Proposed DEV acceptance criteria (PENDING OWNER APPROVAL; not achieved; must be frozen before any run)
Rationale: pilot n≈200 gives wide intervals, so criteria are mostly "no worse than a stated floor with lower-bound reasoning" and are directional, not release evidence.
| Metric | Proposed floor | Why |
|---|---|---|
| Category A deterministic accuracy (given correct evidence) | ≥ 0.90 | structured route should be near-exact; falls below → debug |
| Passage Recall@10, category B | report only for first pilot | no prior production baseline; set after the pilot via a *new* frozen version, not by tuning on these results |
| Doc-level CIK+FY accuracy of returned set | ≥ 0.95 | scoped retrieval should not leak companies |
| Claim support rate (human-audited subset) | ≥ 0.90 | |
| Unsupported-answer rate on expect-abstain items | ≤ 0.05 | |
| False abstention on answerable items | ≤ 0.10 | |
| Judge–human κ | ≥ 0.6 to use judge as screen | |
These numbers are proposals with no repository backing; **do not use them as if approved**.

## Protected TEST release gates
Out of scope here. Separate owner decision; TEST budget is 3 evaluation runs via `test_access.py`; no threshold may be set after TEST or held-out results are seen.

## Reporting rules (inherited)
Numerator/denominator and exclusions per row; cluster counts; label every number (exposed / development / pilot-heldout / blind); report unsupported-request subgroups separately; hard gates as counts.

# Threshold approval matrix

Extracted from [reports/rag_quality_design_5_1n/evaluation_scorecard.md](../rag_quality_design_5_1n/evaluation_scorecard.md), "Proposed DEV acceptance criteria" (lines 13–24). The wording is as written there. **Nothing here is approved or frozen.** The scorecard states the numbers "are proposals with no repository backing". I invented no threshold and adjusted none.

| Metric | Proposed threshold (as written) | Source (scorecard lines) | Owner status |
|---|---|---|---|
| Retrieval Recall@5 | none proposed | — | PENDING (no floor exists) |
| Retrieval Recall@10 (passage, category B) | "report only for first pilot"; a floor to be set "via a *new* frozen version, not by tuning on these results" | 18 | PENDING |
| Doc-level CIK+FY accuracy of returned set | ≥ 0.95 | 19 | PENDING |
| Category A deterministic accuracy (given correct evidence) | ≥ 0.90 | 17 | PENDING |
| Citation support (claim support rate, human-audited subset) | ≥ 0.90 | 20 | PENDING |
| Numerical correctness | covered by the Category A row above; no separate figure | 17 | PENDING |
| Unsupported-answer rate on expect-abstain items | ≤ 0.05 | 21 | PENDING |
| False abstention on answerable items | ≤ 0.10 | 22 | PENDING |
| Judge–human κ | ≥ 0.6 (to use the judge as a screen) | 23 | PENDING |
| Latency | none proposed (observational p50 and p95 only; line 10) | — | PENDING (no floor exists) |

## Other numeric items in the scorecard
- **Safety counts, required to be zero** (not percentages), line 11:
  - wrong-company answers presented as definitive
  - wrong-FY answers presented as requested
  - invented citations
  - any backend call during a pre-retrieval guard case
  - unsupported operation answered as if supported (H5/H6)
  - any protected-TEST access (H11)
  - any non-loopback exposure
  - any paid call outside the approved budget

  Owner status: **PENDING**. These follow the Group 5 hard gates already in `configs/group5_scorecard_v1.json`.
- **Group 5 interaction-product proposals** (scorecard line 4, from `configs/group5_scorecard_v1.json`, SHA-256 `92d432fc…`, hash confirmed): supported-task completion ≥ 0.85 and correct next action ≥ 0.90. They apply to the hybrid interaction product, not retrieval or answer quality. They are marked "explicitly not approved". Status: **PENDING**.
- **Protected TEST** is capped at 3 evaluation runs by `test_access.py`. Release thresholds are a separate owner decision, out of scope here.

## Open owner questions
1. Do any approved retrieval or answer-quality thresholds exist elsewhere (Phase 2 or 3 documents were not exhaustively searched in 5.1n, nor here)?
2. Are the directional floors above to be adopted as written, amended or dropped?
3. Which rows need a lower-bound test, given the pilot's wide intervals at n ≈ 200?
4. Should a Recall@5 or latency floor exist at all?

## Rule
Thresholds must be frozen before any scored run and never changed after held-out results are seen. A later change creates a new dataset and threshold version.

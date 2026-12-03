# Contamination report

Checks were rerun against permitted Phase 2 DEV material, CI samples, Group 3 tuning manifests, non-protected split metadata, all 5.1o questions, and new 5.1p questions. Protected TEST questions and answers were not read, so global clearance is impossible.

| Finding | Count |
|---|---:|
| Exact duplicate | 0 |
| Normalized duplicate | 0 |
| Near/template duplicate | 20 |
| Repeated historical CIK | 0 |
| Repeated historical CIK/year/tag | 0 |
| Answer leakage | 0 |

The 20 known collisions are `cand-C-006` through `cand-C-010` and `cand-E-001` through `cand-E-015`, each similarity 1.0 after entity/number template normalization. They were quarantined, not relabeled clean. None of the 38 new narratives collided.

All non-colliding rows are `CLEAN_AGAINST_AVAILABLE_SOURCES`, meaning only the bounded sources above. Protected TEST overlap and broader external leakage remain unknown. The single employee-count extraction pattern is separately disclosed as source-selection bias rather than concealed as broad narrative coverage.

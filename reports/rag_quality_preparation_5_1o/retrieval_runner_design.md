# Retrieval-only runner design

Module: [src/eval/retrieval_runner.py](../../src/eval/retrieval_runner.py). CLI: `python -m src.eval.retrieval_runner --dataset <file> [--mode …]`.

## Modes
| Mode | Retrieval | Permitted datasets | Notes |
|---|---|---|---|
| `preparation` (**default**) | none | all three pools | Validates the schema and evidence links, then reports counts. Offline and non-scoring |
| `mechanics` | yes, with an injected or live retriever | Pool C fixtures and Pool A regression only | `--live-retrieval` is required for the real index; `--dry-run` plans without calling. Candidate held-out rows are refused, even unscored |
| `scored` | **never** | — | Always raises. `check_scored_gate()` lists unmet prerequisites. Even with every gate recorded it says "not implemented in Task 5.1o" |

Scored mode cannot be reached by a flag, a default or a fallback. It needs a future task that also supplies the execution code.

## Scored-mode prerequisites (all enforced by `check_scored_gate`)
1. Owner approval of the scored run is recorded.
2. Acceptance thresholds are frozen.
3. Metric and matching rules are frozen.
4. The dataset freeze digest equals a **trusted digest supplied externally**. A digest the runner computes from local files is labelled "integrity only, NOT owner approval".
5. Every row is `GOLD_APPROVED`, and the dataset is the candidate held-out pool.

## Fail-closed gates (all tested)
- Unknown classification, or schema or `dataset_pool` mismatch: refused.
- Protected classifications (`PROTECTED_TEST`, `TEST`, `FINAL_TEST`, `RESTRICTED`): refused.
- Protected TEST is identified by:
  - path identity (`os.path.samefile` against `test_access.TEST_PATH`)
  - the file's SHA-256 against the manifest `test_sha256`
  - row IDs against the manifest's TEST assignments
  - a `split == "test"` row key

  It is **not** identified by filename. A TEST-looking filename on innocuous content is accepted, and a sneaky filename on the real TEST file is refused.
- Missing split manifest: refused (isolation cannot be proven).
- Invalid rows, duplicate IDs or cross-pool text leakage: refused.
- Output directory must sit under `reports/rag_quality_preparation_5_1o/runs/`, away from `data`, `artifacts`, `results`, `configs`, `src` and `tests`, with no symlink or junction on the way.

## Integration points (reused, not re-implemented)
- Retrieval: `ProductionDenseRetriever.retrieve(question, k, cik=, fiscal_year=)`. The live factory repeats the frozen-contract checks of `_build_production_dense` (`load_production_contract`, `validate_production_table`) and opens the table read-only. It builds no generation provider.
- Metric primitives: `first_hit_rank`, `hit_at_k`, `reciprocal_rank`, `mean_reciprocal_rank` and `aggregate_rate` from `src/eval/metrics.py`. The new code adds only span matching, multi-evidence aggregation and metadata correctness.
- Protected-split identity: `test_access.TEST_PATH` (a constant only) and the Phase 2 split manifest. `load_test_set()` is never called.

## Arms
The scoped arm (CIK and fiscal-year pre-filter taken from the validated task) is the only one implemented. The unscoped diagnostic arm from 5.1n is not run. See [metric_implementation.md](metric_implementation.md) for why this matters.

## What is explicitly not in the runner
Generation, judging, any provider call, cloud calls, cache writes, index or DuckDB writes, and the router or guard. A caller may inject a `guard_fn`. By default the actual guard outcome is reported as `NOT_EVALUATED_BY_RETRIEVAL_ONLY_RUNNER`. The runner's own backend-call count on those rows is 0.

## Logged per run
See [reproducibility_manifest.json](reproducibility_manifest.json) for the field list. Question text is never logged, only IDs.

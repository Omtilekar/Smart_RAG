# Regression results

All commands used `.venv/Scripts/python.exe` with `PYTHONDONTWRITEBYTECODE=1`, `HF_HUB_OFFLINE=1`, and `TRANSFORMERS_OFFLINE=1`. Routine tests used fake providers and did not call a live API.

| Gate | Command / evidence | Result |
|---|---|---|
| Baseline | `python -m pytest tests/test_b7t_proposal_policy.py -q -vv --tb=long -p no:cacheprovider` ([raw](baseline_pytest.txt)) | 38 failed, 30 passed; 68 collected; 1 warning; 1.81 s |
| A, final | `python -m pytest tests/test_b7t_proposal_policy.py -q --tb=short -p no:cacheprovider` ([raw](targeted_pytest.txt)) | **69 passed**, 0 failed; 1 warning; 0.98 s. One focused negative case added. |
| B, related | `python -m pytest` with the 18 explicit safety/contract modules in [raw output](related_pytest.txt) | **1,363 passed**, 0 failed; 1 warning; 13.24 s. This preceded the final temporal comparison refinement; the final portable suite includes these modules and the added test. |
| C, doctor | `python scripts/dev.py doctor` ([raw](doctor.txt)) | Required foundation checks pass; local data and CUDA available. |
| C, B7v verifier | `python scripts/verify_group3_b7v_handoff.py` ([raw](b7v_verifier.txt)) | **Fails** `bom` (historical deleted prompts) and `candidate` (7 changed files). JSON, disposition, gates, docs pass. |
| D, final portable | `PYTEST_ADDOPTS='-q --tb=short -p no:cacheprovider' python scripts/dev.py test --portable` ([raw](portable_pytest.txt)) | **5,601 passed, 3 failed, 2 skipped, 39 deselected; 1 warning; 61.85 s.** |

Exact final portable failures:

1. `tests/test_b7u5_technical_audit.py::test_the_working_tree_still_matches_the_frozen_candidate`
2. `tests/test_b7v_handoff.py::test_all_b7v_handoff_checks_pass`
3. `tests/test_b7v_handoff.py::test_the_frozen_b7u5_candidate_still_matches_and_the_bom_agrees`

These are real integrity checks of the **old frozen candidate**, not policy test regressions. Five candidate files had unrelated edits before this task (`app.py`, `dependencies.py`, `schemas.py`, `config.py`, `generation/minimal.py`); this task adds drift in `query_contract.py` and `guards/input.py`. The B7v BOM also references historical prompt files already deleted at preflight. A new candidate snapshot and independent review are required before these checks can describe the repaired tree. The prior full-suite receipts were 38 failed / 5,585 passed / 4 skipped (B7v) and 39 failed / 5,592 passed / 3 skipped (5.1a; 38 B7t plus one load flake). Counts are not directly comparable because this run is the portable marker subset and includes the new test.

The prior `test_msmarco_harness.py::test_local_mini_benchmark_end_to_end` load flake is marked `local_data`, `model`, and `gpu`; it was among the 39 deselected portable tests. Historical evidence says it failed once under full-suite load and passed 27 times in isolation. This run does not establish its reliability under full-suite load; no GPU/data rerun or causal claim was made.

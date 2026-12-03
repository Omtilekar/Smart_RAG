# Task 5.1h observed regression results

Environment: Windows PowerShell, repository `.venv/Scripts/python.exe` (Python 3.11.9 per prior environment record), offline `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `PYTHONDONTWRITEBYTECODE=1` for portable runs. No live provider, protected TEST, index rebuild, or database mutation. Commands below were run in this review; prior counts are comparison points only.

| Gate | Command | Observed |
|---|---|---|
| A | `.venv/Scripts/python.exe scripts/verify_group5_5_1g_candidate.py` in live root | Exit 0; historical B7u5 PASS, historical B7v PASS, current 5.1g PASS. Tamper probes qualify the last PASS. |
| B | `.venv/Scripts/python.exe -m pytest tests/test_b7t_proposal_policy.py -q --tb=short -p no:cacheprovider` | **69 passed**, 1 deprecation warning, 1.51 s. Matches prior count. |
| C | `.venv/Scripts/python.exe -m pytest` with the 17 listed safety modules below and `-q --tb=short -p no:cacheprovider` | **1,226 passed**, 1 deprecation warning, 11.58 s. No failures. |
| D | `PYTEST_ADDOPTS='-q --tb=short -p no:cacheprovider -rs' .venv/Scripts/python.exe scripts/dev.py test --portable` | **5,606 passed, 2 skipped, 39 deselected**, 1 warning, 71.45 s. Matches prior counts. |
| E | Same portable command with `C:/Om/Codes/RAG/.venv/Scripts/python.exe` in fresh detached `.tmp/review_5_1h` worktree | **5,591 passed, 7 skipped, 39 deselected**, 1 warning, 67.57 s. Matches prior counts. |
| E integrity | `C:/Om/Codes/RAG/.venv/Scripts/python.exe scripts/verify_group5_5_1g_candidate.py` in isolated worktree | Historical B7u5 PASS, historical B7v FAIL (listed local-only/exact-byte evidence unavailable), current 5.1g PASS. |
| F | Controlled Python temporary-copy mutations calling `current_candidate()` | Basic byte/missing/ID/parent/path errors rejected; six material manifest/boundary/metadata changes accepted. See [candidate integrity review](candidate_integrity_review.md). |

Gate C modules: `test_confirmed_query_contract`, `test_b7r_deterministic_proposal_and_guard`, `test_b7k_strict_form_contract`, `test_b7i_period_contract`, `test_b7i_input_and_scope`, `test_b7i_identity_contract`, `test_b7g_evidence_contract`, `test_b7e_evidence_scope_integrity`, `test_b7u4_workbench_contract`, `test_b7u4_output_contract`, `test_b7u3_execution_request_boundary`, `test_b7u3a_default_enforcement`, `test_b7u4a_confirmed_mode_focus`, `test_output_guards`, `test_citation_integrity`, `test_retrieval_security`, and `test_xbrl_lookup` (all under `tests/`). These cover typed authorization, preparation, request boundary, replay/scope, structured and evidence behavior, output/citations, and fake-provider paths. The portable suite also includes additional modules; no live-provider test was intentionally run.

**Exact isolated skip IDs and causes:**

1. `tests/test_b7u4_ui_state.py::test_real_browser_core_scenarios_pass_at_desktop_and_390px`: real browser scenarios require `RUN_B7U4_BROWSER=1`; same skip live.
2. `tests/test_b7u4a_inventory_binding.py::test_real_index_binding_matrix_passes`: real app/index case requires `RUN_B7U4A_REAL=1`; same skip live.
3. `tests/test_b7u5_technical_audit.py::test_browser_traces_are_valid_jsonl_with_measured_viewports_and_no_unmeasured_pass`: browser traces absent.
4. `tests/test_b7u5_technical_audit.py::test_corrections_ledger_is_valid_jsonl`: ledger absent.
5. `tests/test_b7v_handoff.py::test_all_b7v_handoff_checks_pass`: historical exact/local-only evidence absent.
6. `tests/test_b7v_handoff.py::test_preflight_is_valid_jsonl_with_one_object_per_line`: same.
7. `tests/test_b7v_handoff.py::test_the_frozen_b7u5_candidate_still_matches_and_the_bom_agrees`: same.

Collection-only comparison used `pytest -m 'not local_data and not gpu and not model and not generation_api and not ollama' --collect-only -q -p no:cacheprovider` in both roots. Live collected 5,608 selected IDs; isolated collected 5,598. The ten live-only IDs are two semantic-prompt-cache tests in `test_api_dependencies.py` and eight in `test_semantic_prompt_cache.py`; [collection delta](collection_delta.txt) lists them. Five more live passes correspond to the five additional isolated skips. Thus 5,606 − 5,591 = 10 + 5. The semantic cache tests are outside the seven-file candidate and were not silently copied into the isolated worktree.

The historical MS MARCO mini-benchmark load flake is marked local-data/model/GPU and among the 39 deselected portable cases. Prior reports say it failed under one full-suite load and passed 27 isolated reruns; this review did not rerun it or establish a cause. The portable checks do not establish factual quality or runtime-index reproducibility.

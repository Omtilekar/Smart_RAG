# Regression results

Observed on Windows with `.venv/Scripts/python.exe`. Portable runs set `PYTHONDONTWRITEBYTECODE=1`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `PYTEST_ADDOPTS='-q --tb=short -p no:cacheprovider -rs'`. The integrity fixture initializes temporary Git repositories and creates a Windows junction for the escape case.

| Gate | Command or operation | Result |
|---|---|---|
| A/B advisory and B7t | `python -m pytest tests/test_b7t_proposal_policy.py -q --tb=short -p no:cacheprovider` | **75 passed**, 1 warning. Includes six new parametrized/test cases; previous count was 69. |
| C security | `python -m pytest` with the 17 modules named below and `-q --tb=short -p no:cacheprovider` | **1,226 passed**, 1 warning. |
| D integrity | `python -m pytest tests/test_group5_5_1i_candidate.py -q --tb=short -p no:cacheprovider` | **19 passed**, zero skipped, including the Windows junction escape. The final clean-worktree run below also exercised these tests. |
| E clean reconstruction | Fresh worktree; `git apply --check`, `git apply`, then `python scripts/verify_group5_5_1i_candidate.py --root <worktree> --expected-digest <digest>` | **PASS** for the nine files, support files, configs, parent HEAD, package patch and canonical identity. Package digest is provisional. |
| E isolated tests | In the reconstructed worktree: `python -m pytest tests/test_b7t_proposal_policy.py tests/test_group5_5_1g_candidate.py tests/test_group5_5_1i_candidate.py -q --tb=short -p no:cacheprovider` | **96 passed**, 1 warning, 14.73 s. |
| F live portable | `python scripts/dev.py test --portable` with the flags above | **5,631 passed, 0 failed, 2 skipped, 39 deselected**, 1 warning, 67.72 s. |
| G historical | `python scripts/verify_group5_5_1g_candidate.py` | B7u5 PASS; B7v PASS; current 5.1g FAIL deliberately because its legacy identity is unanchored and superseded. Overall exit 1 is expected. Four historical evidence hashes match preflight. |
| H Git safety | Compare preflight and final index/branch/head and unrelated file hashes | Index unchanged, no staged paths, same branch/HEAD, 119 unrelated files unchanged. |

Gate C modules under `tests/`: `test_confirmed_query_contract.py`, `test_b7r_deterministic_proposal_and_guard.py`, `test_b7k_strict_form_contract.py`, `test_b7i_period_contract.py`, `test_b7i_input_and_scope.py`, `test_b7i_identity_contract.py`, `test_b7g_evidence_contract.py`, `test_b7e_evidence_scope_integrity.py`, `test_b7u4_workbench_contract.py`, `test_b7u4_output_contract.py`, `test_b7u3_execution_request_boundary.py`, `test_b7u3a_default_enforcement.py`, `test_b7u4a_confirmed_mode_focus.py`, `test_output_guards.py`, `test_citation_integrity.py`, `test_retrieval_security.py`, and `test_xbrl_lookup.py`. The final portable run also covers these modules.

The two skipped tests are `tests/test_b7u4_ui_state.py::test_real_browser_core_scenarios_pass_at_desktop_and_390px` (requires `RUN_B7U4_BROWSER=1`) and `tests/test_b7u4a_inventory_binding.py::test_real_index_binding_matrix_passes` (requires `RUN_B7U4A_REAL=1`). They were also skipped in 5.1h. No new exclusions were added. The 39 deselected tests include expensive local-data/model/GPU work, including the known MS MARCO load flake. The warning is the existing Starlette TestClient/httpx deprecation.

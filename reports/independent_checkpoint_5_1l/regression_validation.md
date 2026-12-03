# Regression validation (this session, Windows, `.venv`)

Env: `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTEST_ADDOPTS='-q --tb=short -p no:cacheprovider'`. No exclusions were added. Protected TEST and GPU/data MS MARCO tests were not run.

| Gate | Command | Result |
|---|---|---|
| A | committed-mode verifier (primary and clean clone) | PASS |
| B | `pytest tests/test_group5_5_1{g,i,k}_candidate.py` | 41 passed |
| C | `pytest tests/test_b7t_proposal_policy.py` | 75 passed, 1 warning |
| D | 17 security modules (as listed in the 5.1i results) | 1,226 passed, 1 warning |
| E | `python scripts/dev.py doctor` | exit 0 |
| F | `python scripts/dev.py test --portable` | 5,651 passed, 2 skipped, 39 deselected, 1 warning |
| Clean checkout | B7t + 5.1g/i/k | 116 passed |

Skips: `tests/test_b7u4_ui_state.py:147` (needs RUN_B7U4_BROWSER=1), `tests/test_b7u4a_inventory_binding.py:95` (needs RUN_B7U4A_REAL=1). Failures: 0.

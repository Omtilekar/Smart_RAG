# Baseline failure reproduction

Starting state: `main` at `8cce38c45f5b70fa015a4a99106b5807a7408470`; dirty working tree with historical prompt deletions and no staged files.

Python 3.11.9 (`.venv/Scripts/python.exe`), pytest 9.1.1, Windows PowerShell. Environment: `PYTHONDONTWRITEBYTECODE=1`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; no live provider.

Command: `.venv/Scripts/python.exe -m pytest tests/test_b7t_proposal_policy.py -q -vv --tb=long -p no:cacheprovider`.

**68 collected: 38 failed, 30 passed, 0 skipped, 0 errors; 1 warning; 1.81 s.** All 38 historical B7t failures reproduced; no additional targeted failure. Full assertion differences and tracebacks: [baseline_pytest.txt](baseline_pytest.txt).

The module asserts that source prose never yields an executable plan or calls a backend.

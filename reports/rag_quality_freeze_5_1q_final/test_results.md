# Test results

Environment: Windows PowerShell, Python 3.11.9, pytest 9.1.1. Tests used only local synthetic fixtures and read-only source validation.

| Command | Result |
|---|---|
| `.venv\Scripts\python.exe -m py_compile src/eval/eligible_freeze.py scripts/finalize_5_1q_freeze.py tests/test_rag_quality_5_1q_final.py` | PASS |
| `.venv\Scripts\python.exe -m pytest tests/test_rag_quality_5_1q_final.py -q` | 13 passed |
| `.venv\Scripts\python.exe -m pytest tests/test_rag_quality_5_1q_final.py tests/test_rag_quality_5_1p.py tests/test_rag_quality_5_1o.py tests/test_rag_quality_5_1q.py -q` | 68 passed in 1.59s |
| `.venv\Scripts\python.exe -m pytest -q -k "metrics or test_access or run_logging or heldout or rag_quality"` | 306 passed, 5,454 deselected in 44.78s |
| `.venv\Scripts\python.exe scripts/finalize_5_1q_freeze.py --verify-only reports\rag_quality_freeze_5_1q_final\freeze_candidate_manifest.json` | PASS; digest `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f` |

The related suite emitted one pre-existing Starlette deprecation warning about `httpx`/`TestClient`; no test failed. Coverage includes exact eligible/quarantine derivation, canonicalization, parent/scoring identities, question/evidence/add/remove/guard/pool tampering, span/duplicate/multi-evidence/missing-evidence behavior, guard denominator isolation, approval provenance and identity mismatches, protected TEST rejection, output escape, disabled scored mode, and absence of provider/retrieval/write capability in the finalizer.

Synthetic metric assertions demonstrate implementation behavior only. No real retrieval-quality observation was made.

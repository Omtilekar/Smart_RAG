# Task board

Plan: `project_plan/COMPLETION_PLAN.md` · Protocol: `agent_work/README.md`

| ID | Title | Phase | State | Rounds | Commit |
|---|---|---|---|---|---|
| P0-01 | Snapshot readiness (inventory, secrets, clean-copy check) | 0 | COMMITTED | 6 | tag `pre-recovery` (branch `recovery`) |

## Deferred findings
| From | Finding | Handle in |
|---|---|---|
| P0-01 r3 | ~4 "portable" gate-test modules need `artifacts/` at import (`scripts/build_5_1p_automation.py:41`) | P3 gate-test retirement |
| P0-01 r3 | Scripts read TEST / `eval.duckdb` without `test_access.py` (`assess_5_1y_retrieval`, `audit_*`, `init_evaluation_schema`, `run_5_1t/5_1v_local_dev`, `build_dev_test_split`) | P6 TEST regeneration |
| P0-01 r4 | `tests/test_storage.py::test_ensure_dir_explicit_creation_and_idempotency` writes and removes `artifacts/chunks/pytest_ensure_dir_smoke` in the real tree; it should use a tmp `artifacts_root` | P3 gate-test retirement |

States: READY → IN_CODEX → IN_REVIEW → (CHANGES → IN_CODEX)* → PASS → COMMITTED | ESCALATED

## Standing approvals (owner)
- _none yet_ (commits need per-task approval)

## Owner decisions (from COMPLETION_PLAN §3)
| # | Decision | Status |
|---|---|---|
| D7 | Accept deletion of `prompts/` | assumed yes for P0-01 (veto any time) |
| D1–D6 | see plan | open |

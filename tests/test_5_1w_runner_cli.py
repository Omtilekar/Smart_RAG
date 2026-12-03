"""Task 5.1w runner: argument contract, fresh identity and protected-root layout (portable; no run is started)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_5_1w_local_dev", ROOT / "scripts/run_5_1w_local_dev.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


@pytest.mark.parametrize("argv", [[], ["--new-run"], ["--acknowledge-local-dev-silver-evaluation"],
                                  ["--acknowledge-local-dev-silver-evaluation", "--new-run", "--preflight-only"]])
def test_requires_acknowledgment_and_exactly_one_mode(argv):
    with pytest.raises(SystemExit):
        runner.main(argv)


def test_fresh_identity_never_reuses_5_1v_authorization_or_receipt_store():
    assert runner.AUTHORIZATION != "task-5.1v-model-startup-baseline-one-attempt"
    assert runner.LEDGER.name == "rag_quality_local_dev_receipts_5_1w"
    assert runner.OUTPUT.name == "rag_quality_dev_eval_5_1w"


def test_prior_evidence_and_old_receipt_store_are_protected_roots():
    from src.eval.local_session_5_1w import PRIOR_REPORT_DIRS
    assert "reports/rag_quality_baseline_5_1v" in PRIOR_REPORT_DIRS
    assert "reports/rag_quality_local_dev_receipts" in PRIOR_REPORT_DIRS
    assert "reports/rag_quality_freeze_5_1q_final" in PRIOR_REPORT_DIRS

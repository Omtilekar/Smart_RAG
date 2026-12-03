import json
import subprocess
import sys
import uuid

import pytest

from src.eval.local_run_receipts import Ledger, ReceiptError, publish

CLAIMS = {"dataset": "synthetic", "scoring": "fixture", "index": "fixture",
          "git": "fixture", "execution_policy": {"protected_test_authorized": False}}


def create(ledger, **kw):
    return ledger.create(authorization_id=kw.pop("authorization_id", "fixture-authorization"),
                         claims=kw.pop("claims", CLAIMS), expected_claims=CLAIMS,
                         acknowledgment=kw.pop("acknowledgment", True), **kw)


def test_lifecycle_replay_and_unique_ids(tmp_path):
    with Ledger(tmp_path) as ledger:
        first = create(ledger)
        assert uuid.UUID(first).version == 4
        original = (tmp_path / first / "000.json").read_bytes()
        ledger.transition(first, "RUNNING")
        ledger.transition(first, "COMPLETED")
        for state in ("CREATED", "RUNNING", "FAILED"):
            with pytest.raises(ReceiptError): ledger.transition(first, state)
        with pytest.raises(ReceiptError): create(ledger)
        with pytest.raises(ReceiptError): create(ledger, authorization_id="new", run_id=first)
        second = create(ledger, authorization_id="new")
        assert second != first
        ledger.transition(second, "FAILED")
        assert (tmp_path / first / "000.json").read_bytes() == original


def test_incomplete_run_and_explicit_crash_recovery(tmp_path):
    code = '''
import os,sys
from pathlib import Path
from src.eval.local_run_receipts import Ledger
with Ledger(sys.argv[1]) as ledger:
    claims={'execution_policy':{'protected_test_authorized':False}}
    run=ledger.create(authorization_id='crash',claims=claims,expected_claims=claims,acknowledgment=True)
    ledger.transition(run,'RUNNING')
    os._exit(9)
'''
    assert subprocess.run([sys.executable, "-c", code, str(tmp_path)]).returncode == 9
    with Ledger(tmp_path) as ledger:
        run = next(p.name for p in tmp_path.iterdir() if p.is_dir())
        assert ledger.events(run)[-1]["state"] == "RUNNING"
        with pytest.raises(ReceiptError): create(ledger)
        ledger.recover_interrupted(run)
        assert ledger.events(run)[-1]["state"] == "INTERRUPTED"
        new = create(ledger)
        ledger.transition(new, "FAILED")


def test_concurrency_and_atomic_publication(tmp_path):
    with Ledger(tmp_path):
        code = 'from src.eval.local_run_receipts import Ledger; import sys; Ledger(sys.argv[1]).__enter__()'
        proc = subprocess.run([sys.executable, "-c", code, str(tmp_path)], capture_output=True)
        assert proc.returncode != 0 and b"active lock" in proc.stderr
    target = tmp_path / "immutable.json"
    publish(target, {"state": "CREATED"})
    with pytest.raises(ReceiptError): publish(target, {"state": "FAILED"})
    assert json.loads(target.read_text()) == {"state": "CREATED"}
    assert not list(tmp_path.glob('.pending-*'))


def test_identity_ack_test_and_lock_fail_closed(tmp_path):
    with Ledger(tmp_path) as ledger:
        with pytest.raises(ReceiptError): create(ledger, claims={**CLAIMS, "dataset": "wrong"})
        with pytest.raises(ReceiptError): create(ledger, acknowledgment=False)
        test = {"execution_policy": {"protected_test_authorized": True}}
        with pytest.raises(ReceiptError):
            ledger.create(authorization_id="test", claims=test, expected_claims=test, acknowledgment=True)
        assert not [p for p in tmp_path.iterdir() if p.is_dir()]
    with pytest.raises(ReceiptError): create(ledger)

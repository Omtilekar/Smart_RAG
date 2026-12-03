"""Cooperative local run ledger: exclusive lock and immutable, durable state events."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.eval.benchmark_authorization import canonical_digest


class ReceiptError(RuntimeError):
    pass


TERMINAL = {"COMPLETED", "FAILED", "INTERRUPTED"}
TRANSITIONS = {"CREATED": {"RUNNING", "FAILED", "INTERRUPTED"},
               "RUNNING": TERMINAL}


def publish(path, value):
    """Publish a fully fsynced file without replacement; NTFS hard-link atomicity required."""
    path = Path(path)
    temp = path.with_name(".pending-" + str(uuid.uuid4()))
    try:
        with temp.open("xb") as handle:
            handle.write(json.dumps(value, sort_keys=True, indent=2).encode() + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temp, path)  # atomic no-replace publication; no partial JSON visible
    except FileExistsError:
        raise ReceiptError("receipt/event already exists") from None
    finally:
        temp.unlink(missing_ok=True)


class Ledger:
    """Hold the process lock for the entire run. Crashes release it, never erase events."""
    def __init__(self, directory):
        self.directory = Path(directory)
        self.handle = None

    def __enter__(self):
        for path in (self.directory, *self.directory.parents):
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ReceiptError("ledger links forbidden")
        self.directory.mkdir(parents=True, exist_ok=True)
        self.handle = (self.directory / "active.lock").open("a+b")
        self.handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            raise ReceiptError("another local benchmark owns the active lock") from None
        return self

    def __exit__(self, *_):
        if self.handle:
            self.handle.close()
            self.handle = None

    def _locked(self):
        if self.handle is None or self.handle.closed:
            raise ReceiptError("ledger lock required")

    def events(self, run_id):
        if str(uuid.UUID(run_id)) != run_id:
            raise ReceiptError("invalid run identity")
        paths = sorted((self.directory / run_id).glob("[0-9][0-9][0-9].json"))
        values = [json.loads(p.read_text()) for p in paths]
        for i, value in enumerate(values):
            if paths[i].name != f"{i:03}.json" or value["sequence"] != i or value["run_id"] != run_id:
                raise ReceiptError("invalid event sequence")
            if i and (value["previous_sha256"] != canonical_digest(values[i-1]) or
                      value["state"] not in TRANSITIONS.get(values[i-1]["state"], set())):
                raise ReceiptError("invalid state transition or event chain")
        if values and values[0]["state"] != "CREATED":
            raise ReceiptError("invalid initial state")
        return values

    def create(self, *, authorization_id, claims, expected_claims, acknowledgment, run_id=None):
        self._locked()
        if acknowledgment is not True or claims != expected_claims:
            raise ReceiptError("acknowledgment or frozen identity mismatch")
        if claims.get("execution_policy", {}).get("protected_test_authorized") is not False:
            raise ReceiptError("local receipts cannot authorize TEST")
        for path in self.directory.iterdir():
            if path.is_dir():
                events = self.events(path.name)
                if not events or events[-1]["state"] not in TERMINAL:
                    raise ReceiptError("unfinished run requires explicit interruption recovery")
                if events[0]["authorization_id"] == authorization_id:
                    raise ReceiptError("task authorization already consumed")
        run_id = run_id or str(uuid.uuid4())
        if str(uuid.UUID(run_id)) != run_id:
            raise ReceiptError("invalid run identity")
        directory = self.directory / run_id
        try:
            directory.mkdir()
        except FileExistsError:
            raise ReceiptError("duplicate run identity") from None
        value = {"sequence": 0, "run_id": run_id, "state": "CREATED",
                 "authorization_id": authorization_id, "claims": claims,
                 "claims_sha256": canonical_digest(claims), "operator_acknowledgment": True,
                 "independent_authentication": False, "pid": os.getpid(),
                 "at_utc": datetime.now(timezone.utc).isoformat()}
        publish(directory / "000.json", value)
        return run_id

    def transition(self, run_id, state):
        self._locked()
        events = self.events(run_id)
        if not events or state not in TRANSITIONS.get(events[-1]["state"], set()):
            raise ReceiptError("terminal replay or invalid state transition")
        value = {"sequence": len(events), "run_id": run_id, "state": state,
                 "previous_sha256": canonical_digest(events[-1]),
                 "at_utc": datetime.now(timezone.utc).isoformat()}
        publish(self.directory / run_id / f"{len(events):03}.json", value)

    def recover_interrupted(self, run_id):
        # Exclusive lock proves no compliant process still owns the run. Never restarts it.
        self.transition(run_id, "INTERRUPTED")

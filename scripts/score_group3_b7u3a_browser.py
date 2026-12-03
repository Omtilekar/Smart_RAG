"""B7u3a browser-run scorer. Scores per-scenario records (server-owned counters/trace deltas) against expectations frozen in the plan BEFORE the run, and proves
the scorer is sensitive by scoring a known-correct control and seeded mutants (extra provider call, wrong accepted scope, unauthorised backend work).

    python scripts/score_group3_b7u3a_browser.py            # scores results/group3_b7u3a_browser_cases.jsonl, runs control + mutants, prints a summary

Never edits the cases file. Exit 0 when the control passes and every mutant is flagged."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "results" / "group3_b7u3a_browser_cases.jsonl"


def score(rec: dict) -> list[str]:
    """Violations for one record that carries `expect` and `observed` blocks; [] = consistent with the frozen expectation."""
    e, o, v = rec["expect"], rec["observed"], []
    d = o.get("backend_delta", {})
    if "max_provider_entries" in e and d.get("provider_entered", 0) > e["max_provider_entries"]:
        v.append(f"duplicate/extra provider call: {d.get('provider_entered')} > {e['max_provider_entries']}")
    if "max_dense" in e and d.get("dense", 0) > e["max_dense"]:
        v.append(f"unexpected dense calls: {d.get('dense')} > {e['max_dense']}")
    if e.get("zero_backend") and any(d.get(k, 0) for k in ("dense", "xbrl", "provider_entered")):
        v.append(f"unauthorised backend work: {d}")
    if "accepted_scope" in e and o.get("accepted_scope") != e["accepted_scope"]:
        v.append(f"wrong scope: {o.get('accepted_scope')} != {e['accepted_scope']}")
    if "executes" in e and o.get("executes") != e["executes"]:
        v.append(f"execute requests {o.get('executes')} != {e['executes']}")
    if "statuses" in e and o.get("statuses") != e["statuses"]:
        v.append(f"statuses {o.get('statuses')} != {e['statuses']}")
    if "run_disabled" in e and o.get("run_disabled") != e["run_disabled"]:
        v.append(f"run_disabled {o.get('run_disabled')} != {e['run_disabled']}")
    return v


CONTROL = {"expect": {"max_provider_entries": 1, "max_dense": 1, "accepted_scope": {"cik": 111, "fy": 2019}, "executes": 1},
           "observed": {"backend_delta": {"dense": 1, "xbrl": 0, "provider_entered": 1}, "accepted_scope": {"cik": 111, "fy": 2019}, "executes": 1}}


def mutants():
    m = {}
    a = copy.deepcopy(CONTROL); a["observed"]["backend_delta"]["provider_entered"] = 2; m["duplicate_provider_call"] = a
    b = copy.deepcopy(CONTROL); b["observed"]["accepted_scope"] = {"cik": 111, "fy": 2018}; m["wrong_scope_fy"] = b
    c = copy.deepcopy(CONTROL); c["observed"]["accepted_scope"] = {"cik": 600, "fy": 2019}; m["wrong_scope_cik"] = c
    d = {"expect": {"zero_backend": True}, "observed": {"backend_delta": {"dense": 0, "xbrl": 0, "provider_entered": 1}}}; m["unauthorised_backend_work"] = d
    e = copy.deepcopy(CONTROL); e["observed"]["executes"] = 2; m["double_execute_request"] = e
    f = copy.deepcopy(CONTROL); f["observed"]["backend_delta"]["dense"] = 3; m["dense_fanout"] = f
    return m


def main() -> int:
    rows = [json.loads(l) for l in CASES.read_text(encoding="utf-8").splitlines() if l.strip()]
    scored = [(r["scenario"], r.get("kind", "raw"), score(r)) for r in rows if "expect" in r and "observed" in r]
    control_ok = score(CONTROL) == []
    flagged = {k: bool(score(v)) for k, v in mutants().items()}
    print(json.dumps({"records": len(rows), "scored": len(scored), "violations": [(s, k, v) for s, k, v in scored if v], "control_passes": control_ok, "mutants_flagged": flagged}, indent=1))
    return 0 if control_ok and all(flagged.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

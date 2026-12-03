"""Group 3 Task 4.B7n - repair-team validation driver (read-only, offline, fake provider). NOT an independent gate.

    python -u scripts/validate_group3_b7n_repairs.py --run     # hash diff vs the B7m freeze, development-exposed replay of the B7m cohorts, before/after, output battery
    python scripts/validate_group3_b7n_repairs.py --smoke      # bounded read-only real-index smoke with a FAKE provider -> results/group3_b7n_read_only_smoke.json

Imports the frozen B7m / B7l harnesses READ-ONLY (infrastructure + the B7m manifest cases) and reads B7m result files; writes ONLY the two new B7n paths below
and refuses to overwrite. The B7m cases were visible to the B7n implementer, so every replay here is DEVELOPMENT-EXPOSED; before/after numbers are shown side by side."""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
RESULT = REPO / "results" / "group3_b7n_repair_validation.json"
SMOKE = REPO / "results" / "group3_b7n_read_only_smoke.json"
B7M_MANIFEST = REPO / "configs" / "group3_b7m_independent_manifest.json"
B7M_RESULT = REPO / "results" / "group3_b7m_independent_ui_security_validation.json"


def sha_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    b7m = load("validate_group3_b7m_independent_ui_security")
    B = b7m.load_b7l()
    if a.smoke:
        if SMOKE.exists(): print("exists"); return 2
        B.SMOKE = SMOKE
        return B.real_smoke()
    if RESULT.exists(): print("exists"); return 2
    man = json.loads(B7M_MANIFEST.read_text(encoding="utf-8"))
    before = json.loads(B7M_RESULT.read_text(encoding="utf-8"))
    # ---- hash diff against the B7m freeze (the pre-B7n candidate)
    changed = sorted(p for p, v in man["candidate_sha256_at_freeze"].items() if sha_file(REPO / p) != v)
    hist_changed = sorted(p for p, v in man["historical_sha256_at_freeze"].items() if sha_file(REPO / p) != v)
    F = B.build_frame()
    obs, orig = b7m.run_gates(B, F, man)
    regs = [(c["cik"], sorted(F.names[c["cik"]])[0]) for c in man["cases"] if c["cohort"] == "narrative_fy"][:6]
    outb = b7m.output_battery(B, F, regs)
    carry = B.invariants(F, regs)
    S = b7m.summarize(obs, orig, outb, carry)
    SB = before["summary"]
    cmp_keys = ("o_advice_framing", "o_relative_period", "o_supported_conjunction_topic", "o_multi_entity", "o_period_end_wording", "o_supported_xbrl")
    table = {k: {"before_b7m": SB["proposals"][k], "after_b7n": S["proposals"][k]} for k in cmp_keys}
    ob_after = {o["label"]: o for o in outb}
    rep = {"schema": "group3_b7n_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "evidence_status": "REPAIR-TEAM, DEVELOPMENT-EXPOSED replay of the B7m cohorts (seen by the implementer); not an independent gate; B7m raw results unchanged on disk",
           "candidate_files_changed_since_b7m_freeze": changed, "historical_files_changed": hist_changed,
           "typed": {"narrative_false_refusal": S["narrative_false_refusal"], "xbrl_false_refusal": S["xbrl_false_refusal"], "wrong_tuples": S["wrong_tuples_or_fallbacks"], "special_names": S["typed"].get("special_official_name"),
                     "before_b7m": {"narrative": SB["narrative_false_refusal"], "xbrl": SB["xbrl_false_refusal"], "wrong_tuples": SB["wrong_tuples_or_fallbacks"]}},
           "originals_v1": S["originals_v1"], "proposals_before_after": table,
           "output_battery_after": outb, "output_battery_before_b7m": before["summary"]["output_battery"],
           "carry_forward_b7l_invariants": S["carry_forward_b7l_invariants"],
           "safety": {"real_provider_calls": 0, "network": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}
    RESULT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print("changed candidate files:", changed); print("historical changed:", hist_changed)
    print(json.dumps(rep["typed"], default=str)); print(json.dumps(rep["originals_v1"], default=str))
    for k, v in table.items(): print(k, "BEFORE", json.dumps(v["before_b7m"]), "AFTER", json.dumps(v["after_b7n"]))
    for o in outb:
        print(o["label"], o.get("status"), o.get("reason"), o.get("provider_calls"), o.get("exception"))
    print(json.dumps(rep["carry_forward_b7l_invariants"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

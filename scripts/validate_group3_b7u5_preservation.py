"""B7u5 T0/T3 preservation and regression evidence (read-only). Writes ONLY results/group3_b7u5_preservation_and_regression.json.

    python scripts/validate_group3_b7u5_preservation.py --pre PATH --baseline-full PATH --final-full PATH --final-summary PATH --b7u4-ids PATH
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_group3_b7u4_workbench as v4  # noqa: E402

OUT = ROOT / "results" / "group3_b7u5_preservation_and_regression.json"
MANIFEST = ROOT / "configs" / "group3_b7u5_audit_manifest.json"
REV2 = ROOT / "configs" / "group3_b7u5_audit_manifest_instrument_rev2.json"


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def ids(text: str) -> list[str]:
    return sorted({re.sub(r" - .*$", "", l.strip()) for l in text.splitlines() if l.startswith("FAILED ")})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre", required=True)
    ap.add_argument("--baseline-full", required=True)
    ap.add_argument("--final-full", required=True)
    ap.add_argument("--final-summary", required=True)
    ap.add_argument("--b7u4-ids", required=True)
    a = ap.parse_args()
    pre = json.loads(Path(a.pre).read_text())
    now = v4.frozen_snapshot()
    extra = [k for k in pre if k not in now and (ROOT / k).is_file()]
    changed = [k for k in pre if (k in now and pre[k] != now[k]) or (k in extra and pre[k] != sha(ROOT / k))]
    man = json.loads(MANIFEST.read_text())
    drift = [f for f, h in man["candidate"]["files"].items() if sha(ROOT / f) != h]
    inst_drift = [f for f, h in man["instrument"]["files"].items() if sha(ROOT / f) != h]
    rev2 = json.loads(REV2.read_text()) if REV2.exists() else None
    cp = json.loads((ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json").read_text())
    cpb = ROOT / "artifacts" / "group3_b7u1a_checkpoint" / next(iter(os.listdir(ROOT / "artifacts" / "group3_b7u1a_checkpoint")))
    cp_ok = sum(1 for f in cp["files"] if (cpb / f["snapshot_relpath"]).is_file() and sha(cpb / f["snapshot_relpath"]) == f["sha256"])
    backups = {}
    for d in ("group3_b7u4_backup", "group3_b7u4a_backup"):
        ts = (ROOT / "artifacts" / d / "LATEST").read_text().strip()
        mm = json.loads((ROOT / "artifacts" / d / ts / "manifest.json").read_text())["files"]
        backups[d] = {"files": len(mm), "verified": sum(1 for f, h in mm.items() if sha(ROOT / "artifacts" / d / ts / f) == h)}
    for d in ("group3_b7u3_preedit_backup", "group3_b7u3a_preedit_backup"):
        backups[d] = {"files": sum(1 for p in (ROOT / "artifacts" / d).rglob("*") if p.is_file())}
    base, fin, b4 = ids(Path(a.baseline_full).read_text(encoding="utf-8")), ids(Path(a.final_full).read_text(encoding="utf-8")), ids(Path(a.b7u4_ids).read_text())
    full = Path(a.final_full).read_text(encoding="utf-8")
    summ = [l for l in Path(a.final_summary).read_text(encoding="utf-8").splitlines() if re.search(r"passed|failed|PASS|FAIL", l)]
    status = git("status", "--porcelain").splitlines()
    doc = {"task": "4.B7u5", "utc": datetime.now(timezone.utc).isoformat(),
           "git": {"head": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "staged": git("diff", "--cached", "--name-only").splitlines(), "status_lines": len(status),
                   "worktrees": git("worktree", "list").splitlines()},
           "candidate": {"frozen_combined_sha256": man["candidate"]["combined_sha256"], "files": len(man["candidate"]["files"]), "drift": drift, "unchanged": not drift},
           "instrument": {"drifted_since_manifest_freeze": inst_drift, "revision_manifest_present": rev2 is not None,
                          "note": "the technical script was revised (harness revisions 2 and 3, see the corrections ledger) AFTER the manifest froze; the revision manifest records the new hashes. The candidate did not change."},
           "frozen_artifacts_changed": changed, "index_tree_unchanged": pre.get("__index_tree__") == now["__index_tree__"], "index_files": now["__index_files__"],
           "checkpoint_b7u1a": {"files": len(cp["files"]), "verified": cp_ok, "manifest_sha256_prefix": sha(ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json")[:8]},
           "backups": backups,
           "tests": {"summary_lines": summ, "skipped": [l for l in full.splitlines() if l.startswith("SKIPPED")], "baseline_failing_ids": base, "final_failing_ids": fin, "b7u4_final_failing_ids": b4,
                     "final_minus_b7u4": sorted(set(fin) - set(b4)), "b7u4_minus_final": sorted(set(b4) - set(fin)), "baseline_equals_final": base == fin,
                     "all_in_b7t_file": all(i.startswith("FAILED tests/test_b7t_proposal_policy.py") for i in fin)}}
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    t = doc["tests"]
    print(json.dumps({"head": doc["git"]["head"][:8], "staged": doc["git"]["staged"], "candidate_unchanged": doc["candidate"]["unchanged"], "instrument_drift": inst_drift, "frozen_changed": changed,
                      "index_unchanged": doc["index_tree_unchanged"], "checkpoint": doc["checkpoint_b7u1a"], "backups": backups, "final_ids": len(fin), "final_minus_b7u4": t["final_minus_b7u4"],
                      "baseline_equals_final": t["baseline_equals_final"], "summary": summ[:2], "skipped": len(t["skipped"])}, indent=1))


if __name__ == "__main__":
    main()

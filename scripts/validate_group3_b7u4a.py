"""B7u4a regression manifest (read-only evidence collector). Writes ONLY results/group3_b7u4a_regression_manifest.json.

    python scripts/validate_group3_b7u4a.py --baseline PATH --b7u4-final-ids PATH --final-full PATH --final-summary PATH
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

OUT = ROOT / "results" / "group3_b7u4a_regression_manifest.json"
NEW_FILES = [
    "scripts/b7u4a_real_server.py", "scripts/b7u4a_real_index_binding.py", "scripts/b7u4a_real_authority.py", "scripts/b7u4a_confirmed_trials.py", "scripts/validate_group3_b7u4a.py",
    "tests/test_b7u4a_inventory_binding.py", "tests/test_b7u4a_isolation.py", "tests/test_b7u4a_confirmed_mode_focus.py",
    "results/group3_b7u4a_real_index_binding.json", "results/group3_b7u4a_confirmed_mode_browser.jsonl", "results/group3_b7u4a_isolation_audit.json", "results/group3_b7u4a_corrections_ledger.jsonl",
    "project_plan/GROUP3_B7U4A_REAL_INDEX_AND_CROSS_MODE_REPORT.md",
]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def ids(text: str) -> list[str]:
    return sorted({re.sub(r" - .*$", "", l.strip()) for l in text.splitlines() if l.startswith("FAILED ")})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--b7u4-final-ids", required=True)
    ap.add_argument("--final-full", required=True)
    ap.add_argument("--final-summary", required=True)
    a = ap.parse_args()
    ts = (ROOT / "artifacts" / "group3_b7u4a_backup" / "LATEST").read_text().strip()
    bdir = ROOT / "artifacts" / "group3_b7u4a_backup" / ts
    man = json.loads((bdir / "manifest.json").read_text())["files"]
    touched = {f: {"before_sha256": b, "after_sha256": sha(ROOT / f), "changed": b != sha(ROOT / f), "backup_copy_verified": sha(bdir / f) == b} for f, b in man.items()}
    pre = json.loads((ROOT / "artifacts" / "group3_b7u4a_logs" / "pre_hashes.json").read_text())
    now = v4.frozen_snapshot()
    frozen_changed = [k for k in pre if k in now and pre[k] != now[k]]
    pre_res = json.loads((ROOT / "artifacts" / "group3_b7u4a_logs" / "pre_b7u4_result_hashes.json").read_text())
    b7u4_results = {f: {"before": h, "after": sha(ROOT / f), "unchanged": h == sha(ROOT / f)} for f, h in pre_res.items()}
    cp = json.loads((ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json").read_text())
    cpb = ROOT / "artifacts" / "group3_b7u1a_checkpoint" / next(iter(os.listdir(ROOT / "artifacts" / "group3_b7u1a_checkpoint")))
    cp_ok = sum(1 for f in cp["files"] if (cpb / f["snapshot_relpath"]).is_file() and sha(cpb / f["snapshot_relpath"]) == f["sha256"])
    b4 = ROOT / "artifacts" / "group3_b7u4_backup"
    b4ts = (b4 / "LATEST").read_text().strip()
    b4man = json.loads((b4 / b4ts / "manifest.json").read_text())["files"]
    b4_ok = sum(1 for f, h in b4man.items() if sha(b4 / b4ts / f) == h)
    full = Path(a.final_full).read_text(encoding="utf-8")
    base_ids, b7u4_ids, final_ids = ids(Path(a.baseline).read_text()), ids(Path(a.b7u4_final_ids).read_text()), ids(full)
    summ = Path(a.final_summary).read_text(encoding="utf-8").splitlines()
    skipped = [l for l in full.splitlines() if l.startswith("SKIPPED")]
    status = git("status", "--porcelain").splitlines()
    new_present = {f: (ROOT / f).is_file() for f in NEW_FILES}
    doc = {
        "task": "4.B7u4a", "utc": datetime.now(timezone.utc).isoformat(),
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "staged": git("diff", "--cached", "--name-only").splitlines(), "status_lines": len(status),
                "worktrees": git("worktree", "list").splitlines(), "note": "HEAD alone is not the candidate: the working tree carries the uncommitted B7 candidate plus B7u2-B7u4a work."},
        "edited_existing_files": touched, "new_files_present": new_present,
        "frozen_artifacts_changed_since_phase0": frozen_changed, "index_tree_unchanged": pre.get("__index_tree__") == now["__index_tree__"], "index_files": now["__index_files__"],
        "b7u4_results_and_report_unchanged": b7u4_results, "checkpoint_b7u1a": {"files": len(cp["files"]), "verified": cp_ok}, "b7u4_backup_verified": {"files": len(b4man), "verified": b4_ok},
        "tests": {"summary_lines": [l for l in summ if re.search(r"passed|failed|PASS|FAIL", l)], "skipped": skipped,
                  "baseline_failing_ids": base_ids, "b7u4_final_failing_ids": b7u4_ids, "final_failing_ids": final_ids,
                  "baseline_minus_b7u4": sorted(set(base_ids) - set(b7u4_ids)), "final_minus_b7u4": sorted(set(final_ids) - set(b7u4_ids)), "b7u4_minus_final": sorted(set(b7u4_ids) - set(final_ids)),
                  "all_final_failures_in_b7t_file": all(i.startswith("FAILED tests/test_b7t_proposal_policy.py") for i in final_ids)},
    }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    t = doc["tests"]
    print(json.dumps({"git": {k: doc["git"][k] for k in ("head", "staged", "status_lines")}, "frozen_changed": frozen_changed, "index_unchanged": doc["index_tree_unchanged"], "checkpoint": doc["checkpoint_b7u4a"] if False else doc["checkpoint_b7u1a"],
                      "b7u4_results_unchanged": all(x["unchanged"] for x in b7u4_results.values()), "b7u4_backup": doc["b7u4_backup_verified"], "final_ids": len(final_ids),
                      "final_minus_b7u4": t["final_minus_b7u4"], "baseline_minus_b7u4": t["baseline_minus_b7u4"], "summary": t["summary_lines"][:3], "skipped": len(skipped)}, indent=1))


if __name__ == "__main__":
    main()

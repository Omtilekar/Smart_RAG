"""B7u4 UI harness mutants: seed one fault at a time into a COPY of src/api/static, serve that copy, run the scenarios that should notice it in a real browser, and
require at least one FAIL. A mutant that every scenario passes means the harness is blind to that fault. The real static files are never modified.

    python scripts/b7u4_ui_mutants.py            # all mutants; writes results/group3_b7u4_mutants.json and appends raw records to the browser JSONL
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import b7u4_browser as b  # noqa: E402

STATIC = ROOT / "src" / "api" / "static"
OUT = ROOT / "artifacts" / "group3_b7u4_logs" / "mutants"
RESULT = ROOT / "results" / "group3_b7u4_mutants.json"

MUTANTS = [
    ("stale_source_display", "the result shows the CURRENT mutable note instead of the one captured at Run", ["S1"],
     [("if (sentSource) note +=", "if (scope.source) note +="), (": ${sentSource}", ": ${scope.source}")]),
    ("old_plan_revival", "New Chat does not reset the scope state", ["N1", "N2"],
     [("if (scope.active) resetScopeForNewChat();", "")]),
    ("duplicate_run", "no in-flight guard and the preview is not consumed after Run", ["D1"],
     [("    if (scope.running) return;\n    if (!scope.digest || scope.readyKey !== scopeKey()) {\n      invalidateConfirmation(\"Preview the scope again before running.\");",
       "    if (!scope.digest || scope.readyKey !== scopeKey()) {\n      invalidateConfirmation(\"Preview the scope again before running.\");"),
      ("    scope.digest = null;\n    scope.planId = null;\n    scope.readyKey = null;\n    setScopeState(\"executing\");", "    setScopeState(\"executing\");"),
      ("    scope.running = true;\n    scope.run.disabled = true;\n", "    scope.running = true;\n")]),
    ("prefill_from_prose", "the workbench applies prose suggestions to the form", ["P1"],
     [("applySuggestions: !scope.workbench", "applySuggestions: true")]),
    ("late_preview_revival", "a late or out-of-order Preview response is applied", ["E1"],
     [("    if (mySeq !== scope.previewSeq) return; // late or out-of-order response\n", ""),
      ("    if (myKey !== scopeKey()) { setScopeStatus(\"The form changed while previewing. Preview again.\"); return; }\n", "")]),
    ("first_match_autoselect", "the first catalogue candidate is selected automatically", ["C1"],
     [("      scope.results.appendChild(li);\n    }\n  }", "      scope.results.appendChild(li);\n    }\n    if (data.candidates.length) pickCandidate(data.candidates[0]);\n  }")]),
]


def build(name, edits):
    dst = OUT / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(STATIC, dst)
    js = (dst / "app.js").read_text(encoding="utf-8")
    for old, new in edits:
        if js.count(old) != 1:
            raise SystemExit(f"mutant {name}: pattern not unique/found ({js.count(old)}): {old[:70]!r}")
        js = js.replace(old, new, 1)
    (dst / "app.js").write_text(js, encoding="utf-8")
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8120)
    ap.add_argument("--only", default=None)
    args = ap.parse_args()
    results = []
    for i, (name, desc, scenarios, edits) in enumerate(MUTANTS):
        if args.only and name != args.only:
            continue
        dst = build(name, edits)
        ns = argparse.Namespace(phase=f"mutant:{name}", label=f"mutant_{name}", mode="workbench_v1", scenarios=",".join(scenarios), static=str(dst), stale=False,
                                port=args.port + 4 * i, cdp_port=9350 + i, no_write=False)
        recs = b.run(ns)
        flagged = [r["scenario"] for r in recs if r["verdict"] == "FAIL"]
        results.append({"mutant": name, "fault": desc, "scenarios_run": scenarios, "verdicts": {r["scenario"]: r["verdict"] for r in recs}, "flagged_by": flagged, "caught": bool(flagged)})
        print(f"MUTANT {name:24} {'CAUGHT by ' + ','.join(flagged) if flagged else 'NOT CAUGHT'}", flush=True)
    doc = {"utc": datetime.now(timezone.utc).isoformat(), "all_caught": all(r["caught"] for r in results), "mutants": results}
    RESULT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return 0 if doc["all_caught"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

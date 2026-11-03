"""B7v handoff verifier. Checks ONLY the new B7v outputs and their references (never production paths, never an existing verifier's results). Read-only.

    python scripts/verify_group3_b7v_handoff.py          # exit 0 only if every check passes
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOM = "results/group3_b7v_candidate_bill_of_materials.json"
DISP = "results/group3_b7v_regression_disposition.json"
GATES = "results/group3_b7v_release_gate_matrix.json"
PREFLIGHT = "results/group3_b7v_preflight.jsonl"
DOCS = ["project_plan/GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md", "project_plan/GROUP3_B7V_INDEPENDENT_REVIEW_AND_RELEASE_HANDOFF.md", "project_plan/GROUP3_B7V_ENGINEERING_CLOSURE_REPORT.md"]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(rel, root=ROOT):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def jsonl(rel, root=ROOT):
    out = []
    for n, line in enumerate((Path(root) / rel).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        v = json.loads(line)                       # one complete object per line; concatenated documents fail here
        assert isinstance(v, dict), f"{rel}:{n} is not an object"
        out.append(v)
    return out


def check_bom(root=ROOT) -> list[str]:
    errs = []
    d = load(BOM, root)
    files = d["files"]
    paths = [f["path"] for f in files]
    if paths != sorted(paths) or len(set(paths)) != len(paths):
        errs.append("BOM files are not sorted/unique")
    digest = hashlib.sha256("\n".join(f"{f['path']}\t{f['sha256']}" for f in files).encode("utf-8")).hexdigest()
    if digest != d["bom_combined_sha256"]:
        errs.append("BOM combined digest does not recompute")
    for f in files:
        p = Path(root) / f["path"]
        if not p.is_file():
            errs.append(f"missing: {f['path']}")
        elif sha(p) != f["sha256"]:
            errs.append(f"changed since the BOM was generated: {f['path']}")
        if re.search(r"[A-Za-z]:\\\\|[A-Za-z]:/Users|/home/", f["path"]):
            errs.append(f"absolute path in BOM: {f['path']}")
    rec = d["reconciliation"]
    if not rec["b7u5_candidate_unchanged"] or rec["b7u5_files_differing_from_working_tree"]:
        errs.append("B7u5 candidate files differ from the frozen manifest")
    if not rec["b7u5_manifest_self_consistent"]:
        errs.append("B7u5 manifest digest is not self-consistent")
    if rec["b7u1a_checkpoint"]["snapshot_files_verified"] != rec["b7u1a_checkpoint"]["files"] or rec["b7u1a_checkpoint"]["live_missing"]:
        errs.append("B7u1a checkpoint snapshot not fully verified or live files missing")
    if d["git"]["staged"]:
        errs.append("something is staged")
    return errs


def check_candidate_matches_frozen_manifest(root=ROOT) -> list[str]:
    m = load("configs/group3_b7u5_audit_manifest.json", root)["candidate"]
    bad = [f for f, h in m["files"].items() if sha(Path(root) / f) != h]
    d = hashlib.sha256("\n".join(f"{k}\t{v}" for k, v in sorted(m["files"].items())).encode()).hexdigest()
    return ([f"candidate drift: {bad}"] if bad else []) + ([] if d == m["combined_sha256"] else ["frozen candidate digest does not recompute"])


def check_json(root=ROOT) -> list[str]:
    errs = []
    for rel in (BOM, DISP, GATES):
        try:
            load(rel, root)
        except Exception as exc:  # noqa: BLE001
            errs.append(f"{rel}: {type(exc).__name__}")
    try:
        rows = jsonl(PREFLIGHT, root)
        if not rows or rows[0].get("record") != "preflight":
            errs.append("preflight record missing")
    except Exception as exc:  # noqa: BLE001
        errs.append(f"{PREFLIGHT}: {type(exc).__name__}: {exc}")
    return errs


def check_disposition(root=ROOT) -> list[str]:
    errs = []
    d = load(DISP, root)
    f = d["fresh_run"]
    if f["failing_id_count"] != len(f["failing_ids"]):
        errs.append("failing id count mismatch")
    if not f["all_in_b7t_file"] and not d["deltas"]["fresh_minus_b7u5"]:
        errs.append("failures outside the B7t file but no delta reported")
    if "UNRESOLVED" not in d["b7t_disposition"]["status"]:
        errs.append("B7t disposition must say UNRESOLVED")
    if d["b7t_disposition"]["source_still_reachable_from_live_flows"]["claim"] != "this is NOT dead code":
        errs.append("reachability claim missing")
    return errs


def check_gates(root=ROOT) -> list[str]:
    errs = []
    d = load(GATES, root)
    t = d["top_level_verdicts"]
    if t["lan_public_network_release"] != "NO GO":
        errs.append("network release must be NO GO")
    if t["independent_technical_and_human_product_evaluation"] != "NOT ESTABLISHED":
        errs.append("independent evaluation must be NOT ESTABLISHED")
    if d["signed_off_by"]:
        errs.append("signed_off_by must be empty (no independent reviewer exists)")
    for g in d["gates"]:
        if g["verdict"] in ("GO",) and g["id"] != "local_engineering_closure":
            errs.append(f"gate {g['id']} must not be GO")
    return errs


def check_docs(root=ROOT) -> list[str]:
    errs = []
    for rel in DOCS:
        p = Path(root) / rel
        if not p.is_file():
            errs.append(f"missing doc: {rel}")
            continue
        t = p.read_text(encoding="utf-8")
        if "NOT ESTABLISHED" not in t or "NO GO" not in t:
            errs.append(f"{rel}: must state NOT ESTABLISHED and NO GO")
        if re.search(r"independently (validated|verified|audited)\b(?! by none)", t, re.I) and "not independently" not in t.lower():
            errs.append(f"{rel}: suspicious independence claim")
    return errs


def run_all(root=ROOT) -> dict:
    return {"bom": check_bom(root), "candidate": check_candidate_matches_frozen_manifest(root), "json": check_json(root), "disposition": check_disposition(root), "gates": check_gates(root), "docs": check_docs(root)}


def main() -> int:
    res = run_all()
    for k, v in res.items():
        print(f"{k:12} {'PASS' if not v else 'FAIL'}" + ("" if not v else "  " + "; ".join(v[:5])))
    return 0 if not any(res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

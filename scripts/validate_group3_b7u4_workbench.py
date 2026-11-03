"""B7u4 validation evidence collector (read-only): integrity (hashes before/after), search latency on the REAL offline catalogue/inventory, browser and mutant summaries.

    python scripts/validate_group3_b7u4_workbench.py --pre-hashes PATH --browser-label final --tests-file PATH --out results/group3_b7u4_workbench_validation.json

Reads files only; never starts a server, a browser, a provider or touches an index. Writes ONLY the --out file."""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.api import workbench_catalogue as wc  # noqa: E402

BACKUP_ROOT = ROOT / "artifacts" / "group3_b7u4_backup"
CAT, INV = ROOT / "configs" / "group3_entity_catalogue_v1.json", ROOT / "configs" / "group3_dense_coverage_inventory_v1.json"


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frozen_snapshot() -> dict:
    files = [".env.example", "Progress.md", "configs/group3_entity_catalogue_v1.json", "configs/group3_dense_coverage_inventory_v1.json", "results/group3_b7u2_catalogue_coverage.json",
             "results/group3_b7u2a_dense_metadata_coverage.json", "configs/group3_company_aliases.json", "configs/group3_company_alias_seeds.json",
             "configs/phase_4_4_full_corpus_vector_index.json", "results/phase_4_4_full_corpus_vector_index_summary.json", "src/router/catalogue.py", "src/router/aliases.py",
             "src/api/dependencies.py", "src/api/service.py", "src/api/query_contract.py", "src/generation/minimal.py", "tests/conftest.py", "src/api/request_boundary.py"]
    files += glob.glob("configs/group3_b7[st]_*.json", root_dir=ROOT) + glob.glob("results/group3_b7[st]_*", root_dir=ROOT) + glob.glob("artifacts/group3_b7u3*_preedit_backup/**/*", recursive=True, root_dir=ROOT)
    out = {f: sha(ROOT / f) for f in sorted(set(files)) if (ROOT / f).is_file()}
    tree = []
    for r, _d, fs in os.walk(ROOT / "artifacts" / "indexes_full"):
        for f in sorted(fs):
            p = Path(r) / f
            st = p.stat()
            tree.append((p.relative_to(ROOT).as_posix(), st.st_size, st.st_mtime_ns))
    out["__index_tree__"] = hashlib.sha256(json.dumps(sorted(tree)).encode()).hexdigest()
    out["__index_files__"] = len(tree)
    return out


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def latency() -> dict:
    inv = json.loads(INV.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    w = wc.WorkbenchCatalogue.load(CAT, INV, identity_probe=lambda: {"index_identity_hash": inv["index_identity_hash"], "table_version": inv["table_version"]})
    load_s = time.perf_counter() - t0
    qs = ["microsoft", "MICROSOFT CORP", "walt disney", "apple", "inc", "corp", "bank", "holdings", "789019", "ford motor", "general", "international business machines", "zz unknown name"] * 25
    ms = []
    for q in qs:
        t = time.perf_counter()
        w.search(q)
        ms.append((time.perf_counter() - t) * 1000)
    ms.sort()
    cov = []
    for i in range(500):
        t = time.perf_counter()
        w.coverage(789019 + i, 2010)
        cov.append((time.perf_counter() - t) * 1000)
    cov.sort()
    pick = lambda a, q: round(a[int(q * (len(a) - 1))], 3)  # noqa: E731
    return {"one_time_load_s": round(load_s, 3), "inventory_fresh": w.inventory_fresh, "catalogue_ok": w.ok, "queries": len(ms),
            "search_ms": {"p50": pick(ms, .5), "p95": pick(ms, .95), "p99": pick(ms, .99), "max": round(ms[-1], 3)},
            "coverage_ms": {"p50": pick(cov, .5), "p95": pick(cov, .95)}, "target_p95_server_ms": 200, "within_target": pick(ms, .95) <= 200,
            "note": "pure in-process timings on this machine after a single load; excludes HTTP and browser. Targets, not guarantees."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre-hashes", required=True)
    ap.add_argument("--browser-label", default="final")
    ap.add_argument("--tests-file", default=None)
    ap.add_argument("--out", default=str(ROOT / "results" / "group3_b7u4_workbench_validation.json"))
    a = ap.parse_args()

    latest = (BACKUP_ROOT / "LATEST").read_text().strip()
    man = json.loads((BACKUP_ROOT / latest / "manifest.json").read_text())["files"]
    touched = {}
    for f, before in man.items():
        copy_ok = sha(BACKUP_ROOT / latest / f) == before
        after = sha(ROOT / f)
        touched[f] = {"before_sha256": before, "after_sha256": after, "changed": before != after, "backup_copy_verified": copy_ok}
    pre = json.loads(Path(a.pre_hashes).read_text())
    now = frozen_snapshot()
    frozen_diff = {"changed": [k for k in pre if k in now and pre[k] != now[k]], "removed": [k for k in pre if k not in now], "inventory_file_sha256_now": sha(INV)}
    cp = json.loads((ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json").read_text())
    cpb = ROOT / "artifacts" / "group3_b7u1a_checkpoint" / next(iter(os.listdir(ROOT / "artifacts" / "group3_b7u1a_checkpoint")))
    cp_ok = sum(1 for f in cp["files"] if (cpb / f["snapshot_relpath"]).is_file() and sha(cpb / f["snapshot_relpath"]) == f["sha256"])
    backups = {d: len([p for p in (ROOT / "artifacts" / d).rglob("*") if p.is_file()]) for d in ("group3_b7u3_preedit_backup", "group3_b7u3a_preedit_backup")}

    recs = [json.loads(l) for l in (ROOT / "results" / "group3_b7u4_browser_traces.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    browser = {r["scenario"] + ("/stale" if r.get("stale_inventory") else ""): {"verdict": r["verdict"], "viewport_measured": r.get("viewport_measured"), "failed_checks": [c["label"] for c in r["checks"] if not c["ok"]]}
               for r in recs if r["label"].startswith(a.browser_label)}
    prefix = {r["scenario"]: {"verdict": r["verdict"], "failed_checks": [c["label"] for c in r["checks"] if not c["ok"]]} for r in recs if r["phase"] == "prefix_baseline"}
    mutants = json.loads((ROOT / "results" / "group3_b7u4_mutants.json").read_text()) if (ROOT / "results" / "group3_b7u4_mutants.json").is_file() else None
    tests = Path(a.tests_file).read_text(encoding="utf-8").splitlines() if a.tests_file and Path(a.tests_file).is_file() else None
    doc = {
        "task": "4.B7u4", "utc": datetime.now(timezone.utc).isoformat(),
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "staged_files": git("diff", "--cached", "--name-only").splitlines(), "status_lines": len(git("status", "--porcelain").splitlines())},
        "touched_files": touched, "frozen_artifacts": frozen_diff, "index_tree_unchanged": pre.get("__index_tree__") == now["__index_tree__"], "index_files": now["__index_files__"],
        "checkpoint_b7u1a": {"files": len(cp["files"]), "verified": cp_ok}, "preedit_backups_file_counts": backups,
        "latency_real_catalogue": latency(), "browser_prefix_baseline_unmodified_ui": prefix, "browser_candidate": browser, "ui_mutants": mutants, "tests_raw": tests,
        "forbidden_calls": {"note": "all server runs used synthetic fakes behind loopback; no provider, AWS, network download, install, model load, index/SQL write or protected-TEST access is performed by any B7u4 script (static tests assert the scripts contain none)"},
    }
    Path(a.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if k in ("git", "index_tree_unchanged", "checkpoint_b7u1a", "frozen_artifacts")}, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()

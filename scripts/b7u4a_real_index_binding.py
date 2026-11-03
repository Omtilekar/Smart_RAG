"""B7u4a Phase 1 - the REAL opt-in `workbench_v1` app assembled against the REAL local index, with a deterministic fake generation provider.

    python scripts/b7u4a_real_index_binding.py [--write]

What is REAL: `create_app(dependencies=None, query_contract="workbench_v1")` runs its normal lifespan -> `build_production_dependencies()` -> frozen config/summary identity
check, `open_production_database/open_production_table`, `validate_production_table` (schema, row count, scalar indexes, 1-row metadata peek), the read-only
`data/xbrl.duckdb` gazetteer and `XbrlFactIndex`, and the request boundary (enforced). What is STUBBED (and recorded as such): the Qwen model loader (no model is loaded), the
one-row VECTOR smoke lookup (no vector column is read), the retriever's query encoder/search (a scoped spy returns fixed rows) and the generation provider (deterministic fake,
no paid or network call). No index write, no embedding read, no unscoped search: the only index reads are `table.version`, `table.count_rows()` and predicate-scoped
`count_rows(filter="cik = X AND fiscal_year = Y")` (BTree-indexed scalars) used to cross-check the inventory against the live table.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import httpx  # noqa: E402

from src.artifacts.versioning import compute_index_identity_hash  # noqa: E402
from src.index.lancedb_index_full import open_chunk_table, open_database  # noqa: E402
from src.retrieval.production import PRODUCTION_INDEX_CONFIG  # noqa: E402
from src.storage import get_storage  # noqa: E402

LOGS = ROOT / "artifacts" / "group3_b7u4a_logs"
CAT = ROOT / "configs" / "group3_entity_catalogue_v1.json"
INV = ROOT / "configs" / "group3_dense_coverage_inventory_v1.json"
OUT = ROOT / "results" / "group3_b7u4a_real_index_binding.json"


def live_index_facts() -> dict:
    """Independent, read-only facts about the real table through a FRESH handle (not the app's)."""
    cfg = json.loads((ROOT / PRODUCTION_INDEX_CONFIG).read_text(encoding="utf-8"))
    path = get_storage().index_dir_full(cfg["phase_4_1_config_hash"], cfg["chunk_config_hash"], cfg["embedding_model"], cfg["embedding_model_revision"])
    table = open_chunk_table(open_database(path))
    return {"table": table, "actual_table_version": table.version, "actual_row_count": table.count_rows(),
            "config_identity_hash": cfg["index_identity_hash"], "recomputed_identity_hash": compute_index_identity_hash(cfg["index_identity"])}


class RealServer:
    """The real app in a subprocess (real lifespan on its main thread, boundary enforced) plus its control port."""

    def __init__(self, *, mode="workbench_v1", port=8130, inventory=None, brk="none", timeout=120):
        self.base, self.ctl = f"http://127.0.0.1:{port}", f"http://127.0.0.1:{port + 1}"
        cmd = [sys.executable, "-u", str(ROOT / "scripts" / "b7u4a_real_server.py"), "--mode", mode, "--port", str(port), "--control-port", str(port + 1), "--break", brk]
        if inventory:
            cmd += ["--inventory", str(inventory)]
        LOGS.mkdir(parents=True, exist_ok=True)
        self.log = open(LOGS / f"real_server_{port}.log", "ab")
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=self.log, stderr=self.log, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.client = httpx.Client(base_url=self.base, headers={"Host": f"127.0.0.1:{port}"}, timeout=30)
        end = time.time() + timeout
        while time.time() < end:
            if self.proc.poll() is not None:
                raise RuntimeError("real server exited during startup; see artifacts/group3_b7u4a_logs")
            try:
                if self.client.get("/status").json().get("ready"):
                    return
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)
        self.stop()
        raise RuntimeError("real server did not become ready")

    def counters(self):
        return httpx.get(self.ctl + "/counters", timeout=10).json()

    def reset(self):
        httpx.get(self.ctl + "/reset", timeout=10)

    def session(self):
        return self.client.post("/session").json()["token"]

    def post(self, token, path, body, plan=None):
        h = {"Content-Type": "application/json", "X-Session-Token": token}
        if plan:
            h["X-Plan-Id"] = plan
        return self.client.post(path, content=json.dumps(body).encode(), headers=h)

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.client.close()
        self.log.close()


def reps(inv: dict, cat: dict) -> dict:
    """Representative CIKs chosen from the data (deterministic): XBRL/dense overlap, dense-only, XBRL-only (no dense chunks)."""
    by: dict[int, dict] = {}
    for c, y, k in inv["pairs"]:
        by.setdefault(c, {})[y] = k
    xb = {int(c) for c in cat["coverage"]}
    overlap = [c for c in sorted(by) if c in xb and any(2016 <= y <= 2020 for y in by[c])]
    dense_only = sorted(c for c in by if c not in xb)
    xbrl_only = sorted(c for c in xb if c not in by)
    c0 = overlap[0]
    fy0 = sorted(y for y in by[c0] if 2016 <= y <= 2020)[0]
    return {"overlap": {"cik": c0, "fy": fy0, "rows": by[c0][fy0]}, "dense_only": {"cik": dense_only[0], "fy": sorted(by[dense_only[0]])[0], "rows": by[dense_only[0]][sorted(by[dense_only[0]])[0]]},
            "xbrl_only": {"cik": xbrl_only[0], "fy": 2018, "rows": 0}, "counts": {"dense_ciks": len(by), "xbrl_ciks": len(xb), "dense_only": len(dense_only), "xbrl_only": len(xbrl_only), "overlap": len(overlap)}}


def coverage_view(client, cik, fy):
    r = client.get("/workbench/catalogue/coverage", params={"cik": cik, "fy": fy})
    j = r.json()
    return {"http": r.status_code, "dense_cik_state": j["dense"]["cik_state"], "dense_fy_state": j["dense"].get("fy_state"), "indexed_chunks_fy": j["dense"].get("fy_indexed_chunks"),
            "reasons": j["dense"].get("reasons"), "xbrl_submissions": j["xbrl_submissions"]["state"], "xbrl_facts": j["xbrl_facts"]["state"], "exact_fact": j["exact_fact_eligibility"]}


def variant(base: dict, **edits) -> dict:
    d = copy.deepcopy(base)
    d.update(edits)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    inv = json.loads(INV.read_text(encoding="utf-8"))
    cat = json.loads(CAT.read_text(encoding="utf-8"))
    live = live_index_facts()
    R = reps(inv, cat)
    doc = {"task": "4.B7u4a", "provenance": {
        "real": ["create_app(dependencies=None) lifespan", "build_production_dependencies()", "frozen config/summary identity check", "real LanceDB table open + validate_production_table",
                 "real data/xbrl.duckdb gazetteer + XbrlFactIndex (read-only)", "request boundary enforced", "real catalogue + inventory files"],
        "stubbed": ["Qwen model loader (no model loaded)", "1-row vector smoke lookup (no vector column read)", "retriever encode/search (scoped spy)", "generation provider (deterministic fake; no paid/network call)"]},
        "inventory": {"identity": inv["index_identity_hash"], "table_version": inv["table_version"], "row_count_manifest": inv.get("row_count_manifest"), "complete": inv["complete"]},
        "live": {"actual_table_version": live["actual_table_version"], "actual_row_count": live["actual_row_count"], "config_identity_hash": live["config_identity_hash"],
                 "recomputed_identity_hash": live["recomputed_identity_hash"]}, "representatives": R, "cases": []}
    doc["live"]["identity_matches_inventory"] = live["recomputed_identity_hash"] == inv["index_identity_hash"]
    doc["live"]["version_matches_inventory"] = live["actual_table_version"] == inv["table_version"]
    doc["live"]["row_count_matches_inventory"] = live["actual_row_count"] == inv.get("row_count_manifest")

    # ---- predicate-scoped live cross-check of the inventory (BTree scalars only; no vector column)
    t0 = time.perf_counter()
    cross = []
    for name in ("overlap", "dense_only", "xbrl_only"):
        r = R[name]
        n = live["table"].count_rows(filter=f"cik = {r['cik']} AND fiscal_year = {r['fy']}")
        cross.append({"which": name, "cik": r["cik"], "fy": r["fy"], "inventory_rows": r["rows"], "live_rows": n, "match": n == r["rows"]})
    doc["live_crosscheck"] = {"pairs": cross, "all_match": all(c["match"] for c in cross), "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
                              "method": "table.count_rows(filter='cik = X AND fiscal_year = Y') through a fresh read-only handle"}

    port_box = {"n": 8130}

    def run_case(label, *, inventory_path=None, brk="none", expect_fresh):
        port_box["n"] += 2
        srv = RealServer(port=port_box["n"], inventory=inventory_path, brk=brk)
        try:
            cov = {k: coverage_view(srv.client, R[k]["cik"], R[k]["fy"]) for k in ("overlap", "dense_only", "xbrl_only")}
            ident = srv.client.get("/workbench/catalogue/search", params={"q": str(R["overlap"]["cik"])}).json()["catalogue"]["inventory"]
            c = srv.counters()
            rec = {"case": label, "break": brk, "actual_table_version": c["live"].get("table_version") if brk == "none" else "(handle altered: %s)" % brk,
                   "actual_identity": c["live"].get("identity"), "actual_row_count": c["live"].get("row_count"),
                   "inventory_version": ident.get("table_version"), "inventory_identity": ident.get("index_identity_hash"), "inventory_row_count": ident.get("row_count_manifest"),
                   "validation_fresh": ident["fresh"], "validation_reasons": ident["reasons"], "coverage": cov, "expected_fresh": expect_fresh,
                   "backend_calls": {"dense": len(c["dense"]), "provider": c["provider"], "xbrl": len(c["xbrl"])}}
            states = {v["dense_cik_state"] for v in cov.values()}
            rec["pass"] = (ident["fresh"] == expect_fresh) and (expect_fresh or states == {"unverified"}) and not any(rec["backend_calls"].values())
            if expect_fresh:
                rec["pass"] = rec["pass"] and cov["overlap"]["dense_fy_state"] == "present" and cov["dense_only"]["dense_fy_state"] == "present" and cov["xbrl_only"]["dense_fy_state"] == "absent"
            doc["cases"].append(rec)
            print(f"  {label:48} fresh={ident['fresh']!s:5} dense={sorted(states)} pass={rec['pass']}", flush=True)
            return rec
        finally:
            srv.stop()

    tmp = Path(tempfile.mkdtemp(prefix="b7u4a_inv_"))
    try:
        def write(name, obj=None, text=None):
            p = tmp / name
            p.write_text(text if text is not None else json.dumps(obj), encoding="utf-8")
            return p
        run_case("valid_real_inventory_real_index", expect_fresh=True)
        run_case("inventory_claims_other_table_version", inventory_path=write("v.json", variant(inv, table_version=inv["table_version"] + 1)), expect_fresh=False)
        run_case("inventory_claims_other_identity", inventory_path=write("i.json", variant(inv, index_identity_hash="c" * 64)), expect_fresh=False)
        run_case("inventory_row_count_differs_from_live_table", inventory_path=write("r.json", variant(inv, row_count_manifest=inv["row_count_manifest"] - 1)), expect_fresh=False)
        run_case("inventory_missing", inventory_path=tmp / "does_not_exist.json", expect_fresh=False)
        run_case("inventory_partial_flag", inventory_path=write("p.json", variant(inv, complete=False)), expect_fresh=False)
        run_case("inventory_malformed_json", inventory_path=write("m.json", text="{ not json"), expect_fresh=False)
        run_case("inventory_bad_checksum", inventory_path=write("c.json", variant(inv, pairs_sha256="0" * 64)), expect_fresh=False)
        run_case("inventory_pairs_tampered", inventory_path=write("t.json", variant(inv, pairs=inv["pairs"] + [[R["xbrl_only"]["cik"], 2018, 1]])), expect_fresh=False)

        run_case("index_handle_unreachable", brk="table_unreachable", expect_fresh=False)
        run_case("index_handle_missing", brk="table_missing", expect_fresh=False)
        run_case("runtime_identity_missing", brk="runtime_identity_missing", expect_fresh=False)
        run_case("runtime_identity_differs", brk="runtime_identity_differs", expect_fresh=False)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    doc["summary"] = {"cases": len(doc["cases"]), "all_pass": all(c["pass"] for c in doc["cases"]), "failed": [c["case"] for c in doc["cases"] if not c["pass"]],
                      "live_matches_inventory": all(doc["live"][k] for k in ("identity_matches_inventory", "version_matches_inventory", "row_count_matches_inventory")),
                      "crosscheck_all_match": doc["live_crosscheck"]["all_match"]}
    print(json.dumps({"live": doc["live"], "live_crosscheck": doc["live_crosscheck"], "summary": doc["summary"]}, indent=1))
    if args.write:
        OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", OUT.name)
    return 0 if doc["summary"]["all_pass"] and doc["summary"]["live_matches_inventory"] and doc["summary"]["crosscheck_all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

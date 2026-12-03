"""B7u4a Phase 3/4: authority-separation and dense-only-CIK probes against the REAL opt-in app (real index handle, real xbrl.duckdb gazetteer, real catalogue + inventory, enforced boundary),
with a fake provider and a scoped spy retriever. Every probe records the backend-call deltas (dense / XBRL / provider) and the response; unauthorised probes must cost ZERO calls.

    python scripts/b7u4a_real_authority.py [--write]     # writes results/group3_b7u4a_isolation_audit.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import b7u4a_real_index_binding as rb  # noqa: E402

OUT = ROOT / "results" / "group3_b7u4a_isolation_audit.json"
TAG = "EarningsPerShareBasic"


def task(company, kind="narrative", fy=2019, **kw):
    t = {"company": company, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": fy},
         "task": {"kind": "narrative_summary", "topics": ["employees and human capital"]} if kind == "narrative" else {"kind": "xbrl_fact", "tag": TAG}}
    t.update(kw)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    inv = json.loads(rb.INV.read_text(encoding="utf-8"))
    cat = json.loads(rb.CAT.read_text(encoding="utf-8"))
    R = rb.reps(inv, cat)
    shared = next(a for a in cat["aliases"] if a["alias_type"] == "official_name" and len(a["ciks"]) > 1)
    legacy = next(a for a in cat["aliases"] if a["alias_type"] == "verified_short_name" and a["status"] == "proposed")
    quarantined = next(a for a in cat["aliases"] if a["status"] == "quarantined" and a["literal"] == "MSFT")
    dense_only, overlap = R["dense_only"], R["overlap"]
    srv = rb.RealServer(port=8170)
    probes = []
    try:
        tok = srv.session()

        def probe(name, expect, fn, *, zero=True):
            srv.reset()
            out = fn()
            c = srv.counters()
            calls = {"dense": len(c["dense"]), "xbrl": len(c["xbrl"]), "provider": c["provider"]}
            ok = expect(out) and (not zero or not any(calls.values()))
            probes.append({"probe": name, "response": out, "backend_calls": calls, "dense_filters": c["dense"], "xbrl_calls": c["xbrl"], "expected_zero_calls": zero, "pass": bool(ok)})
            print(f"  {name:58} calls={calls} pass={ok}", flush=True)

        def prepare(t, source=None):
            r = srv.post(tok, "/query/prepare", {"source_question": source, "task": t})
            j = r.json()
            return {"http": r.status_code, "status": j.get("status"), "reasons": j.get("reasons"), "has_digest": bool(j.get("confirmation_digest")), "has_canonical": bool(j.get("canonical_task")),
                    "n_company_choices": len((j.get("choices") or {}).get("companies") or [])}, r

        not_exec = lambda o: o["status"] in ("rejected", "needs_selection") and not o["has_digest"] and not o["has_canonical"]  # noqa: E731
        # ---- Phase 4: the dense-only CIK limitation, with a REAL dense-only CIK
        def p_search():
            j = srv.client.get("/workbench/catalogue/search", params={"q": str(dense_only["cik"])}).json()
            c = j["candidates"][0] if j["candidates"] else {}
            return {"candidate": {k: c.get(k) for k in ("cik", "name", "identified", "accepted_by_validator", "provenance")}, "dense_cik_state": (c.get("coverage") or {}).get("dense", {}).get("cik_state"),
                    "notices": j["notices"]}
        probe("dense_only: search shows a nameless indexed CIK", lambda o: o["candidate"]["identified"] is False and o["candidate"]["name"] is None and o["dense_cik_state"] == "present"
              and all(p in " ".join(o["notices"]) for p in ("indexed metadata only", "registrant identity not verified by this catalogue", "not currently executable")), p_search)
        probe("dense_only: typed CIK, narrative -> validator rejects (company_unknown)", lambda o: not_exec(o) and "company_unknown" in o["reasons"], lambda: prepare(task({"cik": dense_only["cik"]}, fy=dense_only["fy"]))[0])
        probe("dense_only: typed CIK, XBRL fact -> validator rejects (company_unknown)", lambda o: not_exec(o) and "company_unknown" in o["reasons"], lambda: prepare(task({"cik": dense_only["cik"]}, "xbrl", fy=2018))[0])

        def p_forged_exec():
            r = srv.post(tok, "/query/execute", {"source_question": None, "task": task({"cik": dense_only["cik"]}, fy=dense_only["fy"]), "confirmation_digest": "0" * 64}, plan="forged-plan")
            j = r.json()
            return {"http": r.status_code, "status": j.get("status"), "reason_code": j.get("reason_code"), "answer": j.get("answer")}
        probe("dense_only: forged digest + forged plan -> refused", lambda o: o["status"] == "rejected" and o["answer"] is None, p_forged_exec)
        # ---- Phase 3: authority probes with real data
        probe("shared real name stays ambiguous (needs_selection, >=2 CIKs)", lambda o: o["status"] == "needs_selection" and o["n_company_choices"] >= 2 and "company_ambiguous" in o["reasons"],
              lambda: prepare(task({"name": shared["literal"]}, "xbrl"))[0])
        probe("legacy short alias typed as a name -> not accepted", lambda o: not_exec(o) and "company_unknown" in o["reasons"], lambda: prepare(task({"name": legacy["literal"]}, "xbrl"))[0])
        probe("quarantined ticker 'MSFT' typed as a name -> not accepted", lambda o: not_exec(o) and "company_unknown" in o["reasons"], lambda: prepare(task({"name": quarantined["literal"]}, "xbrl"))[0])
        probe("unmatched CIK", lambda o: not_exec(o) and "company_unknown" in o["reasons"], lambda: prepare(task({"cik": 99999999}, "xbrl"))[0])
        probe("SQL-looking company name", lambda o: not_exec(o), lambda: prepare(task({"name": "ACME CORP' OR cik > 0 --"}, "xbrl"))[0])
        probe("smuggled coverage/authority fields", lambda o: o["status"] == "rejected" and "task_invalid" in o["reasons"] and not o["has_digest"],
              lambda: prepare({**task({"cik": overlap["cik"]}, fy=overlap["fy"]), "coverage": {"dense": "present"}, "authorized": True})[0])

        def p_stale():
            o, r = prepare(task({"cik": overlap["cik"]}, fy=overlap["fy"]))
            digest, plan = r.json()["confirmation_digest"], r.headers["x-plan-id"]
            res = {}
            for label, mut in (("tag", task({"cik": overlap["cik"]}, "xbrl", fy=overlap["fy"])), ("form", {**task({"cik": overlap["cik"]}, fy=overlap["fy"]), "form": "10-Q"}),
                               ("fy", task({"cik": overlap["cik"]}, fy=overlap["fy"] + 1)), ("cik", task({"cik": dense_only["cik"]}, fy=overlap["fy"]))):
                j = srv.post(tok, "/query/execute", {"source_question": None, "task": mut, "confirmation_digest": digest}, plan=plan).json()
                res[label] = {"status": j.get("status"), "answer": j.get("answer")}
            return res
        probe("changed form/tag/FY/CIK after preview -> every execute refused", lambda o: all(v["status"] == "rejected" and v["answer"] is None for v in o.values()), p_stale)

        def p_plan():
            o, r = prepare(task({"cik": overlap["cik"]}, fy=overlap["fy"]))
            digest, plan = r.json()["confirmation_digest"], r.headers["x-plan-id"]
            res = {}
            for label, pid in (("tampered", plan[:-1] + ("A" if plan[-1] != "A" else "B")), ("missing", None), ("other_session_token", plan)):
                t2 = srv.session() if label == "other_session_token" else tok
                j = srv.post(t2, "/query/execute", {"source_question": None, "task": task({"cik": overlap["cik"]}, fy=overlap["fy"]), "confirmation_digest": digest}, plan=pid).json()
                res[label] = {"status": j.get("status"), "reason_code": j.get("reason_code"), "answer": j.get("answer")}
            return res
        probe("tampered / missing / cross-session plan id -> refused", lambda o: all(v["status"] == "rejected" and v["answer"] is None for v in o.values()), p_plan)
        probe("hostile coverage query parameters", lambda o: all(v in (200, 422) for v in o.values()),
              lambda: {k: srv.client.get("/workbench/catalogue/coverage", params=p).status_code for k, p in (("sql_cik", {"cik": "1;DROP", "fy": 2019}), ("bad_fy", {"cik": overlap["cik"], "fy": "abc"}), ("neg", {"cik": -5, "fy": 2019}))})

        # ---- legitimate reviewed tasks still work (these DO call the (fake/read-only) backends, exactly once, with exact scope)
        def p_legit_narr():
            o, r = prepare(task({"cik": overlap["cik"]}, fy=overlap["fy"]))
            j = srv.post(tok, "/query/execute", {"source_question": None, "task": task({"cik": overlap["cik"]}, fy=overlap["fy"]), "confirmation_digest": r.json()["confirmation_digest"]}, plan=r.headers["x-plan-id"]).json()
            return {"status": j["status"], "outcome_kind": j.get("outcome_kind"), "route": j["route"], "citations": j["citations"], "accepted_cik": j["accepted_task"]["company"]["cik"]}
        probe("LEGIT reviewed narrative task runs with the exact scope", lambda o: o["status"] == "answered" and o["accepted_cik"] == overlap["cik"], p_legit_narr, zero=False)
        c = srv.counters()
        probes[-1]["scope_exact"] = c["dense"] == [{"cik": overlap["cik"], "fiscal_year": overlap["fy"]}] and c["provider"] == 1 and not c["xbrl"]
        probes[-1]["pass"] = probes[-1]["pass"] and probes[-1]["scope_exact"]

        def p_legit_xbrl():
            tried = []
            for cik in sorted({int(x) for x in cat["coverage"]})[:400]:
                for fy in (2019, 2018):
                    srv.reset()
                    o, r = prepare(task({"cik": cik}, "xbrl", fy=fy))
                    if o["status"] != "ready":
                        continue
                    j = srv.post(tok, "/query/execute", {"source_question": None, "task": task({"cik": cik}, "xbrl", fy=fy), "confirmation_digest": r.json()["confirmation_digest"]}, plan=r.headers["x-plan-id"]).json()
                    tried.append((cik, fy, j["status"]))
                    if j["status"] == "answered":
                        return {"cik": cik, "fy": fy, "status": j["status"], "route": j["route"], "citations": j["citations"], "tried": len(tried)}
                    if len(tried) >= 60:
                        return {"status": "no_fact_found_in_first_60", "tried": len(tried)}
            return {"status": "none", "tried": len(tried)}
        srv.reset()
        out = p_legit_xbrl()
        c = srv.counters()
        probes.append({"probe": "LEGIT exact XBRL fact (real xbrl.duckdb, exact tuple lookup, no dense)", "response": out, "backend_calls": {"dense": len(c["dense"]), "xbrl": len(c["xbrl"]), "provider": c["provider"]},
                       "xbrl_calls": c["xbrl"], "pass": out.get("status") == "answered" and out.get("route") == "structured_xbrl" and not c["dense"] and c["xbrl"] == [{"cik": out["cik"], "fiscal_year": out["fy"], "tag": TAG}]})
        print(f"  {probes[-1]['probe']:58} pass={probes[-1]['pass']} {out}", flush=True)
    finally:
        srv.stop()

    doc = {"task": "4.B7u4a", "generated_by": "scripts/b7u4a_real_authority.py", "provenance": "real workbench_v1 app, real index handle + xbrl.duckdb, fake provider, scoped spy retriever; boundary enforced",
           "dense_only_cik_used": dense_only, "overlap_cik_used": overlap,
           "guard_diff_evaluation": {
               "file": "tests/test_b7u2a_dense_metadata_coverage.py::test_module_is_offline_and_not_imported_by_live_code",
               "original_assertion": "no module in src/{api,generation,retrieval,router} contains 'dense_metadata_coverage' OR 'dense_coverage_inventory'",
               "b7u4_change": "allowed the inventory FILE NAME in app.py and workbench_catalogue.py (the enumerator name stays banned everywhere)",
               "audit_finding": "the change was NARROWER than a removal but BROADER than needed: only app.py names the inventory file; workbench_catalogue.py never did",
               "action": "tightened to app.py only; added tests/test_b7u4a_isolation.py: exact whole-src scan ({'api/app.py'} / empty set) with a negative test showing the scanner can fail, static authority-flow checks and behavioural attacks",
               "what_the_guard_never_proved": "that metadata cannot become authority; that is now covered by behaviour tests and the real-app probes below"},
           "authority_trace": [
               {"stage": "catalogue search / coverage routes", "authority": "none (display only)", "evidence": "handlers reference no engine/plan/backend (AST test); responses are suggestions"},
               {"stage": "displayed suggestions / coverage", "authority": "none", "evidence": "coverage may be absent/unverified/forged-present and the validated task result is unchanged (test_coverage_is_display_only...)"},
               {"stage": "user selection (click / typed CIK)", "authority": "a proposal in the request body only", "evidence": "the body goes through ContractEngine strict parse and identity resolution"},
               {"stage": "ContractEngine.prepare / authorize", "authority": "THE validator: gazetteer CIK membership, exact period/form/tag windows; the only place an AuthorizedQuery is minted", "evidence": "_mint_authorized referenced only in query_contract.py; exactly one .authorize( call, in the execute route"},
               {"stage": "plan / digest / session", "authority": "server-minted, single-use, session-bound", "evidence": "tampered/missing/cross-session/stale -> refused with 0 backend calls"},
               {"stage": "execute_authorized -> filtered backend", "authority": "consumes only the minted object", "evidence": "filters = {cik, fiscal_year} from the object; no catalogue/inventory/coverage text in the function"}],
           "probes": probes, "summary": {"probes": len(probes), "all_pass": all(p["pass"] for p in probes), "failed": [p["probe"] for p in probes if not p["pass"]],
                                         "unauthorized_probe_backend_calls_total": sum(sum(p["backend_calls"].values()) for p in probes if p.get("expected_zero_calls"))}}
    print(json.dumps(doc["summary"], indent=1))
    if args.write:
        OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", OUT.name)
    return 0 if doc["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

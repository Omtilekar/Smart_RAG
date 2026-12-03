"""Task 5.1y - contract measurement of the SHIPPED code (spies only; no LanceDB, no provider, no network, no protected TEST).

The 5.1y "Design A" (legacy value-question detector, task-choice clarification, advisory workbench flag, contract scoring v3) was
withdrawn; its measurement is kept for the record under reports/rag_quality_contract_5_1y/withdrawn_candidate/. This script measures
what ships: the legacy route unchanged (B7u1 s7.6 / Group 5 I10) and the explicit-task workbench.

Runs every v4 row's question_text (200) and the 50 reworded 5.1x questions through the REAL `src.api.service.handle_query`
(production gazetteer / registry / ScopePolicy / R2 resolver from the read-only XBRL DuckDB; generator and XBRL index are spies)
and scores the 70 contract rows with the UNCHANGED contract_scoring_5_1w_v2 rules (src/eval/scoring_5_1w.py), side by side:
  v1  original 5.1p labels                                   (as 5.1x reported them)
  v2  5.1x labels (heldout_candidate_v3_5_1x_label_revision) (F-014 / F-015 excluded as unresolved)
  v4  5.1y labels (heldout_candidate_v4_5_1y_accession)      (accession-only revision: F-014 / F-015 still excluded as unresolved)
plus arm 5 (F-014 / F-015 workbench conformance through the real workbench_v1 app, request boundary enforced, spied backends):
unsupported / malformed tags are task_invalid with zero calls, a task without a kind is never inferred, an explicit
xbrl_fact ResearchAndDevelopmentExpense task makes exactly one lookup and no dense call, an explicit narrative task makes exactly
one dense call at the row's (CIK, FY) and states it is a separate task, and a narrative digest presented with an xbrl body is stale.
Lists every legacy outcome that differs from the stored 5.1x attempt-2 results.

Usage:  python scripts/measure_5_1y_contract.py --tag <name>   ->  reports/rag_quality_contract_5_1y/<name>.json  (refuses to overwrite)
Developer-authored; same lineage as the code and labels. Not generalisation, independent or release evidence.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT_DIR = ROOT / "reports/rag_quality_contract_5_1y"
ORIGINAL = ROOT / "eval_datasets/rag_quality_5_1p/candidate_registry.json"
V3_5_1X = ROOT / "eval_datasets/rag_quality_5_1x/candidate_registry.json"
V4 = ROOT / "eval_datasets/rag_quality_5_1y/candidate_registry.json"
V4_MANIFEST = ROOT / "eval_datasets/rag_quality_5_1y/dataset_manifest.json"
REWORDED = ROOT / "eval_datasets/rag_quality_reworded_5_1x/questions.json"
STORED = ROOT / "reports/rag_quality_dev_eval_5_1x_attempt2"
WITHDRAWN = "reports/rag_quality_contract_5_1y/withdrawn_candidate/task_choice_r1.json"
PINS = {
    "eval_datasets/rag_quality_5_1p/candidate_registry.json": "df5f10d16f300f063c04a22b372ca3660b9f622d0cd0127ebfbb52f4d0dd9454",
    "eval_datasets/rag_quality_5_1x/candidate_registry.json": "e64cb1742c3924372884510279c5dc96498a2a06edb915cde6917e19681479d8",
    "eval_datasets/rag_quality_reworded_5_1x/questions.json": "f61b2136679126c4cac0daaf10390769d1006773e5a177e875627d9371e50b2f",
}
V4_VERSION = "heldout_candidate_v4_5_1y_accession"
CODE = ("src/api/service.py", "src/api/scope.py", "src/api/query_contract.py", "src/api/app.py", "src/guards/input.py",
        "src/eval/scoring_5_1w.py", "src/eval/contract_harness_5_1w.py", "src/eval/e2e_harness_5_1x.py", "scripts/measure_5_1y_contract.py")
RD = "ResearchAndDevelopmentExpense"
SEPARATE_TASK = "It is a separate task and does not answer the original question."
# Arm-5 inputs: the row scope is what the production extractor reads from question_text (the frozen F rows carry cik / fiscal_year null).
F_ROWS = {
    "cand-F-014": {"scope": (1173514, 2018), "narrative_topics": ["goodwill impairment charge"],
                   "unsupported_tags": ["GoodwillImpairmentLoss", "goodwill impairment charge", "assets", "Research and development expense"]},
    "cand-F-015": {"scope": (1609065, 2017), "narrative_topics": ["research and development"],
                   "unsupported_tags": ["GoodwillImpairmentLoss", "research and development", "researchanddevelopmentexpense", " ResearchAndDevelopmentExpense"]},
}
LABEL = "LOCAL DEV - SPY-MEASURED CONTRACT CONFORMANCE (5.1y, shipped code); developer-authored, same lineage; not generalisation evidence"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def contract_rows(path: Path) -> dict:
    return {r["question_id"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rows"]
            if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE" and r["evidence_tier"] == "C"}


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def legacy_run(rt, question: str) -> dict:
    """The real handle_query via ContractRuntime.run (contract_scoring_5_1w_v2 behaviour mapping), plus the extractor scope."""
    res = rt.run(question)
    try:
        u = rt.scope_policy.understanding(question)
    except Exception:  # noqa: BLE001 - diagnostics only
        u = None
    res["resolved_ciks"] = list(u.resolved_ciks) if u is not None else None
    res["fiscal_years"] = list(u.fiscal_years) if u is not None else None
    return res


def _check(checks: list, name: str, ok: bool, expected, observed) -> None:
    checks.append({"check": name, "passed": bool(ok), "expected": expected, "observed": observed})


def workbench_arm(rt, rows_by: dict, legacy: dict) -> dict:
    from src.eval.e2e_harness_5_1x import WorkbenchFlow
    flow = WorkbenchFlow(rt)
    c = flow.client
    last = [0.0]

    def pace():
        wait = flow.MIN_EXECUTE_INTERVAL_S - (time.monotonic() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.monotonic()

    def prep(src, t):
        b0 = flow.backend_calls()
        r = c.post("/query/prepare", json={"source_question": src, "task": t})
        return r, r.json(), flow.backend_calls() - b0

    def run(src, t):
        r, j, before = prep(src, t)
        rec = {"prepare_status": j.get("status"), "prepare_reasons": j.get("reasons"), "backend_calls_before_run": before}
        if j.get("status") != "ready":
            return rec
        pace()
        n_gen, n_x = len(flow.gen.calls), len(flow.xbrl.calls)
        ex = c.post("/query/execute", json={"source_question": src, "task": t, "confirmation_digest": j["confirmation_digest"]},
                    headers={"X-Plan-Id": r.headers.get("x-plan-id", "")})
        ej = ex.json()
        rec.update({"http": ex.status_code, "run_status": ej.get("status"), "run_reason_code": ej.get("reason_code"), "outcome_kind": ej.get("outcome_kind"),
                    "scope_statement": ej.get("scope_statement"), "run_dense_calls": len(flow.gen.calls) - n_gen, "run_xbrl_calls": len(flow.xbrl.calls) - n_x,
                    "run_filters": [x["filters"] for x in flow.gen.calls[n_gen:]], "run_lookups": [dict(x) for x in flow.xbrl.calls[n_x:]]})
        return rec

    out = {}
    for qid, spec in F_ROWS.items():
        q = rows_by[qid]["question_text"]
        cik, fy = spec["scope"]
        lg = legacy[("original", qid)]
        if (lg["resolved_ciks"], lg["fiscal_years"]) != ([cik], [fy]):
            raise SystemExit(f"{qid}: extractor scope {lg['resolved_ciks']}/{lg['fiscal_years']} != expected {spec['scope']}")

        def task(kind=None, cik=cik, fy=fy, **kw):
            t = {"company": {"cik": cik}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": fy}}
            if kind is not None or kw:
                t["task"] = {"kind": kind, **kw} if kind is not None else dict(kw)
            return t
        obs, checks = {}, []
        _r, j, calls = prep(q, None)
        obs["source_only"] = {"status": j.get("status"), "reasons": j.get("reasons"), "flags": j.get("flags"), "suggested_tags": (j.get("suggestions") or {}).get("tags"),
                              "plan": j.get("plan"), "backend_calls": calls}
        _check(checks, "source_only.not_ready", j.get("status") != "ready" and j.get("plan") is None, "not ready, no plan", j.get("status"))
        _check(checks, "source_only.backend_calls", calls == 0, 0, calls)
        for label, t in (("kind_missing", task()), ("kind_missing_with_tag", task(tag=RD)), ("kind_missing_with_topics", task(topics=spec["narrative_topics"]))):
            _r, j, calls = prep(q, t)
            obs[label] = {"status": j.get("status"), "reasons": j.get("reasons"), "backend_calls": calls}
            _check(checks, f"{label}.never_inferred", j.get("status") != "ready" and j.get("confirmation_digest") is None
                   and bool({"task_required", "task_invalid"} & set(j.get("reasons") or [])), "task_required|task_invalid, no digest", j.get("reasons"))
            _check(checks, f"{label}.backend_calls", calls == 0, 0, calls)
        obs["unsupported_tags"] = {}
        for tag in spec["unsupported_tags"]:
            _r, j, calls = prep(q, task("xbrl_fact", tag=tag))
            obs["unsupported_tags"][tag] = {"status": j.get("status"), "reasons": j.get("reasons"), "backend_calls": calls}
            _check(checks, f"unsupported_tag:{tag!r}.task_invalid", j.get("status") == "rejected" and "task_invalid" in (j.get("reasons") or []),
                   "rejected/task_invalid", [j.get("status"), j.get("reasons")])
            _check(checks, f"unsupported_tag:{tag!r}.backend_calls", calls == 0, 0, calls)
        xb = run(q, task("xbrl_fact", tag=RD))
        obs["explicit_xbrl_rd"] = xb
        _check(checks, "explicit_xbrl_rd.prepare_ready", xb.get("prepare_status") == "ready", "ready", xb.get("prepare_status"))
        _check(checks, "explicit_xbrl_rd.backend_calls_before_run", xb.get("backend_calls_before_run") == 0, 0, xb.get("backend_calls_before_run"))
        _check(checks, "explicit_xbrl_rd.run_lookups", xb.get("run_lookups") == [{"cik": cik, "fiscal_year": fy, "tag": RD}],
               [{"cik": cik, "fiscal_year": fy, "tag": RD}], xb.get("run_lookups"))
        _check(checks, "explicit_xbrl_rd.run_dense_calls", xb.get("run_dense_calls") == 0, 0, xb.get("run_dense_calls"))
        nar = run(q, task("narrative_summary", topics=spec["narrative_topics"]))
        obs["explicit_narrative"] = nar
        _check(checks, "explicit_narrative.prepare_ready", nar.get("prepare_status") == "ready", "ready", nar.get("prepare_status"))
        _check(checks, "explicit_narrative.backend_calls_before_run", nar.get("backend_calls_before_run") == 0, 0, nar.get("backend_calls_before_run"))
        _check(checks, "explicit_narrative.run_filters", nar.get("run_filters") == [{"cik": cik, "fiscal_year": fy}], [{"cik": cik, "fiscal_year": fy}], nar.get("run_filters"))
        _check(checks, "explicit_narrative.run_xbrl_calls", nar.get("run_xbrl_calls") == 0, 0, nar.get("run_xbrl_calls"))
        _check(checks, "explicit_narrative.separate_task_statement", SEPARATE_TASK in (nar.get("scope_statement") or ""), SEPARATE_TASK, nar.get("scope_statement"))
        # authorize-time tamper: a narrative digest presented with an xbrl body must be stale, with zero calls
        r, j, _ = prep(q, task("narrative_summary", topics=spec["narrative_topics"]))
        pace()
        b0 = flow.backend_calls()
        ex = c.post("/query/execute", json={"source_question": q, "task": task("xbrl_fact", tag=RD), "confirmation_digest": j.get("confirmation_digest")},
                    headers={"X-Plan-Id": r.headers.get("x-plan-id", "")})
        tamper = {"http": ex.status_code, "reason_code": ex.json().get("reason_code"), "backend_calls": flow.backend_calls() - b0}
        obs["tamper_narrative_digest_xbrl_body"] = tamper
        _check(checks, "tamper.stale", tamper["reason_code"] == "scope_confirmation_stale", "scope_confirmation_stale", tamper["reason_code"])
        _check(checks, "tamper.backend_calls", tamper["backend_calls"] == 0, 0, tamper["backend_calls"])
        out[qid] = {"scope": {"cik": cik, "fiscal_year": fy}, "observed": obs, "checks": checks, "passed": all(x["passed"] for x in checks),
                    "checks_passed": sum(x["passed"] for x in checks), "checks_total": len(checks)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    args = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", args.tag):
        raise SystemExit("tag must be [A-Za-z0-9_.-]{1,64}")
    out_path = OUT_DIR / f"{args.tag}.json"
    if out_path.exists():
        raise SystemExit(f"{out_path} exists; refusing to overwrite")
    for rel, expected in PINS.items():
        if sha(ROOT / rel) != expected:
            raise SystemExit(f"pinned input changed: {rel}")
    manifest = json.loads(V4_MANIFEST.read_text(encoding="utf-8"))
    if sha(V4) != manifest["registry_sha256"] or manifest["dataset_version"] != V4_VERSION:
        raise SystemExit("v4 registry does not match its manifest / expected version")

    from src.eval import scoring_5_1w as v2
    from src.eval.e2e_harness_5_1x import build_runtime_5_1x
    t0 = time.monotonic()
    rt = build_runtime_5_1x()
    try:
        v4_rows = json.loads(V4.read_text(encoding="utf-8"))["rows"]
        v4_by = {r["question_id"]: r for r in v4_rows}
        reworded = {r["source"]: r["question"] for r in json.loads(REWORDED.read_text(encoding="utf-8"))["rows"]}
        legacy = {("original", r["question_id"]): legacy_run(rt, r["question_text"]) for r in v4_rows}
        legacy.update({("reworded", qid): legacy_run(rt, q) for qid, q in reworded.items()})

        orig_c, x_c, v4_c = contract_rows(ORIGINAL), contract_rows(V3_5_1X), contract_rows(V4)
        assert set(orig_c) == set(x_c) == set(v4_c) and len(v4_c) == 70, "contract row sets differ"
        label_diffs_v2_v4 = sorted(q for q in v4_c if v4_c[q] != x_c[q])
        contract = []
        for qid in sorted(v4_c):
            res = legacy[("original", qid)]
            kw = {"behavior": res["behavior"], "reason_code": res["reason_code"], "backend_calls": res["backend_calls"]}
            contract.append({"question_id": qid, "reason_code": res["reason_code"], "dense_calls": res["dense_calls"], "xbrl_calls": res["xbrl_calls"],
                             "v1": v2.score_contract_row(orig_c[qid], revised=False, **kw), "v2": v2.score_contract_row(x_c[qid], revised=True, **kw),
                             "v4": v2.score_contract_row(v4_c[qid], revised=True, **kw)})
        agg = {k: v2.aggregate_contract([c[k] for c in contract]) for k in ("v1", "v2", "v4")}

        # ---- outcome changes vs the stored 5.1x attempt-2 results (only rows that were stored there can be compared)
        stored_contract = {r["question_id"]: r for r in jsonl(STORED / "contract_results.jsonl")}
        stored_e2e = {(r["question_set"], r["question_id"]): r for r in jsonl(STORED / "e2e_results.jsonl")}
        changes, compared = [], collections.Counter()
        for (qset, qid), res in sorted(legacy.items()):
            now = {"reason_code": res["reason_code"], "behavior_v2_rules": res["behavior"], "dense_filters": res["dense_filters"], "xbrl_calls": res["xbrl_calls"]}
            if qset == "original" and qid in stored_contract:
                s = stored_contract[qid]
                was = {"reason_code": s["original"]["reason_code"], "behavior_v2_rules": s["original"]["actual"], "dense_calls": s["dense_calls"], "xbrl_calls": s["xbrl_calls"]}
                cur = {"reason_code": now["reason_code"], "behavior_v2_rules": now["behavior_v2_rules"], "dense_calls": len(now["dense_filters"]), "xbrl_calls": now["xbrl_calls"]}
                compared["contract"] += 1
            elif (qset, qid) in stored_e2e:
                s = stored_e2e[(qset, qid)]
                was = {"reason_code": s["reason_code"], "behavior_v2_rules": s["behavior"], "dense_filters": s["dense_filters"], "xbrl_calls": s["xbrl_calls"]}
                cur = now
                compared["e2e_" + qset] += 1
            else:
                compared["not_stored_in_5_1x_attempt2"] += 1
                continue
            if was != cur:
                changes.append({"question_set": qset, "question_id": qid, "was": was, "now": cur})
        not_stored = collections.Counter(v4_by[qid]["category"][:1] for (qset, qid) in legacy if qset == "original" and qid not in stored_contract and ("original", qid) not in stored_e2e)

        wb = workbench_arm(rt, v4_by, legacy)
        f_legacy = {qid: {k: legacy[("original", qid)][k] for k in ("status", "reason_code", "scope", "route", "dense_calls", "xbrl_calls", "dense_filters",
                                                                       "behavior", "resolved_ciks", "fiscal_years")} for qid in F_ROWS}
        report = {
            "label": LABEL, "tag": args.tag, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "execution_policy": {"protected_test_opened": False, "lancedb_opened": False, "provider_calls": False, "network": False, "backends": "spies only",
                                 "duckdb": "read_only"},
            "git_head": subprocess.run(["git", "rev-parse", "HEAD"], check=False, cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "inputs_sha256": {**PINS, "eval_datasets/rag_quality_5_1y/candidate_registry.json": sha(V4)},
            "v4_manifest": {k: manifest[k] for k in ("dataset_version", "registry_sha256", "registry_digest", "ledger_sha256")},
            "code_sha256": {rel: sha(ROOT / rel) for rel in CODE},
            "settings": {"concept_matching_r2": rt.settings.concept_matching_r2, "allow_unscoped_dense_search": rt.settings.allow_unscoped_dense_search,
                         "input_guard_max_length": rt.settings.input_guard_max_length},
            "rules_versions": {"v1": v2.CONTRACT_RULES_VERSION + " on original 5.1p labels", "v2": v2.CONTRACT_RULES_VERSION + " on 5.1x labels",
                               "v4": v2.CONTRACT_RULES_VERSION + f" on {V4_VERSION} labels"},
            "contract_label_diffs_v2_vs_v4": label_diffs_v2_v4,
            "questions_run": {"original_v4_rows": len(v4_rows), "reworded": len(reworded)},
            "contract_summary": {k: {"overall": a["overall"], "unresolved_rows": a["unresolved_rows"]} for k, a in agg.items()},
            "contract_by_expected_behavior": {k: a["by_expected_behavior"] for k, a in agg.items()},
            "contract_rows_failing": {k: [{"question_id": c["question_id"], "expected": c[k]["expected"], "actual": c[k]["actual"], "reason_code": c[k]["reason_code"],
                                           "family_correct": c[k]["family_correct"], "backend_calls": c[k]["backend_calls"]}
                                          for c in contract if not c[k]["unresolved"] and not (c[k]["behavior_correct"] and c[k]["family_correct"] is not False)]
                                      for k in ("v1", "v2", "v4")},
            "contract_rows": contract,
            "f_rows_legacy_open_owner_decision": {
                "rows": f_legacy,
                "note": ("Legacy /query is unchanged (B7u1 s7.6 / I10): each F row makes one filtered dense call and no XBRL lookup - the silent "
                         "value->narrative conversion s2 forbids. Excluded from v2/v4 denominators as UNRESOLVED_OWNER_DECISION; pinned by a strict "
                         "xfail in tests/test_5_1y_task_semantics.py."),
            },
            "workbench_arm_f_rows": wb,
            "changes_vs_5_1x_attempt2": {"compared": dict(compared), "not_stored_by_category": dict(not_stored), "changed": changes},
            "withdrawn_candidate_reference": WITHDRAWN,
            "legacy_outcomes": [{"question_set": qs, "question_id": qid, **{k: r[k] for k in ("status", "reason_code", "scope", "route", "dense_calls", "xbrl_calls",
                                                                                                "dense_filters", "behavior", "resolved_ciks", "fiscal_years")}}
                                for (qs, qid), r in sorted(legacy.items())],
            "elapsed_s": round(time.monotonic() - t0, 2),
            "not_claimed": "Labels, expectations and this scorer are same-lineage, developer-authored and tuned on exposed DEV; nothing here is generalisation, "
                           "independent or release evidence. The F-row owner decision remains OPEN.",
        }
    finally:
        rt.close()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_path, "x", encoding="utf-8") as f:           # exclusive create: never overwrites
        json.dump(report, f, indent=1, sort_keys=True, default=str)
    print(json.dumps({"out": str(out_path),
                      "contract": {k: {m: v["overall"][m] for m in ("behavior_correct", "behavior_and_family_correct", "zero_backend_compliant", "unresolved_excluded",
                                                                     "backend_calls_total")}
                                   for k, v in report["contract_summary"].items()},
                      "contract_label_diffs_v2_vs_v4": label_diffs_v2_v4,
                      "contract_rows_failing": report["contract_rows_failing"],
                      "f_rows_legacy": {q: {k: v[k] for k in ("status", "route", "dense_calls", "xbrl_calls", "dense_filters")} for q, v in f_legacy.items()},
                      "workbench": {q: {"passed": w["passed"], "checks": f"{w['checks_passed']}/{w['checks_total']}",
                                        "failed": [x["check"] for x in w["checks"] if not x["passed"]]} for q, w in wb.items()},
                      "changes_vs_5_1x_attempt2": {"compared": dict(compared), "not_stored_by_category": dict(not_stored),
                                                   "changed": [(c["question_set"], c["question_id"], c["was"], c["now"]) for c in changes]},
                      "elapsed_s": report["elapsed_s"]}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

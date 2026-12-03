"""Task 5.1x - one bounded, read-only local DEV end-to-end validation with a FRESH run identity.

New authorization id, new receipt store (reports/rag_quality_local_dev_receipts_5_1x), new output directory
(reports/rag_quality_dev_eval_5_1x). Earlier authorizations, receipts and results are protected roots and never written.

Two-step protocol (frozen identity): `--preflight-only` performs the full read-only startup (index + Qwen3 model, pinned MiniLM
cross-encoder, read-only XBRL DuckDB, filing windows, workbench app + catalogue check, audit-hook boundary) and publishes the
claims; `--new-run` repeats the startup and creates the receipt ONLY if its claims equal the latest preflight's claims.
Arms and rules: eval_datasets/rag_quality_5_1x/scoring_rules_5_1x_e2e.md. No provider, network, generation or protected TEST.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eval.benchmark_authorization import canonical_digest
from src.eval.local_run_receipts import Ledger, publish

OUTPUT = ROOT / "reports/rag_quality_dev_eval_5_1x_attempt2"
FAILED_ATTEMPT_1 = ROOT / "reports/rag_quality_dev_eval_5_1x"      # attempt 1 (run 47c36333..., receipt FAILED): preserved, never written
LEDGER = ROOT / "reports/rag_quality_local_dev_receipts_5_1x"
# Attempt 2 under a NEW authorization id. Attempt 1 ("task-5.1x-end-to-end-dev-validation-one-attempt") failed on a harness defect
# (workbench Run rate limit misread as wrong scope); its receipt and outputs are kept as they are.
AUTHORIZATION = "task-5.1x-end-to-end-dev-validation-attempt-2"
LABEL = "LOCAL DEV - AUTOMATED SILVER / DEVELOPER-AUTHORED END-TO-END VALIDATION (5.1x)"
ORIGINAL = ROOT / "eval_datasets/rag_quality_5_1p/candidate_registry.json"
V3 = ROOT / "eval_datasets/rag_quality_5_1x/candidate_registry.json"
REWORDED = ROOT / "eval_datasets/rag_quality_reworded_5_1x/questions.json"
PINS = {
    "eval_datasets/rag_quality_5_1p/candidate_registry.json": "df5f10d16f300f063c04a22b372ca3660b9f622d0cd0127ebfbb52f4d0dd9454",
    "eval_datasets/rag_quality_5_1w/candidate_registry.json": "ba3d28dd5f0e35203403645f3610ae1633c54e429b2a4a66adca6502e8e2610b",
    "eval_datasets/rag_quality_5_1x/candidate_registry.json": "e64cb1742c3924372884510279c5dc96498a2a06edb915cde6917e19681479d8",
    "eval_datasets/rag_quality_reworded_5_1x/questions.json": "f61b2136679126c4cac0daaf10390769d1006773e5a177e875627d9371e50b2f",
}
BEHAVIOUR_FILES = ("configs/group3_entity_catalogue_v1.json", "configs/group3_dense_coverage_inventory_v1.json",
                   "configs/phase_4_4_full_corpus_vector_index.json", "eval_datasets/rag_quality_5_1x/scoring_rules_5_1x_e2e.md")
SYSTEMS = ("baseline_dense", "adopted_bm25_clean", "dense_clean", "hybrid_clean", "rerank_hybrid_clean")
DEFAULT_SYSTEM = "adopted_bm25_clean"
PRODUCTION_K = 5          # src.generation.minimal.RETRIEVAL_K: what the generator actually receives
EMPLOYEE_TOPIC = "number of employees"
CONFIRMATION = {          # name exactly as written in the original question, topic a user would type (fixed before the run)
    "cand-B-001": ("Federal Home Loan Bank of Boston", "liability for consolidated obligations"),
    "cand-B-010": ("US Energy Corp", "royalty payments received"),
    "cand-B-002": ("Papa John's", "foreign trademark registrations"),
    "cand-B-003": ("Kimberly-Clark", "manufacturing facilities"),
    "cand-B-004": ("Interpublic", "net revenue from acquisitions"),
    "cand-B-005": ("ProPhase Labs", "advertising claims substantiation"),
    "cand-B-006": ("Syndax", "entinostat clinical safety profile"),
    "cand-B-007": ("Overstock", "tZERO remaining businesses"),
    "cand-B-008": ("eHealth", "relationships with major carriers"),
    "cand-B-009": ("Sonoco", "acquisition impairment risk"),
    "cand-B-011": ("Hines Global REIT", "LIBOR cessation"),
    "cand-B-012": ("Western Gas Equity Partners", "WES Series A Preferred unit distributions"),
}
CATALOGUE_CANARY = ("KIMBERLY CLARK CORP", 55785)
def implementation_hashes() -> dict:
    """Every Python source module (src/**) plus this script: the run identity covers all code the process can load from the repo."""
    files = sorted(p for p in (ROOT / "src").rglob("*.py") if "__pycache__" not in p.parts) + [ROOT / "scripts/run_5_1x_local_dev.py"]
    return {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in files}
BOUNDS = {"max_questions": 220, "max_backend_calls": 800, "max_per_question_seconds": 120, "max_total_seconds": 7200,
          "max_retries_per_question": 0, "max_concurrency": 1}


class RunError(RuntimeError):
    pass


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def narrative_rows(path: Path) -> dict:
    return {r["question_id"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rows"]
            if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE" and r["expected_behavior"] == "ANSWER_NARRATIVE"}


def contract_rows(path: Path) -> dict:
    return {r["question_id"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rows"]
            if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE" and r["evidence_tier"] == "C"}


def pct(v):
    import numpy as np
    return {"n": len(v), "p50_s": float(np.percentile(v, 50)), "p95_s": float(np.percentile(v, 95)), "max_s": float(max(v))} if v else {"n": 0}


def preflight():
    for rel, expected in PINS.items():
        if sha(ROOT / rel) != expected:
            raise RunError(f"pinned input changed: {rel}")
    from src.config import get_settings
    from src.eval.e2e_harness_5_1x import RetrievalVariants, WorkbenchFlow, build_runtime_5_1x
    from src.eval.local_session_5_1w import open_read_only_session
    from src.rerank.cross_encoder import CROSS_ENCODER_MINILM_L6, load_model
    from src.retrieval.scoped_lexical import load_registrant_names
    from src.storage import get_storage
    names = load_registrant_names(get_storage().xbrl_db)
    REGISTRANT_NAMES.update(names)
    runtime = build_runtime_5_1x()
    workbench = WorkbenchFlow(runtime)
    canary = workbench.client.get("/workbench/catalogue/search", params={"q": CATALOGUE_CANARY[0]}).json()
    if CATALOGUE_CANARY[1] not in [c["cik"] for c in canary.get("candidates", [])]:
        raise RunError("workbench catalogue did not load (canary registrant not offered)")
    session = open_read_only_session(ROOT, extra_protected=[FAILED_ATTEMPT_1, ROOT / "reports/rag_quality_dev_eval_5_1w",
                                                          ROOT / "reports/rag_quality_local_dev_receipts_5_1w"])
    reranker = load_model(CROSS_ENCODER_MINILM_L6, device="cuda")
    variants = RetrievalVariants(session, lambda cik: names.get(cik, ()), reranker)
    session.encode("Synthetic startup check")
    s = get_settings()
    if s.filtered_ranking != "bm25_clean":
        raise RunError("FILTERED_RANKING is not the adopted default (bm25_clean); the e2e arm would not measure production")
    xbrl = get_storage().xbrl_db
    claims = {"authorization_id": AUTHORIZATION, "label": LABEL, "bounds": BOUNDS,
              "execution_policy": {"protected_test_authorized": False, "provider_calls_authorized": False, "network": False, "generation": False},
              "inputs_sha256": dict(PINS), "behaviour_files_sha256": {rel: sha(ROOT / rel) for rel in BEHAVIOUR_FILES},
              "xbrl_duckdb_metadata": {"size": xbrl.stat().st_size, "mtime_ns": xbrl.stat().st_mtime_ns},
              "settings": {"filtered_ranking": s.filtered_ranking, "concept_matching_r2": s.concept_matching_r2,
                           "allow_unscoped_dense_search": s.allow_unscoped_dense_search, "input_guard_max_length": s.input_guard_max_length,
                           "dense_retriever_mode": s.dense_retriever_mode},
              "implementation_sha256": implementation_hashes(),
              "index_identity": session.contract.index_identity_hash, "index_row_count": session.row_count,
              "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "working_tree_note": "uncommitted working tree; implementation identified by the file hashes above"}
    return session, variants, runtime, workbench, claims


def confirmation_input(qid, qset, question, understanding, cik):
    """(search text, topic) a user would type; fixed rules, no access to gold evidence."""
    topic = EMPLOYEE_TOPIC if "employ" in question.lower() or any(w in question.lower() for w in ("headcount", "workforce", "staff", "personnel", "people")) \
        else (CONFIRMATION.get(qid, (None, None))[1])
    if understanding.company_mentions:
        return understanding.company_mentions[0].name, topic          # the name the legacy route already recognised
    if qset == "original" and qid in CONFIRMATION:
        return CONFIRMATION[qid][0], topic
    for name in REGISTRANT_NAMES.get(cik, ()):                         # reworded set: the official name as written in the question
        if name.casefold() in question.casefold():
            return name, topic
    return None, None


REGISTRANT_NAMES: dict = {}


def run(session, variants, runtime, workbench) -> dict:
    from src.eval import retrieval_runner as v1
    from src.eval import scoring_5_1w as v2
    started = time.monotonic()
    orig5p, v3 = narrative_rows(ORIGINAL), narrative_rows(V3)
    reworded = {r["source"]: r["question"] for r in json.loads(REWORDED.read_text(encoding="utf-8"))["rows"]}
    if set(orig5p) != set(v3) or set(reworded) != set(v3) or 2 * len(v3) + len(contract_rows(V3)) > BOUNDS["max_questions"]:
        raise RunError("question sets differ or exceed the question bound")
    pats = {q: v2.question_pattern(v3[q]) for q in v3}
    state = {"calls": 0}
    lat = collections.defaultdict(list)
    failures = []
    retrieval, e2e, confirm = [], [], []

    def add_calls(n):
        state["calls"] += n                                    # every backend call, from every arm, counts against the bound
        if state["calls"] > BOUNDS["max_backend_calls"]:
            raise RunError("backend-call bound exceeded")
        if time.monotonic() - started > BOUNDS["max_total_seconds"]:
            raise RunError("total time bound exceeded")

    def charge():
        add_calls(1)                                           # counted before the call: failed calls count too

    def scope_ok(res, cik, fy):
        if any(r.cik != cik or r.fiscal_year != fy for r in res):
            raise RunError("scope filter not preserved")

    def retrieve(label, system, question, cik, fy, qid, qset):
        charge()
        t = time.perf_counter()
        try:
            res = variants.run(system, question, cik=cik, fiscal_year=fy)
        except Exception as exc:  # noqa: BLE001 - one failed call never drops the question from other systems or arms
            failures.append({"question_id": qid, "question_set": qset, "where": label, "error": f"{type(exc).__name__}: {exc}"[:300]})
            return None
        lat[label].append(time.perf_counter() - t)
        scope_ok(res, cik, fy)
        return res

    def unscored(reason):
        return {"status": "SCORED", "gold_units": 1, "first_ranks": [None], "recall@5": 0.0, "recall@10": 0.0,
                "full_coverage@5": False, "full_coverage@10": False, "rr": 0.0, "error": reason}

    for qid in sorted(v3):
        row, cik, fy = v3[qid], v3[qid]["cik"], v3[qid]["fiscal_year"]
        for qset, question in (("original", row["question_text"]), ("reworded", reworded[qid])):
            t0 = time.monotonic()
            rec = {"question_id": qid, "question_set": qset, "pattern": pats[qid], "question_text_logged": False, "systems": {}}
            for system in SYSTEMS:
                res = retrieve(f"{qset}:{system}", system, question, cik, fy, qid, qset)
                s = {"v3_v2": v2.score_passage_v2(row, res) if res is not None else unscored("call_failed"),
                     "ranked": [r.chunk_uid for r in res] if res is not None else None}
                if qset == "original":
                    s["original_v1"] = v1.score_question(orig5p[qid], res)["passage"] if res is not None else unscored("call_failed")
                rec["systems"][system] = s
            retrieval.append(rec)
            # legacy /query end to end (real handle_query, spies), then the production ranking with the PATH's filter at k=5 and 10
            t = time.perf_counter()
            path = runtime.run(question)
            lat[f"{qset}:legacy_path"].append(time.perf_counter() - t)
            add_calls(path["backend_calls"])
            u = runtime.scope_policy.understanding(question)
            gold = {"cik": cik, "fiscal_year": fy}
            er = {"question_id": qid, "question_set": qset, "pattern": pats[qid], "behavior": path["behavior"], "reason_code": path["reason_code"],
                  "dense_filters": path["dense_filters"], "xbrl_calls": path["xbrl_calls"], "resolved_ciks": list(u.resolved_ciks),
                  "fiscal_years": list(u.fiscal_years), "company_correct": list(u.resolved_ciks) == [cik], "fiscal_year_correct": list(u.fiscal_years) == [fy],
                  "reaches_gold_scope": path["dense_filters"] == [gold]}
            if path["dense_filters"] and path["dense_filters"] != [gold]:
                raise RunError(f"WRONG SCOPE on the legacy path for {qid}/{qset}: {path['dense_filters']}")
            if path["xbrl_calls"]:
                er["xbrl_lookup_on_narrative_question"] = True
            if er["reaches_gold_scope"]:
                res = retrieve(f"{qset}:e2e_retrieval", DEFAULT_SYSTEM, question, cik, fy, qid, qset)
                er["passage_v3_v2"] = v2.score_passage_v2(row, res) if res is not None else unscored("call_failed")
            e2e.append(er)
            # explicit-confirmation workflow: every question the legacy route does not send to the gold scope. The user searches the
            # catalogue for the company (as written), picks it, types the explicit fiscal year and a topic, previews, then runs.
            if not er["reaches_gold_scope"]:
                name, topic = confirmation_input(qid, qset, question, u, cik)
                if name is not None:
                    before = workbench.backend_calls()
                    c = workbench.confirm_and_run(search=name, gold_cik=cik, fiscal_year=fy, topic=topic, source_question=question)
                    add_calls(workbench.backend_calls() - before)
                    if c.get("backend_before_run", 0):
                        raise RunError(f"backend call before Run in the confirmation workflow for {qid}/{qset}")
                    c.update({"question_id": qid, "question_set": qset, "legacy_reason": path["reason_code"], "search": name, "topic": topic,
                              "user_choice_required": c.get("candidate_count", 0) > 1})
                    if c.get("reaches_gold_scope"):
                        res = retrieve(f"{qset}:confirmation_retrieval", DEFAULT_SYSTEM, c["run_calls"][0]["question"], cik, fy, qid, qset)
                        c["passage_v3_v2"] = v2.score_passage_v2(row, res) if res is not None else unscored("call_failed")
                    elif c.get("wrong_scope"):
                        raise RunError(f"WRONG SCOPE in the confirmation workflow for {qid}/{qset}: {c.get('run_calls')}")
                    elif str(c.get("status", "")).startswith("execute_http_") or (c.get("status") == "executed" and not c.get("run_calls")):
                        failures.append({"question_id": qid, "question_set": qset, "where": "confirmation_execute", "error": c.get("status")})
                    c["run_calls"] = len(c.get("run_calls", []))
                else:
                    c = {"question_id": qid, "question_set": qset, "legacy_reason": path["reason_code"], "status": "no_confirmation_input_defined"}
                confirm.append(c)
            if time.monotonic() - t0 > BOUNDS["max_per_question_seconds"]:
                raise RunError("per-question time bound exceeded")

    contract_out = []
    orig_c, v3_c = contract_rows(ORIGINAL), contract_rows(V3)
    for qid in sorted(v3_c):
        t = time.perf_counter()
        res = runtime.run(v3_c[qid]["question_text"])
        lat["contract"].append(time.perf_counter() - t)
        add_calls(res["backend_calls"])
        contract_out.append({"question_id": qid, "dense_calls": res["dense_calls"], "xbrl_calls": res["xbrl_calls"],
                             "original": v2.score_contract_row(orig_c[qid], behavior=res["behavior"], reason_code=res["reason_code"], backend_calls=res["backend_calls"], revised=False),
                             "revised": v2.score_contract_row(v3_c[qid], behavior=res["behavior"], reason_code=res["reason_code"], backend_calls=res["backend_calls"], revised=True)})
        if time.monotonic() - started > BOUNDS["max_total_seconds"]:
            raise RunError("total time bound exceeded")

    def retrieval_summary(qset):
        out = {}
        for system in SYSTEMS:
            rows = [r for r in retrieval if r["question_set"] == qset]
            out[system] = {"errors": sum("error" in r["systems"][system]["v3_v2"] for r in rows),
                           "v3_labels_v2_rules": v2.aggregate_passage([{"question_id": r["question_id"], "passage": r["systems"][system]["v3_v2"]} for r in rows], pats)}
            if qset == "original":
                out[system]["original_labels_v1_rules"] = v2.aggregate_passage(
                    [{"question_id": r["question_id"], "passage": r["systems"][system]["original_v1"]} for r in rows], pats)
        return out

    def e2e_summary(qset):
        rows = [e for e in e2e if e["question_set"] == qset]
        reached = [e for e in rows if e["reaches_gold_scope"]]

        def m(items, n):
            if not n:
                return {"denominator": 0}
            return {"denominator": n, "k_production": PRODUCTION_K,
                    "recall@5": sum(e["passage_v3_v2"]["recall@5"] for e in items) / n, "recall@10": sum(e["passage_v3_v2"]["recall@10"] for e in items) / n,
                    "mrr@10": sum(e["passage_v3_v2"]["rr"] for e in items) / n,
                    "mrr@5": sum((1.0 / r) if (r := min([x for x in e["passage_v3_v2"]["first_ranks"] if x], default=None)) and r <= 5 else 0.0
                                 for e in items) / n}
        by = collections.defaultdict(list)
        for e in rows:
            by[e["pattern"]].append(e)
        return {"n": len(rows), "reaches_gold_scope": len(reached), "wrong_scope": 0,
                "company_correct": sum(e["company_correct"] for e in rows), "fiscal_year_correct": sum(e["fiscal_year_correct"] for e in rows),
                "xbrl_lookups": sum(1 for e in rows if e.get("xbrl_lookup_on_narrative_question")),
                "not_reached_outcomes": dict(collections.Counter(f"{e['behavior']}|{e['reason_code']}" for e in rows if not e["reaches_gold_scope"]).most_common()),
                "retrieval_over_reached": m(reached, len(reached)), "retrieval_over_all": m(reached, len(rows)),
                "by_pattern": {p: {"n": len(v), "reaches_gold_scope": sum(e["reaches_gold_scope"] for e in v),
                                   "recall@5_over_all": (sum(e["passage_v3_v2"]["recall@5"] for e in v if e["reaches_gold_scope"]) / len(v))} for p, v in sorted(by.items())}}

    ran = [c for c in confirm if c.get("status") not in ("no_confirmation_input_defined",)]
    return {"retrieval": retrieval, "e2e": e2e, "confirmation": confirm, "contract": contract_out, "failures": failures,
            "summary": {"retrieval_original": retrieval_summary("original"), "retrieval_reworded": retrieval_summary("reworded"),
                        "e2e_original": e2e_summary("original"), "e2e_reworded": e2e_summary("reworded"),
                        "confirmation": {"unresolved_company_questions": len(confirm), "with_confirmation_input": len(ran),
                                         "gold_offered": sum(bool(c.get("gold_offered")) for c in ran),
                                         "unique_candidate": sum(bool(c.get("gold_offered")) and c.get("candidate_count") == 1 for c in ran),
                                         "user_choice_required": sum(bool(c.get("user_choice_required")) for c in ran),
                                         "backend_before_run_total": sum(c.get("backend_before_run", 0) for c in ran),
                                         "reaches_gold_scope_unique_candidate": sum(bool(c.get("reaches_gold_scope")) and not c.get("user_choice_required") for c in ran),
                                         "reaches_gold_scope_oracle_choice": sum(bool(c.get("reaches_gold_scope")) and bool(c.get("user_choice_required")) for c in ran),
                                         "by_set": {qs: sum(c.get("question_set") == qs for c in ran) for qs in ("original", "reworded")},
                                         "recall@5_over_rows": (sum(c["passage_v3_v2"]["recall@5"] for c in ran if "passage_v3_v2" in c) / len(ran)) if ran else None,
                                         "recall@10_over_rows": (sum(c["passage_v3_v2"]["recall@10"] for c in ran if "passage_v3_v2" in c) / len(ran)) if ran else None},
                        "contract": {"original_labels": v2.aggregate_contract([c["original"] for c in contract_out]),
                                     "revised_v3_labels": v2.aggregate_contract([c["revised"] for c in contract_out])},
                        "backend_calls_total": state["calls"], "failures": len(failures), "latency": {k: pct(v) for k, v in sorted(lat.items())},
                        "provider_calls": 0, "protected_test_opened": False, "elapsed_s": round(time.monotonic() - started, 1)}}


def jsonl(rows):
    return "".join(json.dumps(r, sort_keys=True, ensure_ascii=False, default=str) + "\n" for r in rows)


def latest_preflight_claims():
    files = sorted(OUTPUT.glob("preflight_*.json"))
    if not files:
        raise RunError("no preflight on record: run --preflight-only first")
    return json.loads(files[-1].read_text(encoding="utf-8"))["claims"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=LABEL)
    ap.add_argument("--acknowledge-local-dev-silver-evaluation", action="store_true")
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--new-run", action="store_true")
    a = ap.parse_args(argv)
    if not a.acknowledge_local_dev_silver_evaluation or a.preflight_only == a.new_run:
        ap.error("acknowledgment and exactly one of --preflight-only/--new-run required")
    OUTPUT.mkdir(exist_ok=True)
    session, variants, runtime, workbench, claims = preflight()
    from src.eval.local_session_5_1w import store_inventory
    meta = {"python": platform.python_version(), "platform": platform.platform(), "claims_sha256": canonical_digest(claims)}
    if a.preflight_only:
        publish(OUTPUT / f"preflight_{int(time.time())}.json", {"claims": claims, **meta})
        runtime.close()
        print("PREFLIGHT_PASSED; no receipt created; no question executed")
        return 0
    expected = latest_preflight_claims()
    for name in ("retrieval_results.jsonl", "e2e_results.jsonl", "run_manifest.json", "execution_outcome.json"):
        if (OUTPUT / name).exists():
            raise RunError("existing run output; no retry")
    prior = {p: sha(ROOT / p) for p in ("reports/rag_quality_baseline_5_1v/run_manifest.json", "reports/rag_quality_dev_eval_5_1w/run_manifest.json",
                                        "reports/rag_quality_dev_eval_5_1x/execution_outcome.json")}
    with Ledger(LEDGER) as ledger:
        run_id = ledger.create(authorization_id=AUTHORIZATION, claims=claims, expected_claims=expected, acknowledgment=True)
        ledger.transition(run_id, "RUNNING")
        publish(OUTPUT / "run_start.json", {"run_id": run_id, "authorization_id": AUTHORIZATION, "receipt_store": str(LEDGER), "claims": claims, **meta})
        publish(OUTPUT / "run_store_inventory_before.json", session.inventory_before)
        state, error = "FAILED", None
        try:
            result = run(session, variants, runtime, workbench)
            for name, key in (("retrieval_results.jsonl", "retrieval"), ("e2e_results.jsonl", "e2e"), ("confirmation_results.jsonl", "confirmation"),
                              ("contract_results.jsonl", "contract")):
                (OUTPUT / name).write_text(jsonl(result[key]), encoding="utf-8")
            after = store_inventory(ROOT)
            publish(OUTPUT / "run_store_inventory_after.json", after)
            manifest = {"run_id": run_id, "authorization_id": AUTHORIZATION, "evaluation_label": LABEL, "claims": claims, **meta,
                        "summary": result["summary"], "failures": result["failures"], "store_inventory_unchanged": after == session.inventory_before,
                        "prior_run_manifests_unchanged": all(sha(ROOT / p) == h for p, h in prior.items()),
                        "outputs_sha256": {n: sha(OUTPUT / n) for n in ("retrieval_results.jsonl", "e2e_results.jsonl", "confirmation_results.jsonl", "contract_results.jsonl")}}
            publish(OUTPUT / "run_manifest.json", manifest)
            if not (manifest["store_inventory_unchanged"] and manifest["prior_run_manifests_unchanged"]):
                raise RunError("store or prior-run evidence changed")
            if result["failures"]:
                raise RunError(f"{len(result['failures'])} recorded call failure(s); outputs published, receipt FAILED")
            state = "COMPLETED"
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        finally:
            ledger.transition(run_id, state)
            runtime.close()
            publish(OUTPUT / "execution_outcome.json", {"run_id": run_id, "receipt_state": state, "error": error})
    print(json.dumps({"run_id": run_id, "state": state, "error": error}))
    return 0 if state == "COMPLETED" else 2


if __name__ == "__main__":
    raise SystemExit(main())

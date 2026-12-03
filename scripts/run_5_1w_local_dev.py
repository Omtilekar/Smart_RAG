"""Task 5.1w - one bounded, read-only local DEV evaluation with a FRESH run identity.

Never reuses the consumed 5.1v authorization or its receipt store: receipts go to a new store
(reports/rag_quality_local_dev_receipts_5_1w) under a new authorization id. Startup (read-only index + model,
read-only XBRL DuckDB, audit-hook boundary) completes before the receipt is created.

Arms (DEV rows only; frozen 5.1p registry and revised 5.1w registry, both hash-pinned):
  retrieval : 50 narrative rows, gold CIK/FY filters supplied (as in 5.1v); for each row the BASELINE dense
              retriever and the ADOPTED production ranking (src.retrieval.scoped_lexical.InFilterLexicalRetriever),
              scored with the frozen v1 rules on ORIGINAL labels and with v2 rules on REVISED labels.
  contract  : 70 contract rows through the real `handle_query` with backend spies (src.eval.contract_harness_5_1w),
              scored on original labels (all rows) and revised labels (unresolved rows excluded and reported).
  reach     : for the 50 narrative rows, whether the real legacy path would reach scoped retrieval at all.
No provider, no network, no protected TEST, no writes under protected roots.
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

OUTPUT = ROOT / "reports/rag_quality_dev_eval_5_1w"
LEDGER = ROOT / "reports/rag_quality_local_dev_receipts_5_1w"
AUTHORIZATION = "task-5.1w-revised-labels-guard-retrieval-dev-eval-one-attempt"
LABEL = "LOCAL DEV - AUTOMATED SILVER / CONTRACT EVALUATION (5.1w)"
ORIGINAL = ROOT / "eval_datasets/rag_quality_5_1p/candidate_registry.json"
REVISED_DIR = ROOT / "eval_datasets/rag_quality_5_1w"
PINS = {
    "eval_datasets/rag_quality_5_1p/candidate_registry.json": "df5f10d16f300f063c04a22b372ca3660b9f622d0cd0127ebfbb52f4d0dd9454",
    "eval_datasets/rag_quality_5_1w/candidate_registry.json": "ba3d28dd5f0e35203403645f3610ae1633c54e429b2a4a66adca6502e8e2610b",
    "eval_datasets/rag_quality_5_1w/label_change_ledger.json": "c57cecdd080631baf65a9170f92dc6398c5313aeb99d8e37d09c0d056eb97c74",
    "reports/rag_quality_baseline_5_1v/run_manifest.json": None,   # recorded, must stay unchanged during the run
}
IMPLEMENTATION = ("src/guards/input.py", "src/api/scope.py", "src/api/calculation_intent.py", "src/api/service.py",
                  "src/api/query_contract.py", "src/retrieval/query_scope.py", "src/retrieval/lexical.py",
                  "src/retrieval/scoped_lexical.py", "src/retrieval/production.py", "src/eval/scoring_5_1w.py",
                  "src/eval/contract_harness_5_1w.py", "src/eval/local_session_5_1w.py", "src/eval/retrieval_runner.py",
                  "scripts/run_5_1w_local_dev.py", "eval_datasets/rag_quality_5_1w/scoring_rules_5_1w_v2.md")
BOUNDS = {"max_questions": 120, "max_retrieval_backend_calls": 100, "max_per_question_seconds": 120, "max_total_seconds": 7200,
          "max_retries_per_question": 0, "max_concurrency": 1}


class RunError(RuntimeError):
    pass


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def eligible(path: Path) -> list[dict]:
    return [r for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE"]


def pct(values):
    import numpy as np
    return {"n": len(values), "p50_s": float(np.percentile(values, 50)), "p95_s": float(np.percentile(values, 95)),
            "max_s": float(max(values))} if values else {"n": 0}


def preflight():
    for rel, expected in PINS.items():
        if expected is not None and sha(ROOT / rel) != expected:
            raise RunError(f"pinned input changed: {rel}")
    from src.eval.contract_harness_5_1w import build_contract_runtime
    from src.eval.local_session_5_1w import open_read_only_session
    from src.retrieval.scoped_lexical import InFilterLexicalRetriever, load_registrant_names
    from src.storage import get_storage
    names = load_registrant_names(get_storage().xbrl_db)
    runtime = build_contract_runtime()                      # read-only DuckDB, before the boundary blocks nothing it needs
    session = open_read_only_session(ROOT)                  # installs the audit-hook boundary, opens index + model read-only
    adopted = InFilterLexicalRetriever(session.retriever, names_for_cik=lambda cik: names.get(cik, ()))
    session.encode("Synthetic startup check")                # model fully loaded before any receipt exists
    claims = {"authorization_id": AUTHORIZATION, "label": LABEL, "bounds": BOUNDS,
              "execution_policy": {"protected_test_authorized": False, "provider_calls_authorized": False, "network": False},
              "inputs_sha256": {rel: sha(ROOT / rel) for rel in PINS},
              "implementation_sha256": {rel: sha(ROOT / rel) for rel in IMPLEMENTATION},
              "index_identity": session.contract.index_identity_hash, "index_row_count": session.row_count,
              "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "working_tree_note": "uncommitted working tree; implementation identified by the file hashes above"}
    return session, adopted, runtime, claims


def run(session, adopted, runtime, claims) -> dict:
    from src.eval import retrieval_runner as v1
    from src.eval import scoring_5_1w as v2
    started = time.monotonic()
    original = {r["question_id"]: r for r in eligible(ORIGINAL)}
    revised = {r["question_id"]: r for r in eligible(REVISED_DIR / "candidate_registry.json")}
    if set(original) != set(revised) or len(original) > BOUNDS["max_questions"]:
        raise RunError("row set mismatch or bound exceeded")
    backend_calls, retrieval_rows, contract_rows, failures = 0, [], [], []
    lat = collections.defaultdict(list)
    for qid in sorted(original):
        row_o, row_r = original[qid], revised[qid]
        t_row = time.monotonic()
        try:
            if row_o["expected_behavior"] == "ANSWER_NARRATIVE":
                rec = {"question_id": qid, "pattern": v2.question_pattern(row_r), "filter": {"cik": row_o["cik"], "fiscal_year": row_o["fiscal_year"]},
                       "evaluation_label": LABEL, "question_text_logged": False, "systems": {}}
                for system, retriever in (("baseline_dense", session.retriever), ("adopted_bm25_clean", adopted)):
                    if backend_calls >= BOUNDS["max_retrieval_backend_calls"]:
                        raise RunError("retrieval backend-call bound reached")
                    t = time.perf_counter()
                    res = retriever.retrieve(row_o["question_text"], k=10, cik=row_o["cik"], fiscal_year=row_o["fiscal_year"])
                    lat[system].append(time.perf_counter() - t)
                    backend_calls += 1
                    if any(r.cik != row_o["cik"] or r.fiscal_year != row_o["fiscal_year"] for r in res):
                        raise RunError("scope filter not preserved")
                    s1, s2 = v1.score_question(row_o, res), v2.score_passage_v2(row_r, res)
                    rec["systems"][system] = {"ranked": [{"rank": r.rank, "chunk_uid": r.chunk_uid, "document_id": r.document_id,
                                                          "char_start": r.char_start, "char_end": r.char_end} for r in res],
                                              "original_v1": s1["passage"], "revised_v2": s2, "latency_s": lat[system][-1]}
                reach = runtime.run(row_o["question_text"])
                rec["end_to_end_legacy_path"] = {"behavior": reach["behavior"], "reason_code": reach["reason_code"],
                                                 "reaches_scoped_retrieval": reach["dense_filters"] == [rec["filter"]]}
                retrieval_rows.append(rec)
            elif row_o["evidence_tier"] == "C":
                t = time.perf_counter()
                res = runtime.run(row_o["question_text"])
                lat["contract"].append(time.perf_counter() - t)
                so = v2.score_contract_row(row_o, behavior=res["behavior"], reason_code=res["reason_code"], backend_calls=res["backend_calls"], revised=False)
                sr = v2.score_contract_row(row_r, behavior=res["behavior"], reason_code=res["reason_code"], backend_calls=res["backend_calls"], revised=True)
                contract_rows.append({"question_id": qid, "evaluation_label": LABEL, "question_text_logged": False,
                                      "dense_calls": res["dense_calls"], "xbrl_calls": res["xbrl_calls"], "scope": res["scope"],
                                      "original": so, "revised": sr})
        except RunError:
            raise
        except Exception as exc:  # noqa: BLE001 - recorded per question, never retried
            failures.append({"question_id": qid, "error": type(exc).__name__})
        if time.monotonic() - t_row > BOUNDS["max_per_question_seconds"]:
            raise RunError("per-question time bound exceeded")
        if time.monotonic() - started > BOUNDS["max_total_seconds"]:
            raise RunError("total time bound exceeded")

    pats = {r["question_id"]: r["pattern"] for r in retrieval_rows}
    retrieval_summary = {}
    for system in ("baseline_dense", "adopted_bm25_clean"):
        for label, key in (("original_labels_v1_rules", "original_v1"), ("revised_labels_v2_rules", "revised_v2")):
            items = [{"question_id": r["question_id"], "passage": r["systems"][system][key]} for r in retrieval_rows]
            retrieval_summary.setdefault(system, {})[label] = v2.aggregate_passage(items, pats)
    reach = collections.Counter((r["end_to_end_legacy_path"]["behavior"], r["end_to_end_legacy_path"]["reason_code"]) for r in retrieval_rows)
    contract_summary = {"original_labels": v2.aggregate_contract([c["original"] for c in contract_rows]),
                        "revised_labels": v2.aggregate_contract([c["revised"] for c in contract_rows])}
    return {"retrieval_rows": retrieval_rows, "contract_rows": contract_rows, "failures": failures,
            "summary": {"retrieval": retrieval_summary, "contract": contract_summary,
                        "narrative_end_to_end_reach": {"reaches_scoped_retrieval": sum(r["end_to_end_legacy_path"]["reaches_scoped_retrieval"] for r in retrieval_rows),
                                                       "n": len(retrieval_rows), "outcomes": {f"{b}|{c}": n for (b, c), n in reach.most_common()}},
                        "retrieval_backend_calls": backend_calls,
                        "contract_spied_backend_calls": sum(c["dense_calls"] + c["xbrl_calls"] for c in contract_rows),
                        "latency": {k: pct(v) for k, v in lat.items()}, "failures": len(failures),
                        "provider_calls": 0, "protected_test_opened": False, "elapsed_s": round(time.monotonic() - started, 2)}}


def jsonl(rows) -> str:
    return "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=LABEL)
    ap.add_argument("--acknowledge-local-dev-silver-evaluation", action="store_true")
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--new-run", action="store_true")
    a = ap.parse_args(argv)
    if not a.acknowledge_local_dev_silver_evaluation or a.preflight_only == a.new_run:
        ap.error("acknowledgment and exactly one of --preflight-only/--new-run required")
    OUTPUT.mkdir(exist_ok=True)
    session, adopted, runtime, claims = preflight()
    from src.eval.local_session_5_1w import store_inventory
    meta = {"python": platform.python_version(), "platform": platform.platform(), "claims_sha256": canonical_digest(claims)}
    if a.preflight_only:
        publish(OUTPUT / f"preflight_{int(time.time())}.json", {"claims": claims, **meta})
        print("PREFLIGHT_PASSED; no receipt created; no question executed")
        return 0
    for name in ("retrieval_results.jsonl", "contract_results.jsonl", "run_manifest.json", "execution_outcome.json"):
        if (OUTPUT / name).exists():
            raise RunError("existing run output; no retry")
    v51v_manifest = sha(ROOT / "reports/rag_quality_baseline_5_1v/run_manifest.json")
    with Ledger(LEDGER) as ledger:
        run_id = ledger.create(authorization_id=AUTHORIZATION, claims=claims, expected_claims=claims, acknowledgment=True)
        ledger.transition(run_id, "RUNNING")
        publish(OUTPUT / "run_start.json", {"run_id": run_id, "authorization_id": AUTHORIZATION, "receipt_store": str(LEDGER), "claims": claims, **meta})
        publish(OUTPUT / "run_store_inventory_before.json", session.inventory_before)
        state, error = "FAILED", None
        try:
            result = run(session, adopted, runtime, claims)
            (OUTPUT / "retrieval_results.jsonl").write_text(jsonl(result["retrieval_rows"]), encoding="utf-8")
            (OUTPUT / "contract_results.jsonl").write_text(jsonl(result["contract_rows"]), encoding="utf-8")
            after = store_inventory(ROOT)
            publish(OUTPUT / "run_store_inventory_after.json", after)
            manifest = {"run_id": run_id, "authorization_id": AUTHORIZATION, "evaluation_label": LABEL, "claims": claims, **meta,
                        "summary": result["summary"], "failures": result["failures"],
                        "store_inventory_unchanged": after == session.inventory_before,
                        "v51v_manifest_unchanged": sha(ROOT / "reports/rag_quality_baseline_5_1v/run_manifest.json") == v51v_manifest,
                        "outputs_sha256": {n: sha(OUTPUT / n) for n in ("retrieval_results.jsonl", "contract_results.jsonl")}}
            publish(OUTPUT / "run_manifest.json", manifest)
            if not manifest["store_inventory_unchanged"] or not manifest["v51v_manifest_unchanged"]:
                raise RunError("store or prior-run evidence changed")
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

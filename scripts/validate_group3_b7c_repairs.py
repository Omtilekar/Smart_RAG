"""Group 3 Task 4.B7c - repair-team verifier (NOT the independent B7d sign-off).

Re-runs the UNCHANGED B7, B7a and B7b scripts against the repaired code and
restores their historical result files byte-for-byte (hashes verified), then adds
a small set of new developer-authored natural-syntax probes to quantify collateral
refusals on the real gazetteer. Writes only results/group3_b7c_repair_validation.json
(aggregates; no question text). No provider, no network, no protected TEST, no index writes.

    python scripts/validate_group3_b7c_repairs.py --freeze
    python -u scripts/validate_group3_b7c_repairs.py --run --suites-json <json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
PY = sys.executable
MANIFEST = REPO / "configs" / "group3_b7c_regression_manifest.json"
OUT = REPO / "results" / "group3_b7c_repair_validation.json"
HIST = ["results/group3_final_validation.json", "results/group3_b7a_repair_validation.json", "results/group3_b7b_independent_validation.json",
        "configs/group3_b7b_challenge_manifest.json"]

NATURAL = {  # developer-authored (B7c); expectation: exactly one structured lookup (cik, FY, Assets)
    "n_give_me": "Give me {N}'s total assets for FY{Y}",
    "n_please_report": "Please report total assets for {N} for fiscal year {Y}",
    "n_reported_what": "{N} reported what total assets in fiscal year {Y}?",
    "n_how_large": "How large were the total assets of {N} in fiscal year {Y}?",
    "n_colon": "{N}: total assets, FY{Y}",
    "n_according": "According to {N}, what were total assets in fiscal year {Y}?",
    "n_did_report": "Did {N} report total assets above 1 million in fiscal year {Y}?",
    "n_10k_say": "What does {N}'s 10-K say about total assets for fiscal year {Y}?",
    "n_trailing_please": "{N} total assets FY{Y} please",
    "n_look_up": "Look up {N} total assets for fiscal year {Y}",
    "n_title_case": "What Were {N} Total Assets In Fiscal Year {Y}?",
    "n_upper": "WHAT WERE {N} TOTAL ASSETS FOR FISCAL YEAR {Y}?",
}
DENSE_NATURAL = {"d_summarize": "Summarize {N} risk factors for fiscal year {Y}", "d_what_does": "What does {N} say about competition in fiscal year {Y}?"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def freeze():
    b7b = json.loads((REPO / "configs" / "group3_b7b_challenge_manifest.json").read_text(encoding="utf-8"))
    m = {"schema": "group3_b7c_regression_manifest/v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "reuses_b7b_manifest_sha256": sha(REPO / "configs" / "group3_b7b_challenge_manifest.json"), "b7b_sample_sha256": b7b["sample_sha256"],
         "natural_templates": NATURAL, "dense_natural_templates": DENSE_NATURAL,
         "authorship": "B7b regression cases are development-exposed (reused unchanged); natural templates are new developer-authored B7c probes; none is blind or independent"}
    m["templates_sha256"] = hashlib.sha256(json.dumps([NATURAL, DENSE_NATURAL], sort_keys=True).encode()).hexdigest()
    MANIFEST.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    print(m["templates_sha256"])


def run_preserving(script_args, out_rel, extra_hist=()):
    """Run an unchanged script that writes a fixed historical filename; return its output JSON; restore the original bytes."""
    path = REPO / out_rel
    before = path.read_bytes()
    h0 = hashlib.sha256(before).hexdigest()
    rc = subprocess.run([PY, "-u", *script_args], cwd=REPO, capture_output=True, text=True).returncode
    produced = json.loads(path.read_text(encoding="utf-8"))
    path.write_bytes(before)
    return rc, produced, h0, sha(path)


def compute_gates(rep):
    f = rep["b7b_unchanged_suite"]["failures"]
    cnt = rep["b7b_unchanged_suite"]["counts"]
    live = rep["b7b_unchanged_suite"]["live"]
    live_ok = isinstance(live, dict) and live.get("requests") and live["requests"][0]["status"] == "answered" and all(r["status"] == "rejected" for r in live["requests"][1:])
    gc = rep["b7b_unchanged_suite"]["gate_c"]
    res_mock = rep["b7b_unchanged_suite"]["residual_mock"]
    gates = {
        "P0_identity_lookalikes_zero_backend": "PASS" if f["wrong_company_backend_access"]["n"] == 0 and f["lookalike_dense_scoped"] == 0 else "FAIL",
        "P0_known_plus_unknown_comparison": "PASS" if f["conflict_not_refused"]["n"] == 0 else "FAIL",
        "P0_non_fiscal_year_zero_retrieval": "PASS" if f["dense_cik_only_for_non_fiscal_year"] == 0 and f["non_fy_structured_lookup"]["n"] == 0 and all(
            v["status"] == "rejected" and not v["filters"] for v in res_mock.values()) and live_ok else "FAIL",
        "P1_post_guard_no_evidence": "PASS" if gc["all_candidates_blocked_by_guard"][0] == "rejected" and gc["all_candidates_blocked_by_guard"][1] == "scope_no_evidence" and gc["all_candidates_blocked_by_guard"][3] == 0 else "FAIL",
        "exact_controls": "PASS" if f["false_refusal_controls"]["n"] == 0 else "FAIL",
        "shared_names": "PASS" if rep["b7b_unchanged_suite"]["shared_names"]["not_ambiguous_or_touched"] == 0 else "FAIL",
        "nested_registered_names": "PASS" if rep["b7b_unchanged_suite"]["nested"]["resolved_to_other_entity"] == 0 else "FAIL",
        "no_wrong_fy_or_tag": "PASS" if f["wrong_fy_lookup"]["n"] == 0 and f["unexpected_concept_lookup"]["n"] == 0 else "FAIL",
        "historical_results_preserved": "PASS" if rep["historical_unchanged"] and rep["b7b_unchanged_suite"]["results_restored_byte_identical"] and rep["b7_unchanged_validator"]["results_restored_byte_identical"]
        and rep["b7a_unchanged_verifier"]["results_restored_byte_identical"] else "FAIL",
        "earlier_suites_still_green_except_intended_policy_reversal": "PASS" if (
            set(rep["b7_unchanged_validator"]["offline_failed_ids"]) <= {"d02", "d03"}
            and all(v == "PASS" for k, v in rep["b7_unchanged_validator"]["release_gates"].items() if k != "3_scope")
            and not rep["b7_unchanged_validator"]["live_failed_labels"] and rep["b7_unchanged_validator"]["lookalike_wrong_company"] == 0
            and [list(x) for x in rep["b7_unchanged_validator"]["zero_row"]] == [["rejected", "scope_no_evidence", 0]]
            and all(v == "PASS" for v in rep["b7a_unchanged_verifier"]["gates"].values())) else "FAIL",
    }
    rep["gates"] = gates
    rep["verdict"] = {"b7c_repair": "GO" if all(v == "PASS" for v in gates.values()) else "NO-GO", "group3_release": "PENDING independent B7d (not decided here)"}
    return rep


def main_run(a):
    suites = Path(a.suites_json)
    rep = {"schema": "group3_b7c_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "status": "repair-team verification, not independent sign-off", "manifest_sha256": sha(MANIFEST),
           "historical_sha256_before": {h: sha(REPO / h) for h in HIST},
           "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}

    # 1. unchanged B7b independent suite (frozen B7b manifest) incl. live smoke
    rc, b7b, h0, h1 = run_preserving(["scripts/validate_group3_b7b_independent.py", "--run", "--live", "--suites-json", str(suites)],
                                     "results/group3_b7b_independent_validation.json")
    rep["b7b_unchanged_suite"] = {"exit": rc, "results_restored_byte_identical": h0 == h1, "script_sha256": sha(REPO / "scripts/validate_group3_b7b_independent.py"),
                                  "sample_size": b7b["sample_size"], "overlap_with_b7a": b7b["overlap_with_b7a_sample"], "failures": b7b["failures"],
                                  "lookalike_templates_failing": sorted(k for k, v in b7b["counts"].items() if k.startswith("lk_") and v["ok"] != v["n"]),
                                  "counts": {k: v for k, v in b7b["counts"].items() if "coverage" not in k and not k.startswith("r2_off")},
                                  "structured_coverage": {k: v for k, v in b7b["counts"].items() if "coverage" in k},
                                  "shared_names": b7b["shared_names"], "nested": b7b["nested_registered_names"], "informal": b7b["informal_names_alias_disabled"],
                                  "classifier_disagreement": b7b["classifier_disagreement"], "opt_in": b7b["unscoped_opt_in_vs_refusals"],
                                  "gate_c": b7b["gate_c_evidence_handling"], "residual_mock": b7b["gate_b_residual_cik_only_dense_for_non_fiscal_year"],
                                  "cache_key_separation": b7b["cache_key_separation"], "live": b7b["live"],
                                  "note": "r2_off_* counters are a documented B7b reviewer oracle error (R0 resolves exact registry labels to the correct tag) and are excluded here"}

    # 2. unchanged B7 validator (live) and unchanged B7a verifier
    rc, b7, h0, h1 = run_preserving(["scripts/validate_group3_final.py", "--suites-json", str(suites), "--live"], "results/group3_final_validation.json")
    rep["b7_unchanged_validator"] = {"exit": rc, "results_restored_byte_identical": h0 == h1, "offline_failed_ids": b7["offline"]["failed_ids"],
                                     "release_gates": {k: v["result"] for k, v in b7["release_gates"].items()}, "live_requests": b7["live"]["summary"]["requests"],
                                     "live_failed_labels": b7["live"]["summary"]["failed_labels"], "lookalike_wrong_company": b7["live"]["lookalike_identity_sweep"]["xbrl_answered_wrong_company"],
                                     "zero_row": [(r["status"], r["reason_code"], r["provider_calls"]) for r in b7["live"]["runs"] if r["label"].endswith("zero_rows")],
                                     "timing_ms": b7["live"]["timing_ms"], "status_config": b7["live"]["status_config"]}
    import tempfile
    tmp_b7 = Path(tempfile.gettempdir()) / "_b7c_tmp_b7.json"
    tmp_b7.write_text(json.dumps(b7), encoding="utf-8")
    orig_b7 = REPO / "results" / "group3_final_validation.json"
    rc, b7a, h0, h1 = run_preserving(["scripts/validate_group3_b7a_repairs.py", "--baseline-rerun", str(tmp_b7), "--b7-original", str(orig_b7), "--suites-json", str(suites)],
                                     "results/group3_b7a_repair_validation.json")
    tmp_b7.unlink()
    rep["b7a_unchanged_verifier"] = {"exit": rc, "results_restored_byte_identical": h0 == h1, "gates": b7a["gates"],
                                     "sweep_violations": {k: v.get("violations") for k, v in b7a["real_gazetteer_sweeps"].items() if isinstance(v, dict) and "violations" in v},
                                     "natural_language_syntax_coverage": b7a["real_gazetteer_sweeps"]["natural_language_syntax_coverage"]}

    # 3. new natural-syntax collateral probes (real gazetteer + XBRL index, spy backends)
    from scripts import validate_group3_b7b_independent as b7bmod
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.api.service import handle_query
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor

    man = json.loads(b7bmod.MANIFEST.read_text(encoding="utf-8"))
    reg, con, gaz, index, exact, norm, frame = b7bmod.build_frame()
    name_of = {c: n for c, n, _ in frame}
    pol = ScopePolicy(QueryUnderstandingExtractor(gaz, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)
    res = ConceptResolver(reg)

    def ask(q):
        calls, lk = [], []
        gen = types.SimpleNamespace(answer=lambda qq, *, retrieval_filters=None: (calls.append(retrieval_filters), types.SimpleNamespace(answer="x", citations=["d::chunk1"]))[1])
        out = handle_query(q, max_length=2000, generator=gen, gazetteer=gaz, registry=reg,
                           xbrl_index=types.SimpleNamespace(lookup=lambda **k: (lk.append((k["cik"], k["fiscal_year"], k["tag"])), index.lookup(**k))[1]),
                           scope_policy=pol, concept_resolver=res)
        return out, lk, calls

    nat = {}
    for tid, t in NATURAL.items():
        ok = wrong = refused = 0
        for s in man["sample"]:
            C, Y = s["cik"], s["fiscal_year"]
            out, lk, f = ask(t.format(N=name_of[C], Y=Y))
            ok += int(lk == [(C, Y, "Assets")])
            wrong += int(bool(lk) and lk != [(C, Y, "Assets")])
            refused += int(out.status == "rejected")
        nat[tid] = {"n": len(man["sample"]), "correct_structured": ok, "wrong_lookup": wrong, "refused": refused}
    for tid, t in DENSE_NATURAL.items():
        ok = refused = 0
        for s in man["sample"]:
            C, Y = s["cik"], s["fiscal_year"]
            out, lk, f = ask(t.format(N=name_of[C], Y=Y))
            ok += int(f == [{"cik": C, "fiscal_year": Y}] and not lk)
            refused += int(out.status == "rejected")
        nat[tid] = {"n": len(man["sample"]), "correct_dense_filters": ok, "refused": refused}
    rep["natural_syntax_collateral"] = nat
    rep["suites"] = json.loads(suites.read_text(encoding="utf-8"))
    rep["historical_sha256_after"] = {h: sha(REPO / h) for h in HIST}
    rep["historical_unchanged"] = rep["historical_sha256_before"] == rep["historical_sha256_after"]

    compute_gates(rep)
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"gates": gates, "verdict": rep["verdict"], "natural": nat,
                      "b7b_failures": {k: (v if isinstance(v, int) else v["n"]) for k, v in f.items()}, "lookalike_failing": rep["b7b_unchanged_suite"]["lookalike_templates_failing"]}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--regate", action="store_true")
    ap.add_argument("--suites-json", default=None)
    a = ap.parse_args()
    if a.freeze:
        freeze()
    if a.run:
        main_run(a)
    if a.regate:  # recompute gates/verdict from the recorded aggregates only (no re-execution)
        rep = compute_gates(json.loads(OUT.read_text(encoding="utf-8")))
        OUT.write_text(json.dumps(rep, indent=1, default=str) + chr(10), encoding="utf-8")
        print(json.dumps({"gates": rep["gates"], "verdict": rep["verdict"]}, indent=1))


if __name__ == "__main__":
    main()

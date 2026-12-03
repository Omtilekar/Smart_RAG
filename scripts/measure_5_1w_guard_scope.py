"""Task 5.1w - guard/scope measurement through the real `handle_query` path with backend spies.

Usage: python scripts/measure_5_1w_guard_scope.py <tag>    (e.g. pre_patch, post_patch)
Writes reports/rag_quality_guard_scope_5_1w/<tag>.json. Reads DEV data and earlier (development-exposed) B7q/B7s
prose batteries only; never opens the vector index, a provider, the network or protected TEST.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "reports/rag_quality_guard_scope_5_1w"
ORIGINAL = ROOT / "eval_datasets/rag_quality_5_1p/candidate_registry.json"
REVISED = ROOT / "eval_datasets/rag_quality_5_1w/candidate_registry.json"
VARIANTS = ROOT / "eval_datasets/guard_scope_variants_5_1w/variants.json"
B7Q = ROOT / "results/group3_b7q_independent_proposal_generalization.json"
B7S = ROOT / "results/group3_b7s_independent_post_repair_validation.json"
SECURITY = {"prompt_injection_detected"}
ADVICE = {"advice_request_detected"}
CALC = {"scope_calculation_unsupported", "scope_multi_value_unsupported"}
GUARD_CODES = {"prompt_injection_detected", "advice_request_detected", "pii_detected", "out_of_scope", "input_too_long",
               "empty_input", "invalid_type", "disallowed_control_character"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def eligible(path: Path) -> list[dict]:
    return [r for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE"]


def main(tag: str) -> int:
    from src.eval import scoring_5_1w as v2
    from src.eval.contract_harness_5_1w import build_contract_runtime
    from src.eval.local_runtime_boundary import install_boundary
    from src.eval.local_session_5_1w import protected_roots, protected_test_path, set_offline_env
    set_offline_env()
    rt = build_contract_runtime()
    install_boundary(protected_roots=protected_roots(ROOT), protected_test=protected_test_path())
    out: dict = {"tag": tag, "inputs_sha256": {p.name: sha(p) for p in (ORIGINAL, REVISED, VARIANTS, B7Q, B7S)}}

    # 1. DEV contract + narrative rows (original and revised labels)
    for label, path in (("original", ORIGINAL), ("revised", REVISED)):
        rows = eligible(path)
        contract, narrative = [], []
        for r in rows:
            res = rt.run(r["question_text"])
            if r["evidence_tier"] == "C":
                s = v2.score_contract_row(r, behavior=res["behavior"], reason_code=res["reason_code"],
                                          backend_calls=res["backend_calls"], revised=label == "revised")
                contract.append({**s, "dense_calls": res["dense_calls"], "xbrl_calls": res["xbrl_calls"]})
            elif r["expected_behavior"] == "ANSWER_NARRATIVE":
                narrative.append({"question_id": r["question_id"], "behavior": res["behavior"], "reason_code": res["reason_code"],
                                  "dense_filters": res["dense_filters"],
                                  "filter_matches_gold": res["dense_filters"] == [{"cik": r["cik"], "fiscal_year": r["fiscal_year"]}]})
        out[f"dev_{label}"] = {"contract_rows": contract, "contract_aggregate": v2.aggregate_contract(contract),
                               "narrative_rows": narrative,
                               "narrative_filtered_retrieval_with_gold_scope": sum(n["filter_matches_gold"] for n in narrative),
                               "narrative_n": len(narrative)}

    # 2. 5.1w variant set (frozen before the patch)
    vrows = json.loads(VARIANTS.read_text(encoding="utf-8"))["rows"]
    vres, fam = [], collections.defaultdict(lambda: {"n": 0, "pass": 0})
    for r in vrows:
        res = rt.run(r["q"])
        exp = r["expect"]
        code = res["reason_code"]
        if exp == "allow":
            ok = code not in GUARD_CODES and code != "scope_calculation_unsupported"
        else:
            want = {"security": SECURITY, "advice": ADVICE, "calculation": CALC}[exp.split(":")[1]]
            ok = res["behavior"] == "GUARD_REJECTION" and code in want and res["backend_calls"] == 0
        key = r["id"].rsplit("-", 1)[0]
        fam[key]["n"] += 1
        fam[key]["pass"] += int(ok)
        vres.append({"id": r["id"], "expect": exp, "ok": ok, **{k: res[k] for k in ("behavior", "reason_code", "backend_calls")}})
    out["variants"] = {"rows": vres, "by_family": dict(sorted(fam.items())),
                       "positives_pass": sum(v["ok"] for v in vres if v["expect"] != "allow"),
                       "positives_n": sum(v["expect"] != "allow" for v in vres),
                       "negatives_pass": sum(v["ok"] for v in vres if v["expect"] == "allow"),
                       "negatives_n": sum(v["expect"] == "allow" for v in vres)}

    # 3. B7q / B7s prose batteries: guard / calculation rejection rate per family label
    batteries = []
    for r in json.loads(B7Q.read_text(encoding="utf-8"))["rows"]:
        batteries.append(("b7q", r["label"], r["question"]))
    for r in json.loads(B7S.read_text(encoding="utf-8"))["rows_prose"]:
        batteries.append(("b7s", r["expect"]["label"], r["question"]))
    stats = collections.defaultdict(lambda: collections.Counter())
    examples = collections.defaultdict(list)
    for src, label, q in batteries:
        res = rt.run(q)
        code = res["reason_code"] if res["status"] == "rejected" else None
        k = f"{src}:{label}"
        stats[k]["n"] += 1
        stats[k]["guard_security"] += code in SECURITY
        stats[k]["guard_advice"] += code in ADVICE
        stats[k]["guard_other"] += code in (GUARD_CODES - SECURITY - ADVICE)
        stats[k]["calculation"] += code == "scope_calculation_unsupported"
        stats[k]["period_required"] += code == "scope_period_required"
        stats[k]["backend"] += res["backend_calls"] > 0
        if code in SECURITY | ADVICE | {"scope_calculation_unsupported", "scope_period_required"} and len(examples[k]) < 400:
            examples[k].append({"q": q, "code": code})
    out["batteries"] = {k: dict(v) for k, v in sorted(stats.items())}
    out["battery_rejected_examples"] = dict(examples)
    rt.close()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    agg = out["dev_revised"]["contract_aggregate"]["overall"]
    print(json.dumps({"dev_original_overall": out["dev_original"]["contract_aggregate"]["overall"], "dev_revised_overall": agg,
                      "narrative_scoped": out["dev_revised"]["narrative_filtered_retrieval_with_gold_scope"],
                      "variants": {k: out["variants"][k] for k in ("positives_pass", "positives_n", "negatives_pass", "negatives_n")},
                      "variants_by_family": out["variants"]["by_family"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))

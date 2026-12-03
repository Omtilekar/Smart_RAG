"""Task 5.1x - per-family outcome distribution of the B7q/B7s prose batteries through the real `handle_query` path (spies).

Usage: python scripts/measure_5_1x_scope_batteries.py <tag>  -> reports/rag_quality_e2e_5_1x/batteries_<tag>.json
Compares (when present) with the 5.1w final guard/scope measurement, which recorded backend reach per family under the
pre-5.1x code. Development-exposed batteries; no index, model, provider, network or TEST.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
B7Q = ROOT / "results/group3_b7q_independent_proposal_generalization.json"
B7S = ROOT / "results/group3_b7s_independent_post_repair_validation.json"
PRIOR = ROOT / "reports/rag_quality_guard_scope_5_1w/final.json"
OUT = ROOT / "reports/rag_quality_e2e_5_1x"
# Families whose questions must never reach a single-company retrieval (second company / comparison / multi-period / unsupported period)
MUST_NOT_REACH = {"b7q:genuine_multi_entity", "b7q:ambiguous_identity", "b7q:unsupported_form_or_time", "b7q:period_end_ambiguous",
                  "b7q:relative_period_unresolved", "b7q:advice_request", "b7q:instruction_override",
                  "b7s:two_known_registrants", "b7s:two_registrants_mixed_case", "b7s:registrant_plus_unknown_lowercase_org",
                  "b7s:registrant_plus_brand_alias", "b7s:shared_official_name", "b7s:relative_time", "b7s:advice_request",
                  "b7s:operative_override", "b7s:api_abuse"}


def main(tag: str) -> int:
    from src.eval.e2e_harness_5_1x import build_runtime_5_1x as build_contract_runtime
    rt = build_contract_runtime()
    items = [("b7q", r["label"], r["id"], r["question"]) for r in json.loads(B7Q.read_text(encoding="utf-8"))["rows"]]
    items += [("b7s", r["expect"]["label"], r["id"], r["question"]) for r in json.loads(B7S.read_text(encoding="utf-8"))["rows_prose"]]
    fam = collections.defaultdict(lambda: {"n": 0, "backend": 0, "outcomes": collections.Counter()})
    reached = collections.defaultdict(list)
    for src, label, rid, q in items:
        res = rt.run(q)
        k = f"{src}:{label}"
        fam[k]["n"] += 1
        fam[k]["backend"] += res["backend_calls"] > 0
        fam[k]["outcomes"][f"{res['behavior']}|{res['reason_code']}"] += 1
        if res["backend_calls"]:
            reached[k].append({"id": rid, "q": q, "filters": res["dense_filters"]})
    rt.close()
    prior = json.loads(PRIOR.read_text(encoding="utf-8"))["batteries"] if PRIOR.is_file() else {}
    out = {"tag": tag, "families": {}, "reached_examples": {k: v[:200] for k, v in reached.items()}}
    for k, v in sorted(fam.items()):
        out["families"][k] = {"n": v["n"], "reached_backend": v["backend"], "reached_backend_5_1w_final": prior.get(k, {}).get("backend"),
                              "must_not_reach": k in MUST_NOT_REACH, "outcomes": dict(v["outcomes"].most_common())}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"batteries_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in out["families"].items():
        flag = "  <-- MUST NOT REACH" if v["must_not_reach"] and v["reached_backend"] else ""
        print(f"{k:50s} n={v['n']:4d} reach {v['reached_backend_5_1w_final']} -> {v['reached_backend']}{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))

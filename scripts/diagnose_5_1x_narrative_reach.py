"""Task 5.1x - reproduce the end-to-end narrative refusals through the real `handle_query` path (spy backends).

Usage: python scripts/diagnose_5_1x_narrative_reach.py <tag>   -> reports/rag_quality_e2e_5_1x/diagnosis_<tag>.json
Reads the revised 5.1w DEV registry (read-only) and the read-only XBRL DuckDB. No index, model, provider, network or TEST.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REVISED = ROOT / "eval_datasets/rag_quality_5_1w/candidate_registry.json"
OUT = ROOT / "reports/rag_quality_e2e_5_1x"


def main(tag: str) -> int:
    from src.api.comparison_guard import comparison_reasons
    from src.api.period_intent import classify_period
    from src.eval.e2e_harness_5_1x import build_runtime_5_1x as build_contract_runtime
    rt = build_contract_runtime()
    rows = [r for r in json.loads(REVISED.read_text(encoding="utf-8"))["rows"]
            if r["expected_behavior"] == "ANSWER_NARRATIVE" and r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE"]
    out = []
    for r in rows:
        q = r["question_text"]
        res = rt.run(q)
        u, reasons = rt.scope_policy._analyze(q)
        period = classify_period(q, u)
        out.append({"question_id": r["question_id"], "gold": {"cik": r["cik"], "fiscal_year": r["fiscal_year"]},
                    "behavior": res["behavior"], "reason_code": res["reason_code"], "dense_filters": res["dense_filters"],
                    "reaches_gold_scope": res["dense_filters"] == [{"cik": r["cik"], "fiscal_year": r["fiscal_year"]}],
                    "resolved_ciks": list(u.resolved_ciks), "mentions": [[m.name, list(m.ciks)] for m in u.company_mentions],
                    "fiscal_years": list(u.fiscal_years), "unqualified_years": list(u.unqualified_years),
                    "ambiguities": [a.code for a in u.ambiguities], "xbrl_concepts": list(u.xbrl_concepts),
                    "period": [period.kind, list(period.reasons)], "comparison_reasons": list(reasons), "question": q})
    rt.close()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"diagnosis_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("reach gold scope:", sum(o["reaches_gold_scope"] for o in out), "/", len(out))
    print(collections.Counter((o["behavior"], o["reason_code"]) for o in out).most_common())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))

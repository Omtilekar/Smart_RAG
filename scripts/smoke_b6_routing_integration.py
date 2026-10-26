"""Group 3 Task 4.B6 bounded live smoke: real FastAPI app + real production
dependencies (Qwen3 retriever over the 10.49M-row LanceDB table, real XBRL
fact index, real SEC submissions gazetteer) with a FAKE generation provider.
No OpenRouter/AWS/network, no protected TEST, no unscoped scan (refused by
policy), no rebuilds. Writes results/group3_b6_live_smoke.json.

    python -u scripts/smoke_b6_routing_integration.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

OUT = REPO_ROOT / "results" / "group3_b6_live_smoke.json"
TAGS = ("EarningsPerShareBasic", "EarningsPerShareDiluted", "RevenueFromContractWithCustomerExcludingAssessedTax")
_CHUNK = re.compile(r"[\w.\-]+::chunk\d+")


def ms(t):
    return round((time.perf_counter() - t) * 1000, 1)


def main():
    import duckdb
    import src.api.dependencies as deps_module
    from fastapi.testclient import TestClient
    from src.api.app import create_app
    from src.config import get_settings
    from src.generation.provider import ProviderResponse
    from src.router.aliases import normalize_key

    provider_calls = []

    class FakeProvider:
        def generate(self, request):
            provider_calls.append(1)
            ids = _CHUNK.findall(request.user_prompt)
            return ProviderResponse(
                text="Deterministic fake answer." + (f" [{ids[0]}]" if ids else ""), requested_model="fake", response_model="fake",
                provider_name="fake", response_provider=None, prompt_tokens=1, completion_tokens=1, total_tokens=2,
                temperature_requested=request.temperature, latency_ms=0.1)

    deps_module.get_generation_provider = lambda settings: FakeProvider()
    settings = get_settings()
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "unscoped_scans_run": 0}}
    t0 = time.perf_counter()
    deps = deps_module.build_production_dependencies(settings)
    report["app_startup_s"] = round(time.perf_counter() - t0, 2)
    cfg = deps.status_snapshot()["config"]
    report["config"] = {k: cfg.get(k) for k in ("dense_retriever_mode", "embedding_model", "embedding_model_revision", "dense_index_row_count",
                                                "metadata_scope_routing", "unscoped_dense_search", "concept_matching", "company_alias_resolution")}

    # ---- spies ------------------------------------------------------------------------------
    retrieves, lookups = [], []
    cached = deps.generator._retriever
    base = cached._retriever
    real_retrieve = base.retrieve

    def spy_retrieve(question, k=5, **filters):
        t = time.perf_counter()
        out = real_retrieve(question, k=k, **filters)
        retrieves.append({"filters": dict(filters), "ms": ms(t), "ciks": sorted({r.cik for r in out}), "years": sorted({r.fiscal_year for r in out})})
        return out

    base.retrieve = spy_retrieve
    real_lookup = deps.xbrl_index.lookup

    def spy_lookup(*, cik, fiscal_year, tag):
        r = real_lookup(cik=cik, fiscal_year=fiscal_year, tag=tag)
        lookups.append({"cik": cik, "fiscal_year": fiscal_year, "tag": tag, "outcome": r.outcome, "value": r.value, "unit": r.unit, "adsh": r.adsh})
        return r

    deps.xbrl_index.lookup = spy_lookup

    # ---- choose a real company with all three repaired concepts in one fiscal year ---------------
    idx = deps.xbrl_index._by_key
    entries = deps.gazetteer.entries()
    names_by_cik, ciks_by_name = {}, {}
    for name, cik in entries:
        names_by_cik.setdefault(cik, []).append(name)
        ciks_by_name.setdefault(normalize_key(name), set()).add(cik)
    pick = None
    for (tag, cik, fy), facts in sorted(idx.items()):
        if tag == TAGS[0] and all((t, cik, fy) in idx and len(idx[(t, cik, fy)]) == 1 for t in TAGS) and fy in (2018, 2019):
            nm = [n for n in names_by_cik.get(cik, []) if len(ciks_by_name[normalize_key(n)]) == 1 and re.fullmatch(r"[A-Z0-9 .,&'\-]+", n)]
            if nm and ("Total" or True) and ("Assets", cik, fy) in idx:
                pick = (cik, fy, min(nm, key=len))
                break
    if pick is None:
        report["status"] = "BLOCKED: no suitable company found"
        OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        raise SystemExit(report["status"])
    cik, fy, name = pick
    shared = sorted(n for n, _ in entries if len(ciks_by_name[normalize_key(n)]) > 1)[0]
    second = sorted(n for n in names_by_cik[min(c for c in names_by_cik if c != cik)] if len(ciks_by_name[normalize_key(n)]) == 1)[0]
    report["probe_company"] = {"cik": cik, "fiscal_year": fy, "name_in_gazetteer": name}

    # direct SQL cross-check of candidate fact values
    con = duckdb.connect(str(deps_module.get_storage().xbrl_db), read_only=True)

    def sql_values(tag):
        return {r[0] for r in con.execute("SELECT value FROM facts WHERE cik=? AND fiscal_year=? AND tag=?", [cik, fy, tag]).fetchall()}

    runs = []
    with TestClient(create_app(dependencies=deps)) as client:
        report["status_endpoint"] = {k: client.get("/status").json()["config"].get(k) for k in ("concept_matching", "company_alias_resolution", "metadata_scope_routing")}

        def post(label, q, expect):
            retrieves.clear(); lookups.clear(); before = len(provider_calls)
            t = time.perf_counter()
            r = client.post("/query", json={"question": q})
            body = r.json()
            row = {"label": label, "http": r.status_code, "status": body.get("status"), "route": body.get("route"),
                   "reason_code": body.get("reason_code"), "citations": body.get("citations"), "end_to_end_ms": ms(t),
                   "xbrl_lookups": list(lookups), "retrieves": list(retrieves), "provider_calls": len(provider_calls) - before}
            row["ok"] = expect(row)
            runs.append(row)
            return row

        for tag, wording in ((TAGS[0], f"What basic earnings per share did {name} report for fiscal year {fy}?"),
                             (TAGS[1], f"What diluted EPS did {name} report for fiscal year {fy}?"),
                             (TAGS[2], f"What was {name}'s revenue from contracts with customers for fiscal year {fy}?")):
            row = post(f"xbrl_{tag}", wording, lambda r, tag=tag: (
                r["route"] == "structured_xbrl" and len(r["xbrl_lookups"]) == 1 and r["xbrl_lookups"][0]["tag"] == tag
                and r["xbrl_lookups"][0]["cik"] == cik and r["xbrl_lookups"][0]["fiscal_year"] == fy
                and r["xbrl_lookups"][0]["outcome"] == "found" and r["xbrl_lookups"][0]["value"] in sql_values(tag)
                and not r["retrieves"] and r["provider_calls"] == 0 and r["citations"] == [r["xbrl_lookups"][0]["adsh"]]))
            row["fact_value_present_in_sql_candidates"] = bool(row["xbrl_lookups"]) and row["xbrl_lookups"][0]["value"] in sql_values(tag)
        post("xbrl_control_total_assets", f"What was {name}'s total assets for fiscal year {fy}?",
             lambda r: r["route"] == "structured_xbrl" and r["xbrl_lookups"] and r["xbrl_lookups"][0]["tag"] == "Assets")
        table = deps._lancedb_table
        years = sorted({y for y in table.search().where(f"cik = {int(cik)}").select(["fiscal_year"]).limit(3000).to_arrow().column("fiscal_year").to_pylist()})
        report["dense_index_fiscal_years_for_probe_company"] = years
        missing = fy not in years
        dfy = years[-1] if missing else fy
        report["dense_probe_fiscal_year"] = dfy
        post("dense_cik_fy", f"What does {name} say about competition in its fiscal year {dfy} annual report?",
             lambda r: r["route"] == "dense" and len(r["retrieves"]) == 1 and r["retrieves"][0]["filters"] == {"cik": cik, "fiscal_year": dfy}
             and set(r["retrieves"][0]["ciks"]) <= {cik} and set(r["retrieves"][0]["years"]) <= {dfy} and r["citations"])
        post("dense_cik_fy_repeat_cache_hit", f"What does {name} say about competition in its fiscal year {dfy} annual report?",
             lambda r: r["route"] == "dense" and r["retrieves"] == [] and r["provider_calls"] == 1)
        if missing:  # XBRL has the year but the dense index does not: sound filter, zero rows, NO unfiltered retry
            post("dense_sound_filter_no_rows_no_retry", f"What does {name} say about competition in its fiscal year {fy} annual report?",
                 lambda r: len(r["retrieves"]) == 1 and r["retrieves"][0]["filters"] == {"cik": cik, "fiscal_year": fy} and r["retrieves"][0]["ciks"] == []
                 and not r["xbrl_lookups"])
        post("dense_cik_only", f"What risks does {name} describe in its annual reports?",
             lambda r: r["retrieves"] and r["retrieves"][0]["filters"] == {"cik": cik})
        post("bare_eps_falls_back_scoped", f"What was {name}'s EPS for fiscal year {fy}?",
             lambda r: not r["xbrl_lookups"] and len(r["retrieves"]) == 1 and r["retrieves"][0]["filters"] == {"cik": cik, "fiscal_year": fy})
        post("ambiguous_basic_and_diluted", f"{name} basic and diluted EPS for fiscal year {fy}",
             lambda r: not r["xbrl_lookups"] and r["route"] != "structured_xbrl")
        for label, q, code in (
            ("refuse_shared_name", f"What are the risk factors of {shared} for fiscal year {fy}?", "scope_company_ambiguous"),
            ("refuse_shared_name_xbrl_shape", f"What was {shared}'s total assets for fiscal year {fy}?", "scope_company_ambiguous"),
            ("refuse_compare_unknown", f"Compare {name} and Zebra Unlimited total assets for fiscal year {fy}", "scope_multi_value_unsupported"),
            ("refuse_compare_two_known", f"Compare {name} and {second} total assets for fiscal year {fy}", "scope_multi_value_unsupported"),
            ("refuse_multi_year", f"{name} total assets for fiscal year {fy} and fiscal year {fy - 1}", "scope_multi_value_unsupported"),
            ("refuse_form", f"{name} total assets for fiscal year {fy} in its 10-Q", "scope_form_type_unsupported"),
            ("refuse_unscoped", "What are common cybersecurity risk factors described by companies?", "scope_company_required"),
            ("refuse_year_outside", f"{name} risk factors for fiscal year 2025", "scope_fiscal_year_unsupported"),
            ("refuse_alias_not_enabled", "What are Microsoft risk factors for fiscal year 2018?", "scope_company_required"),
        ):
            post(label, q, lambda r, code=code: r["status"] == "rejected" and r["reason_code"] == code and not r["xbrl_lookups"]
                 and not r["retrieves"] and r["provider_calls"] == 0)
    report["runs"] = runs

    # ---- timings (separate components, tiny sample) -----------------------------------------------
    sp = deps.scope_policy
    q0 = f"What does {name} say about competition in its fiscal year {fy} annual report?"
    n = 50
    t0 = time.perf_counter()
    for i in range(n):
        sp._analyze.cache_clear(); sp.precheck(q0)
    report["scope_understanding_precheck_ms_mean"] = round((time.perf_counter() - t0) * 1000 / n, 3)
    t0 = time.perf_counter()
    for i in range(n):
        deps.concept_resolver.resolve(q0)
    report["concept_resolver_ms_mean"] = round((time.perf_counter() - t0) * 1000 / n, 3)
    t0 = time.perf_counter()
    for _ in range(n):
        real_lookup(cik=cik, fiscal_year=fy, tag=TAGS[0])
    report["xbrl_lookup_ms_mean"] = round((time.perf_counter() - t0) * 1000 / n, 4)
    xbrl_rows = [r["end_to_end_ms"] for r in runs if r["label"].startswith("xbrl_")]
    ref_rows = [r["end_to_end_ms"] for r in runs if r["label"].startswith("refuse_")]
    dense_miss = [r["retrieves"][0]["ms"] for r in runs if r["label"] in ("dense_cik_fy", "dense_cik_only") and r["retrieves"]]
    report["summary"] = {
        "requests": len(runs), "all_expectations_met": all(r["ok"] for r in runs),
        "failed_labels": [r["label"] for r in runs if not r["ok"]],
        "structured_xbrl_request_ms": xbrl_rows, "refusal_request_ms": ref_rows, "scoped_retrieve_ms_incl_embedding": dense_miss,
        "refusals_that_reached_retriever_or_provider": sum(1 for r in runs if r["label"].startswith("refuse_") and (r["retrieves"] or r["provider_calls"])),
        "gazetteer_names": len({normalize_key(n) for n, _ in entries}),
        "note": "tiny sample, local, descriptive only - not p95/SLA; the ~33 s unscoped scan was not run (Gate A recorded it)"}
    report["gate"] = "PASS" if report["summary"]["all_expectations_met"] and report["summary"]["refusals_that_reached_retriever_or_provider"] == 0 else "FAIL"
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"gate": report["gate"], "probe": report["probe_company"], "summary": report["summary"], "status": report["status_endpoint"],
                      "timings": {k: report[k] for k in ("scope_understanding_precheck_ms_mean", "concept_resolver_ms_mean", "xbrl_lookup_ms_mean", "app_startup_s")}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

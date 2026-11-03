"""Group 3 Task 4.B7i - bounded REAL-asset smoke of confirmed_scope_v1 (read-only, offline, FAKE provider).

    python scripts/smoke_group3_b7i_confirmed_scope.py

Uses the existing local production dense index (read-only LanceDB), the local read-only xbrl.duckdb and the local embedding model with
offline flags. The generation provider is replaced BEFORE construction (patching the factory the constructor calls), so no real provider,
network call or paid request can be created. Writes ONLY the new results path below. No protected TEST access, no index/data writes."""

from __future__ import annotations

import json
import os
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = REPO / "results" / "group3_b7i_confirmed_scope_smoke.json"


def main() -> int:
    if OUT.exists():
        print(f"refusing to overwrite {OUT}")
        return 2
    from fastapi.testclient import TestClient

    import src.api.dependencies as dm
    from src.api.app import create_app
    from src.config import get_settings
    from src.generation.provider import ProviderResponse

    class FakeProvider:
        calls = 0
        prompts: list = []

        def generate(self, request):
            FakeProvider.calls += 1
            FakeProvider.prompts.append(request.user_prompt)
            cid = re.search(r"([\w.\-]+::chunk\d+)", request.user_prompt)
            text = "Smoke summary (fake provider)." + (f" [{cid.group(1)}]" if cid else "")
            return ProviderResponse(text=text, requested_model="fake", response_model="fake", provider_name="fake", response_provider=None, prompt_tokens=1,
                                    completion_tokens=1, total_tokens=2, temperature_requested=0.0, latency_ms=0.1)

    dm.get_generation_provider = lambda settings=None: FakeProvider()          # constructor audit: real provider can never be created
    settings = get_settings()
    deps = dm.build_production_dependencies(settings)
    assert type(deps.generator.provider).__name__ == "FakeProvider"

    spy = {"retrieve": [], "xbrl": []}
    retr = deps.generator._retriever
    orig_retrieve = retr.retrieve

    def spy_retrieve(question, k=5, **filters):
        spy["retrieve"].append(dict(filters))
        return orig_retrieve(question, k=k, **filters)

    retr.retrieve = spy_retrieve
    orig_lookup = deps.xbrl_index.lookup

    def spy_lookup(*, cik, fiscal_year, tag):
        spy["xbrl"].append((cik, fiscal_year, tag))
        return orig_lookup(cik=cik, fiscal_year=fiscal_year, tag=tag)

    deps.xbrl_index.lookup = spy_lookup
    cache = deps.retrieval_cache

    def snap():
        s = cache.stats() if cache is not None else {}
        return {"retrieve_calls": len(spy["retrieve"]), "xbrl_calls": len(spy["xbrl"]), "provider_calls": FakeProvider.calls, "cache": dict(s)}

    # pick registrants with real XBRL facts (from the loaded index; read-only)
    by_key = deps.xbrl_index._by_key
    basic, diluted, rev = ("EarningsPerShareBasic", "EarningsPerShareDiluted", "RevenueFromContractWithCustomerExcludingAssessedTax")
    tuples = {}
    for (tag, cik, fy), facts in by_key.items():
        if len(facts) == 1 and tag in (basic, diluted, rev) and 2016 <= fy <= 2020:
            tuples.setdefault(tag, (cik, fy))
    names = {}
    for n, c in deps.gazetteer.entries():
        names.setdefault(c, n)

    # narrative registrant: the first sampled CIK (B7h frozen sample) that actually has dense rows for its FY
    sample = json.loads((REPO / "configs" / "group3_b7h_challenge_manifest.json").read_text(encoding="utf-8"))["sample"]
    narrative_cik = narrative_fy = None
    for s in sample[:25]:
        rows = orig_retrieve("employees and human capital", k=3, cik=s["cik"], fiscal_year=s["fiscal_year"])
        if rows:
            narrative_cik, narrative_fy = s["cik"], s["fiscal_year"]
            break
    # a genuinely empty (cik, fiscal_year) scope, found by probing the existing index read-only
    empty_scope = None
    for s in sample[:25]:
        for fy in range(1993, 2021):
            if not orig_retrieve("employees and human capital", k=1, cik=s["cik"], fiscal_year=fy):
                empty_scope = (s["cik"], fy)
                break
        if empty_scope:
            break
    spy["retrieve"].clear()

    client = TestClient(create_app(dependencies=deps, query_contract="confirmed_scope_v1"))
    results = []

    def task(cik, kind, **kw):
        t = {"company": {"cik": cik, "name": names[cik]}, "form": "10-K", "period": kw["period"], "task": {"kind": kind, **kw["body"]}}
        return t

    def prepare_execute(label, t, source=None):
        before = snap()
        prep = client.post("/query/prepare", json={"source_question": source, "task": t}).json()
        after_prep = snap()
        entry = {"label": label, "prepare_status": prep["status"], "prepare_backend_delta": {k: after_prep[k] - before[k] for k in ("retrieve_calls", "xbrl_calls", "provider_calls")}}
        if prep["status"] == "ready":
            r = client.post("/query/execute", json={"source_question": source, "task": t, "confirmation_digest": prep["confirmation_digest"]}).json()
            after = snap()
            entry.update(status=r["status"], reason_code=r["reason_code"], route=r["route"], citations=r["citations"][:5], scope_statement=r["scope_statement"],
                         execute_delta={k: after[k] - after_prep[k] for k in ("retrieve_calls", "xbrl_calls", "provider_calls")},
                         cache_hits_delta=after["cache"].get("hits", 0) - after_prep["cache"].get("hits", 0))
        results.append(entry)
        return entry

    fy_period = lambda y: {"mode": "fiscal_year", "fiscal_year": y}
    if narrative_cik is not None:
        t = task(narrative_cik, "narrative_summary", period=fy_period(narrative_fy), body={"topics": ["employees and human capital"]})
        e1 = prepare_execute("narrative_fy_first", t)
        e1["filters_seen"] = spy["retrieve"][-1:] if spy["retrieve"] else []
        prepare_execute("narrative_fy_cache_repeat", t)
        ta = task(narrative_cik, "narrative_summary", period={"mode": "any_available_year", "fiscal_year": None}, body={"topics": ["employees and human capital"]})
        e3 = prepare_execute("narrative_any_available_year", ta)
        e3["filters_seen"] = spy["retrieve"][-1:] if spy["retrieve"] else []
    if empty_scope is not None:
        tz = task(empty_scope[0], "narrative_summary", period=fy_period(empty_scope[1]), body={"topics": ["employees and human capital"]})
        ez = prepare_execute("narrative_zero_row_scope", tz)
        ez["scope_probed_empty"] = list(empty_scope)
        ez["filters_seen"] = spy["retrieve"][-1:]
    for tag in (basic, diluted, rev):
        if tag in tuples:
            cik, fy = tuples[tag]
            prepare_execute(f"xbrl_{tag}", task(cik, "xbrl_fact", period=fy_period(fy), body={"tag": tag}))
            results[-1]["expected_tuple"] = [cik, fy, tag]
            results[-1]["xbrl_tuples_seen"] = spy["xbrl"][-1:]

    # unconfirmed / unsupported requests must not touch any backend
    b0 = snap()
    unconf = []
    for q in ("What were total assets for fiscal year 2019?", "Q1 total assets FY2019 | other company", "Compare two companies"):
        unconf.append(client.post("/query", json={"question": q}).json()["reason_code"])
    unconf.append(client.post("/query/execute", json={"source_question": None, "task": task(narrative_cik or 1, "narrative_summary", period=fy_period(2019), body={"topics": ["x"]})}).json()["reason_code"])
    unconf.append(client.post("/query/execute", json={"source_question": None, "task": {"bogus": 1}, "confirmation_digest": "0" * 64}).json()["reason_code"])
    b1 = snap()
    rep = {
        "schema": "group3_b7i_confirmed_scope_smoke/v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evidence_status": "bounded real-asset smoke; fake generation provider; NOT a quality, SLA, cloud or release result",
        "dense_runtime": getattr(deps, "dense_runtime", None), "narrative_registrant": [narrative_cik, narrative_fy],
        "provider_class": type(deps.generator.provider).__name__, "scenarios": results,
        "unconfirmed_requests": {"codes": unconf, "backend_delta": {k: b1[k] - b0[k] for k in ("retrieve_calls", "xbrl_calls", "provider_calls")}},
        "totals": snap(), "safety": {"real_provider_calls": 0, "network_generation": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0},
    }
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"narrative": rep["narrative_registrant"], "unconfirmed": rep["unconfirmed_requests"], "totals": rep["totals"]}, default=str))
    for e in results:
        print(e["label"], e.get("status"), e.get("reason_code"), e.get("execute_delta"), e.get("cache_hits_delta"))
    close = getattr(deps, "close", None)
    if close:
        close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Group 3 Task 3.2 (Gate B) real local smoke: live /query -> scope policy ->
Qwen3 production retriever -> frozen 10,487,096-row LanceDB table, with a
deterministic FAKE provider (no OpenRouter, AWS, SEC network or protected
TEST). Spies on the real retriever to prove cik/fiscal_year reached it, and
never runs an unscoped scan (refused by policy; the Gate A 33 s figure is
cited, not re-measured).

Writes results/group3_gate_b_live_metadata_smoke.json.
"""

from __future__ import annotations

import json
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = REPO_ROOT / "results" / "group3_gate_b_live_metadata_smoke.json"
CANDIDATE_NAMES = ("APPLE INC.", "MICROSOFT CORP", "INTEL CORP", "EXXON MOBIL CORP", "BOEING CO", "WALMART INC.")
_CHUNK_RE = re.compile(r"[\w.\-]+::chunk\d+")


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 1)


def main() -> None:
    import src.api.dependencies as deps_module
    from fastapi.testclient import TestClient
    from src.api.app import create_app
    from src.config import get_settings
    from src.generation.provider import ProviderResponse

    class _FakeProvider:
        def generate(self, request):
            ids = _CHUNK_RE.findall(request.user_prompt)
            cite = f" [{ids[0]}]" if ids else ""
            return ProviderResponse(
                text="Deterministic fake answer for the Gate B smoke." + cite, requested_model="fake/model",
                response_model="fake/model", provider_name="fake", response_provider=None, prompt_tokens=1,
                completion_tokens=1, total_tokens=2, temperature_requested=request.temperature, latency_ms=0.1)

    deps_module.get_generation_provider = lambda settings: _FakeProvider()
    settings = get_settings()
    report: dict = {"created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False,
                               "unscoped_scans_run": 0}}

    t0 = time.perf_counter()
    deps = deps_module.build_production_dependencies(settings)
    report["app_startup_s"] = round(time.perf_counter() - t0, 2)
    cfg = deps.status_snapshot()["config"]
    report["config"] = {k: cfg.get(k) for k in (
        "dense_retriever_mode", "embedding_model", "embedding_model_revision", "embedding_dimension",
        "dense_index_row_count", "metadata_scope_routing", "unscoped_dense_search")}
    try:
        import torch
        report["hardware"] = {"device": settings.device, "cuda": bool(torch.cuda.is_available()),
                              "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    except Exception:  # noqa: BLE001
        report["hardware"] = {"device": settings.device}

    # ---- spy on the REAL base retriever (inside the cache wrapper) ----
    base = deps.generator._retriever._retriever
    log: list[dict] = []
    real_retrieve, real_encode = base.retrieve, base._encode_fn
    enc_ms: list[float] = []

    def spy_encode(*a, **k):
        t = time.perf_counter()
        out = real_encode(*a, **k)
        enc_ms.append(_ms(t))
        return out

    def spy_retrieve(question, k=5, **filters):
        enc_ms.clear()
        t = time.perf_counter()
        out = real_retrieve(question, k=k, **filters)
        log.append({"filters": dict(filters), "total_ms": _ms(t), "embed_ms": enc_ms[-1] if enc_ms else None,
                    "predicate": base.last_stats.predicate if base.last_stats else None,
                    "result_ciks": sorted({r.cik for r in out}), "result_years": sorted({r.fiscal_year for r in out})})
        return out

    base._encode_fn, base.retrieve = spy_encode, spy_retrieve
    # CachedRetriever calls self._retriever.retrieve -> the spy (instance attribute shadows method)

    # ---- pick real, present companies from the gazetteer + index ----
    table = deps._lancedb_table
    entries = {n: c for n, c in deps.gazetteer.entries()}
    picks = []
    for name in CANDIDATE_NAMES:
        cik = entries.get(name.upper())
        if cik is None:
            continue
        rows = table.search().where(f"cik = {int(cik)}").select(["fiscal_year"]).limit(3000).to_arrow()
        years = sorted({y for y in rows.column("fiscal_year").to_pylist()})
        if years:
            picks.append({"name": name, "cik": cik, "years": years})
    report["companies"] = [{"name": p["name"], "cik": p["cik"], "year_range": [p["years"][0], p["years"][-1]]} for p in picks]
    if not picks:
        report["status"] = "BLOCKED: no candidate company present in gazetteer+index"
        OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        raise SystemExit(report["status"])

    # understanding-only timing (pure CPU, per request)
    q0 = f"What does {picks[0]['name']} say about competition in its FY{picks[0]['years'][-1]} 10-K?"
    n = 50
    t0 = time.perf_counter()
    for _ in range(n):
        deps.scope_policy.decide(q0)
    report["query_understanding_ms_mean"] = round((time.perf_counter() - t0) * 1000 / n, 3)
    report["gazetteer_entries"] = len(entries)

    runs = []
    with TestClient(create_app(dependencies=deps)) as client:
        report["status_scope_fields"] = {k: client.get("/status").json()["config"].get(k)
                                         for k in ("metadata_scope_routing", "unscoped_dense_search")}

        def post(question, expect_filters, label):
            log.clear()
            t = time.perf_counter()
            resp = client.post("/query", json={"question": question})
            total = _ms(t)
            body = resp.json()
            row = {"label": label, "http": resp.status_code, "status": body.get("status"), "route": body.get("route"),
                   "reason_code": body.get("reason_code"), "citations": body.get("citations"),
                   "end_to_end_ms": total, "retrieve_calls": list(log)}
            if expect_filters is not None:
                ok = (len(log) == 1 and log[0]["filters"] == expect_filters
                      and set(log[0]["result_ciks"]) <= {expect_filters["cik"]}
                      and ("fiscal_year" not in expect_filters or set(log[0]["result_years"]) == {expect_filters["fiscal_year"]})
                      and log[0]["predicate"] is not None)
                row["filter_assertion_passed"] = ok
            runs.append(row)
            return row

        for p in picks[:3]:
            y = p["years"][-1]
            for expect, text in (
                ({"cik": p["cik"], "fiscal_year": y}, f"What does {p['name']} say about competition in its FY{y} 10-K?"),
                ({"cik": p["cik"]}, f"What risks does {p['name']} describe in its annual reports?"),
            ):
                post(text, expect, "cold_or_miss")
                hit = post(text, None, "cache_hit_repeat")
                hit["retrieve_calls_on_hit"] = len(hit["retrieve_calls"])  # 0 => served from cache

        # refusal paths: none may reach the retriever (no scan)
        a, b = picks[0]["name"], (picks[1]["name"] if len(picks) > 1 else picks[0]["name"])
        for label, q in (
            ("refuse_unscoped", "What are common cybersecurity risk factors described by companies?"),
            ("refuse_multi_company", f"Compare competition risk factors of {a} and {b}"),
            ("refuse_multi_year", f"{a} risk factors FY{picks[0]['years'][-1]} vs FY{picks[0]['years'][0]}"),
            ("refuse_unsupported_form", f"{a} competition risks in its 10-Q"),
            ("refuse_year_outside_corpus", f"{a} competition risk factors FY2025"),
        ):
            row = post(q, None, label)
            row["retriever_untouched"] = not row["retrieve_calls"]

    report["runs"] = runs
    scoped = [r for r in runs if r.get("filter_assertion_passed") is not None]
    misses = [r for r in scoped if r["label"] == "cold_or_miss"]
    report["summary"] = {
        "scoped_requests": len(scoped),
        "filter_assertions_passed": sum(1 for r in scoped if r["filter_assertion_passed"]),
        "refusals_reaching_retriever": sum(1 for r in runs if r["label"].startswith("refuse") and r["retrieve_calls"]),
        "cache_hit_requests_with_zero_retrieves": sum(
            1 for r in runs if r["label"] == "cache_hit_repeat" and r.get("retrieve_calls_on_hit") == 0),
        "miss_end_to_end_ms": [r["end_to_end_ms"] for r in misses],
        "miss_end_to_end_ms_median": statistics.median(r["end_to_end_ms"] for r in misses),
        "hit_end_to_end_ms": [r["end_to_end_ms"] for r in runs if r["label"] == "cache_hit_repeat"],
        "scoped_retrieve_total_ms": [c["total_ms"] for r in misses for c in r["retrieve_calls"]],
        "scoped_embed_ms": [c["embed_ms"] for r in misses for c in r["retrieve_calls"]],
        "note": ("Sample sizes are tiny (single digits); only raw values and a median are reported, no p95. "
                 "First request is cold (CUDA/Lance warm-up). Component times are local, not an SLA. "
                 "The ~33 s unscoped exact scan is Gate A's recorded measurement and was NOT re-run."),
    }
    s = report["summary"]
    ok = (s["filter_assertions_passed"] == s["scoped_requests"] and s["refusals_reaching_retriever"] == 0
          and all(r["status"] == "answered" and r["citations"] for r in scoped if r["label"] == "cold_or_miss"))
    report["gate_b_smoke"] = "PASS" if ok else "FAIL"
    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"gate_b_smoke": report["gate_b_smoke"], "summary": s}, indent=2))


if __name__ == "__main__":
    main()

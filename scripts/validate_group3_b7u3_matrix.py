"""B7u3 route-by-route behaviour matrix. Fake backends and in-process TestClient only; no network, no live provider, no protected TEST.

    python scripts/validate_group3_b7u3_matrix.py pre_patch   # characterise the CURRENT behaviour (run before any change)
    python scripts/validate_group3_b7u3_matrix.py post_patch  # same cases against the request boundary

Appends one JSON object per line to results/group3_b7u3_request_boundary_cases.jsonl (append-only; earlier phases are never rewritten).
Counters come from per-case fresh spy backends owned by the harness, never from accumulated totals. Each case builds its own app."""

from __future__ import annotations

import inspect
import json
import sys
import threading
import types
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from src.api.app import create_app  # noqa: E402
from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy  # noqa: E402
from src.generation.minimal import MinimalGenerator  # noqa: E402
from src.retrieval.cache import CachedRetriever, ExactRetrievalCache  # noqa: E402
from src.router.concepts import ConceptResolver  # noqa: E402
from src.router.rules import CompanyGazetteer  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402
from tests.test_confirmed_query_api import PAIRS, REG, Provider, Retriever, Xbrl, narrative, row  # noqa: E402

OUT = ROOT / "results" / "group3_b7u3_request_boundary_cases.jsonl"
HOST = "127.0.0.1:8000"
SUPPORTS_BOUNDARY = "request_boundary" in inspect.signature(create_app).parameters
LEGACY_Q = "What did ACME CORP disclose about employees and human capital in fiscal 2019?"


def build(mode: str, provider_text=None, **app_kw):
    gaz = CompanyGazetteer.from_pairs(PAIRS)
    retr = Retriever([row(1), row(2, fy=2018), row(3, fy=2020), row(4, cik=600)])
    cache = ExactRetrievalCache(enabled=True, max_entries=16, ttl_seconds=600)
    prov, xb = Provider(provider_text), Xbrl()
    ext = QueryUnderstandingExtractor(gaz, REG, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW)
    deps = types.SimpleNamespace(generator=MinimalGenerator(CachedRetriever(retr, cache=cache, static_identity={"index": "x", "model": "m"}), prov), gazetteer=gaz, registry=REG,
                                 xbrl_index=xb, scope_policy=ScopePolicy(ext, filtering_supported=True), concept_resolver=ConceptResolver(REG),
                                 status_snapshot=lambda: {"dependencies": {"fake": True}, "config": {"generation_provider": "fake"}}, close=lambda: None)
    if SUPPORTS_BOUNDARY:
        app_kw.setdefault("request_boundary", "enforce")
    app = create_app(dependencies=deps, query_contract="confirmed_scope_v1" if mode == "confirmed" else "legacy", **app_kw)
    client = TestClient(app, base_url=f"http://{HOST}", client=("127.0.0.1", 50000), raise_server_exceptions=False)   # an unhandled server error is data (a 500), not a crash
    return types.SimpleNamespace(app=app, client=client, retr=retr, prov=prov, xbrl=xb, cache=cache)


class Env:
    def __init__(self, mode, **kw):
        self.mode, self.b, self.token = mode, build(mode, **kw), None
        if SUPPORTS_BOUNDARY:
            r = self.b.client.post("/session", headers={"Origin": f"http://{HOST}"})
            self.token = r.json().get("token") if r.status_code == 200 else None

    def headers(self, auth=True, host=HOST, origin=None, ctype="application/json", extra=None):
        h = {"Host": host}
        if ctype is not None:
            h["Content-Type"] = ctype
        if origin is not None:
            h["Origin"] = origin
        if auth and self.token:
            h["X-Session-Token"] = self.token
        h.update(extra or {})
        return h

    def prepare(self, task, auth=True):
        r = self.b.client.post("/query/prepare", content=json.dumps({"source_question": None, "task": task}), headers=self.headers(auth))
        j = r.json()
        return j.get("confirmation_digest"), {k: v for k, v in r.headers.items() if k.lower() == "x-plan-id"}, r

    def counters(self):
        st = self.b.cache.stats()
        return {"dense": len(self.b.retr.calls), "xbrl": len(self.b.xbrl.calls), "provider": self.b.prov.calls, "cache_stores": st["stores"], "cache_hits": st["hits"], "cache_misses": st["misses"]}


def legacy_body():
    return json.dumps({"question": LEGACY_Q}).encode()


def exec_body(digest, task=None):
    return json.dumps({"source_question": None, "task": task or narrative(), "confirmation_digest": digest}).encode()


def summarize(resp):
    try:
        j = resp.json()
    except Exception:
        return {"unparsable": resp.text[:60]}
    if not isinstance(j, dict):
        return {"json_type": type(j).__name__}
    return {k: j.get(k) for k in ("status", "reason_code", "error", "route") if k in j} | ({"detail": j["detail"]} if "detail" in j and not isinstance(j["detail"], list) else {})


RECORDS = []


def record(phase, case, mode, route, request, resp, env, extra=None):
    c = env.counters()
    touched = any(c[k] for k in ("dense", "xbrl", "provider", "cache_stores", "cache_hits", "cache_misses"))
    RECORDS.append({"phase": phase, "case_id": case, "mode": mode, "route": route, "request": request, "http_status": resp.status_code if resp is not None else None,
                    "response": summarize(resp) if resp is not None else None, "counters": c, "backend_touched": touched, **(extra or {})})


def run(phase):
    # ------------------------------------------------------------------ transport dimension (authorised client, otherwise valid body)
    ctypes = [("json", "application/json"), ("json_utf8", "application/json; charset=utf-8"), ("json_latin1", "application/json; charset=latin-1"),
              ("text_plain", "text/plain"), ("form_urlencoded", "application/x-www-form-urlencoded"), ("multipart", "multipart/form-data; boundary=x"),
              ("missing", None), ("json_lookalike", "application/jsonx"), ("json_param_junk", "application/json; foo=bar")]
    for mode in ("legacy", "confirmed"):
        for tag, ct in ctypes:
            for route in (["/query"] + (["/query/prepare", "/query/execute"] if mode == "confirmed" else [])):
                e = Env(mode)
                digest, plan_h, _ = (e.prepare(narrative()) if route == "/query/execute" else (None, {}, None))
                before = e.counters() if route == "/query/execute" else None
                body = exec_body(digest) if route == "/query/execute" else (json.dumps({"source_question": None, "task": narrative()}).encode() if route == "/query/prepare" else legacy_body())
                if route == "/query/execute":
                    e.b.retr.calls.clear(); e.b.prov.calls = 0                                       # counters isolate the execute request itself
                r = e.b.client.post(route, content=body, headers=e.headers(ctype=ct, extra=plan_h))
                record(phase, f"ctype:{tag}", mode, route, {"content_type": ct}, r, e)
    # origin / host
    for mode in ("legacy", "confirmed"):
        for tag, origin, host in [("origin_same", f"http://{HOST}", HOST), ("origin_untrusted", "https://untrusted.invalid", HOST), ("origin_null", "null", HOST),
                                  ("origin_absent", None, HOST), ("host_localhost", None, "localhost:8000"), ("host_ipv6", None, "[::1]:8000"),
                                  ("host_evil", None, "evil.invalid"), ("host_evil_with_matching_origin", "http://evil.invalid", "evil.invalid"),
                                  ("host_testserver", None, "testserver")]:
            e = Env(mode)
            r = e.b.client.post("/query", content=legacy_body(), headers=e.headers(host=host, origin=origin))
            record(phase, tag, mode, "/query", {"origin": origin, "host": host}, r, e)
    e = Env("confirmed")
    r = e.b.client.options("/query/execute", headers={"Host": HOST, "Origin": "https://untrusted.invalid", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-session-token,content-type"})
    record(phase, "preflight_untrusted", "confirmed", "/query/execute", {"method": "OPTIONS"}, r, e, {"acao_header": r.headers.get("access-control-allow-origin")})
    # bodies
    big_pad = "a" * 200_000
    bodies = [("oversized_200k", json.dumps({"question": big_pad}).encode()), ("malformed", b'{"question": '), ("invalid_utf8", b'{"question": "\xff\xfe"}'), ("bom", b"\xef\xbb\xbf" + legacy_body()),
              ("top_level_list", b"[1,2]"), ("top_level_primitive", b"42"), ("empty", b""), ("nan", b'{"question": NaN}'), ("dup_top", b'{"question": "x", "question": "y"}'),
              ("dup_nested", b'{"question": "x", "k": {"a": 1, "a": 2}}'), ("deep_nesting_5000", b"[" * 5000 + b"]" * 5000), ("unknown_field", json.dumps({"question": LEGACY_Q, "extra": 1}).encode())]
    for mode in ("legacy", "confirmed"):
        for tag, body in bodies:
            e = Env(mode)
            r = e.b.client.post("/query", content=body, headers=e.headers())
            record(phase, f"body:{tag}", mode, "/query", {"bytes": len(body)}, r, e)
    for tag, body in [("oversized_200k", json.dumps({"source_question": big_pad, "task": narrative()}).encode()), ("malformed", b"{"), ("dup_top_task", b'{"task": {}, "task": ' + json.dumps(narrative()).encode() + b"}"),
                      ("dup_nested_cik", json.dumps(narrative()).replace('"cik": 111', '"cik": 5, "cik": 111').encode().join([b'{"task": ', b'}'])), ("top_level_list", b"[]"), ("deep_nesting_5000", b"[" * 5000 + b"]" * 5000),
                      ("bool_cik", json.dumps({"task": narrative(cik=True)}).encode()), ("unknown_field", b'{"task": {}, "zzz": 1}')]:
        for route in ("/query/prepare", "/query/execute"):
            e = Env("confirmed")
            r = e.b.client.post(route, content=body, headers=e.headers())
            record(phase, f"body:{tag}", "confirmed", route, {"bytes": len(body)}, r, e)
    # ------------------------------------------------------------------ authority / session / plan dimension
    if SUPPORTS_BOUNDARY:
        for tag, hdr in [("no_token", {"auth": False}), ("bad_token", {"auth": False, "extra": {"X-Session-Token": "nope"}}), ("empty_token", {"auth": False, "extra": {"X-Session-Token": ""}})]:
            for mode in ("legacy", "confirmed"):
                e = Env(mode)
                r = e.b.client.post("/query", content=legacy_body(), headers=e.headers(**hdr))
                record(phase, f"session:{tag}", mode, "/query", {}, r, e)
    else:
        for mode in ("legacy", "confirmed"):
            e = Env(mode)
            r = e.b.client.post("/query", content=legacy_body(), headers=e.headers(auth=False))
            record(phase, "session:none_required", mode, "/query", {}, r, e)
    # confirmed: execute without prepare / foreign instance / forged / replay
    e = Env("confirmed"); other = Env("confirmed")
    foreign_digest, foreign_plan, _ = other.prepare(narrative())
    r = e.b.client.post("/query/execute", content=exec_body(foreign_digest), headers=e.headers(extra=foreign_plan))
    record(phase, "execute:digest_and_plan_from_other_instance", "confirmed", "/query/execute", {}, r, e)
    e = Env("confirmed"); d, _, _ = e.prepare(narrative())
    r = e.b.client.post("/query/execute", content=exec_body(d), headers=e.headers())
    record(phase, "execute:digest_without_plan_id", "confirmed", "/query/execute", {}, r, e)
    e = Env("confirmed")
    r = e.b.client.post("/query/execute", content=exec_body("0" * 64), headers=e.headers())
    record(phase, "execute:forged_digest_no_prepare", "confirmed", "/query/execute", {}, r, e)
    e = Env("confirmed"); d, ph, _ = e.prepare(narrative())
    r = e.b.client.post("/query/execute", content=exec_body(d, narrative(fy=2018)), headers=e.headers(extra=ph))
    record(phase, "execute:edited_task_stale_digest", "confirmed", "/query/execute", {}, r, e)
    e = Env("confirmed"); d, ph, _ = e.prepare(narrative())
    outs = [e.b.client.post("/query/execute", content=exec_body(d), headers=e.headers(extra=ph)) for _ in range(3)]
    record(phase, "execute:sequential_replay_x3", "confirmed", "/query/execute", {"statuses": [summarize(o).get("status") for o in outs]}, outs[-1], e, {"provider_calls": e.b.prov.calls})
    e = Env("confirmed"); d, ph, _ = e.prepare(narrative())
    res, gate = [None, None], threading.Barrier(2)

    def fire(i):
        gate.wait(timeout=10)
        res[i] = e.b.client.post("/query/execute", content=exec_body(d), headers=e.headers(extra=ph))
    ts = [threading.Thread(target=fire, args=(i,)) for i in range(2)]
    [t.start() for t in ts]; [t.join(timeout=30) for t in ts]
    record(phase, "execute:concurrent_x2", "confirmed", "/query/execute", {"statuses": [summarize(x).get("status") if x is not None else None for x in res]}, res[0], e, {"provider_calls": e.b.prov.calls})
    # prepare side-effect freedom
    e = Env("confirmed")
    d, ph, r = e.prepare(narrative())
    record(phase, "prepare:side_effect_free", "confirmed", "/query/prepare", {}, r, e)
    # legacy happy path
    e = Env("legacy")
    r = e.b.client.post("/query", content=legacy_body(), headers=e.headers())
    record(phase, "legacy:authorised_happy_path", "legacy", "/query", {}, r, e)


if __name__ == "__main__":
    phase = sys.argv[1]
    assert phase in ("pre_patch", "post_patch"), phase
    if phase == "post_patch":
        assert SUPPORTS_BOUNDARY, "request_boundary not implemented"
    run(phase)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(OUT, "a", encoding="utf-8", newline="\n") as f:
        for r in RECORDS:
            f.write(json.dumps({"captured_utc": stamp, **r}, ensure_ascii=True, sort_keys=True) + "\n")
    touched = sum(r["backend_touched"] for r in RECORDS)
    print(f"{phase}: {len(RECORDS)} cases appended; backend touched in {touched}")

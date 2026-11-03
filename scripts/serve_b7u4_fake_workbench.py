"""B7u4 owned, loopback-only, fake-backend server for real-browser verification of the workbench. Fake retriever / XBRL / provider and a SYNTHETIC catalogue and
inventory only; no model, index, network or paid call.

    python scripts/serve_b7u4_fake_workbench.py [--mode workbench_v1|confirmed_scope_v1] [--port 8100] [--control-port 8101]
                                                [--stale-inventory] [--static DIR]

The app is an ordinary `create_app(...)` call (request boundary left at its DEFAULT, i.e. enforced). Control and counters are on a SEPARATE port so the app under test
is untouched: GET /counters, GET /trace; POST /reset, /mode?provider=normal|boom|slow|emoji|uncited|cited_short, /delay?prepare=<ms>, /release.
`--static DIR` serves a (mutated) copy of src/api/static for harness-mutant runs. Session tokens and request bodies are never recorded."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

import src.api.app as app_module  # noqa: E402
from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy  # noqa: E402
from src.api.workbench_catalogue import WorkbenchCatalogue  # noqa: E402
from src.generation.minimal import MinimalGenerator  # noqa: E402
from src.generation.provider import GenerationError  # noqa: E402
from src.retrieval.cache import CachedRetriever, ExactRetrievalCache  # noqa: E402
from src.router.concepts import ConceptResolver  # noqa: E402
from src.router.rules import CompanyGazetteer  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402
from tests.test_b7u4_workbench_contract import IDENT, VERSION, catalogue_doc, inventory_doc  # noqa: E402
from tests.test_confirmed_query_api import BASIC, PAIRS, REG, Provider, Retriever, Xbrl, row  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="workbench_v1")
ap.add_argument("--port", type=int, default=8100)
ap.add_argument("--control-port", type=int, default=8101)
ap.add_argument("--stale-inventory", action="store_true")
ap.add_argument("--static", default=None)
ARGS = ap.parse_args()
if ARGS.static:
    app_module.STATIC_DIR = Path(ARGS.static).resolve()            # BEFORE create_app: the mount and the SPA route read this constant

LOCK = threading.Lock()
TRACE: list[dict] = []
STATE = {"provider": "normal", "entered": 0, "prepare_delay_ms": 0}
RELEASE = threading.Event()
TEXTS = {"emoji": "\U0001F600", "uncited": "The registrant describes its workforce.", "cited_short": "42 [d1.htm::chunk1]"}


class ModeProvider(Provider):
    def generate(self, request):
        with LOCK:
            STATE["entered"] += 1
            mode = STATE["provider"]
        if mode == "boom":
            self.calls += 1
            raise GenerationError("fake provider down")
        if mode == "slow":
            RELEASE.wait(60)
        if mode in TEXTS:
            self.text = TEXTS[mode]
        else:
            self.text = None
        return super().generate(request)


retr = Retriever([row(1), row(2, fy=2018), row(3, fy=2020), row(4, cik=600), row(5, cik=301), row(6, cik=302)])
cache = ExactRetrievalCache(enabled=True, max_entries=16, ttl_seconds=600)
prov = ModeProvider()
xb = Xbrl({(111, 2019, BASIC): 1.5})
gaz = CompanyGazetteer.from_pairs(PAIRS)
ext = QueryUnderstandingExtractor(gaz, REG, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW)
deps = types.SimpleNamespace(generator=MinimalGenerator(CachedRetriever(retr, cache=cache, static_identity={"index": "x", "model": "m"}), prov), gazetteer=gaz, registry=REG,
                             xbrl_index=xb, scope_policy=ScopePolicy(ext, filtering_supported=True), concept_resolver=ConceptResolver(REG),
                             status_snapshot=lambda: {"dependencies": {"fake": True}, "config": {"generation_provider": "fake"}}, close=lambda: None)
catalogue = WorkbenchCatalogue.from_documents(catalogue_doc(extra_ciks=(9001,)), inventory_doc(),
                                              identity_probe=lambda: {"index_identity_hash": IDENT, "table_version": VERSION + (1 if ARGS.stale_inventory else 0)},
                                              known_ciks={c for _n, c in PAIRS})
app = app_module.create_app(dependencies=deps, query_contract=ARGS.mode, workbench_catalogue=catalogue)       # request_boundary NOT passed: the default enforces
assert app.state.request_boundary is not None


def counters():
    st = cache.stats()
    return {"dense": len(retr.calls), "xbrl": len(xb.calls), "provider_completed": prov.calls, "provider_entered": STATE["entered"], "cache_stores": st["stores"],
            "cache_hits": st["hits"], "cache_misses": st["misses"], "provider_mode": STATE["provider"], "plans": app.state.request_boundary.plans.snapshot(),
            "dense_filters": [dict(f) for _, f in retr.calls], "xbrl_calls": [list(c) for c in xb.calls]}


class Recorder:
    """Outer ASGI wrapper: request metadata (never the token or body) and the response status for every API request; optional prepare delay."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        h = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}
        rec = {"seq": len(TRACE) + 1, "method": scope["method"], "path": scope["path"], "host": h.get("host"), "origin": h.get("origin"), "content_type": h.get("content-type"),
               "has_token": "x-session-token" in h, "has_plan": "x-plan-id" in h, "sec_fetch_site": h.get("sec-fetch-site"), "peer": (scope.get("client") or [None])[0],
               "before": {k: v for k, v in counters().items() if k in ("dense", "xbrl", "provider_entered")}}
        if scope["path"] == "/query/prepare" and STATE["prepare_delay_ms"]:
            await asyncio.sleep(STATE["prepare_delay_ms"] / 1000)

        async def snd(msg):
            if msg["type"] == "http.response.start":
                rec["status"] = msg["status"]
                rec["replay"] = next((v.decode() for k, v in msg["headers"] if k.decode().lower() == "x-execution-replay"), None)
            await send(msg)
        try:
            await self.inner(scope, receive, snd)
        finally:
            after = counters()
            rec["delta"] = {k: after[k] - rec["before"][k] for k in rec["before"]}
            if scope["path"] not in ("/health", "/status") and not scope["path"].endswith((".js", ".css", ".ico", ".png", ".svg")) and scope["path"] != "/":
                TRACE.append(rec)


class Control(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        self._send(counters() if u.path == "/counters" else TRACE if u.path == "/trace" else {"error": "not found"}, 200 if u.path in ("/counters", "/trace") else 404)

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/reset":
            TRACE.clear(); cache.clear(reset_stats=True); retr.calls.clear(); xb.calls.clear(); prov.calls = 0; STATE.update(entered=0, prepare_delay_ms=0, provider="normal"); RELEASE.clear()
            self._send(counters())
        elif u.path == "/mode":
            STATE["provider"] = q.get("provider", ["normal"])[0]; RELEASE.clear(); self._send(counters())
        elif u.path == "/delay":
            STATE["prepare_delay_ms"] = int(q.get("prepare", ["0"])[0]); self._send(counters())
        elif u.path == "/release":
            RELEASE.set(); self._send({"released": True})
        else:
            self._send({"error": "not found"}, 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", ARGS.control_port), Control)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"B7u4 fake workbench: mode={ARGS.mode} stale_inventory={ARGS.stale_inventory} static={app_module.STATIC_DIR} app=http://127.0.0.1:{ARGS.port} control=http://127.0.0.1:{ARGS.control_port}", flush=True)
    uvicorn.run(Recorder(app), host="127.0.0.1", port=ARGS.port, workers=1, proxy_headers=False, server_header=False, log_level="warning")

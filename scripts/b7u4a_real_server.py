"""B7u4a: the REAL opt-in workbench app on loopback, assembled through its normal lifespan against the REAL local index and `data/xbrl.duckdb` (read-only), with a deterministic fake
generation provider. Same shape as `python -m src.api.local_server` (uvicorn, one worker, main-thread lifespan, boundary enforced), plus a SEPARATE control port for counters.

    python scripts/b7u4a_real_server.py [--mode workbench_v1|confirmed_scope_v1|legacy] [--port 8130] [--control-port 8131] [--inventory PATH]
                                        [--break none|table_unreachable|table_missing|runtime_identity_missing|runtime_identity_differs]

REAL: create_app(dependencies=None) lifespan -> build_production_dependencies() (frozen config/summary identity, open_production_table, validate_production_table, xbrl gazetteer,
XbrlFactIndex), request boundary, catalogue + inventory files. STUBBED: Qwen model loader, the 1-row vector smoke lookup, the retriever's encode/search (scoped spy returning fixed rows),
the generation provider (no paid/network call). `--break` edits the already-built real dependencies to simulate an unreachable/missing index handle or runtime identity."""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import uvicorn  # noqa: E402

import src.api.app as app_module  # noqa: E402
import src.api.dependencies as dep_module  # noqa: E402
from tests.test_confirmed_query_api import Provider, row  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="workbench_v1")
ap.add_argument("--port", type=int, default=8130)
ap.add_argument("--control-port", type=int, default=8131)
ap.add_argument("--inventory", default=None)
ap.add_argument("--break", dest="brk", default="none")
ARGS = ap.parse_args()

CALLS = {"dense": [], "xbrl": [], "provider": 0}
LOCK = threading.Lock()


class SpyRetriever:
    def __init__(self, spec, model, table, **kw):
        pass

    def retrieve(self, question, k=5, *, cik=None, fiscal_year=None, **_):
        with LOCK:
            CALLS["dense"].append({"cik": cik, "fiscal_year": fiscal_year})
        if cik is None:
            return []
        return [row(1, cik=cik, fy=fiscal_year if fiscal_year is not None else 2019)]


class CountingProvider(Provider):
    def generate(self, request):
        with LOCK:
            CALLS["provider"] += 1
        return super().generate(request)


class Broken:
    @property
    def version(self):
        raise OSError("index unreachable")

    def count_rows(self):
        raise OSError("index unreachable")


PROVIDER = CountingProvider()
_orig_build = dep_module.build_production_dependencies
LIVE = {}


def build(settings=None):
    deps = _orig_build(settings)
    # real facts captured from the app's own handle (version is a property of the opened table)
    LIVE.update(table_version=getattr(deps._lancedb_table, "version", None), identity=(deps.dense_runtime or {}).get("dense_index_identity_hash"),
                row_count=deps._lancedb_table.count_rows())
    orig_lookup = deps.xbrl_index.lookup

    def counted(**kw):
        with LOCK:
            CALLS["xbrl"].append({k: kw.get(k) for k in ("cik", "fiscal_year", "tag")})
        return orig_lookup(**kw)
    deps.xbrl_index.lookup = counted
    if ARGS.brk == "table_unreachable":
        deps._lancedb_table = Broken()
    elif ARGS.brk == "table_missing":
        deps._lancedb_table = None
    elif ARGS.brk == "runtime_identity_missing":
        deps.dense_runtime = {}
    elif ARGS.brk == "runtime_identity_differs":
        deps.dense_runtime = {**deps.dense_runtime, "dense_index_identity_hash": "d" * 64}
    return deps


class Control(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/counters":
            with LOCK:
                body = {"dense": list(CALLS["dense"]), "xbrl": list(CALLS["xbrl"]), "provider": CALLS["provider"], "live": dict(LIVE), "break": ARGS.brk}
        elif u.path == "/reset":
            with LOCK:
                CALLS["dense"].clear(); CALLS["xbrl"].clear(); CALLS["provider"] = 0
            body = {"ok": True}
        else:
            self.send_response(404); self.end_headers(); return
        data = json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", ARGS.control_port), Control).serve_forever, daemon=True).start()
    patches = [
        mock.patch.object(dep_module, "load_embedding_model", lambda *a, **k: object()),
        mock.patch.object(dep_module, "smoke_lookup", lambda table, **k: {"cik": None, "fiscal_year": None, "self_distance": 0.0}),
        mock.patch.object(dep_module, "ProductionDenseRetriever", SpyRetriever),
        mock.patch.object(dep_module, "get_generation_provider", lambda settings: PROVIDER),
        mock.patch.object(dep_module, "build_production_dependencies", build),
    ]
    if ARGS.inventory:
        patches.append(mock.patch.object(app_module, "INVENTORY_PATH", Path(ARGS.inventory)))
    for p in patches:
        p.start()
    app = app_module.create_app(dependencies=None, query_contract=ARGS.mode, request_boundary="enforce")
    assert app.state.request_boundary is not None
    print(f"B7u4a real-index app: mode={ARGS.mode} break={ARGS.brk} app=http://127.0.0.1:{ARGS.port} control=http://127.0.0.1:{ARGS.control_port}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=ARGS.port, workers=1, proxy_headers=False, server_header=False, log_level="warning")

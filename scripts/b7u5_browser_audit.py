"""B7u5 Track T2: real-Chrome audit of the opt-in workbench (plus confirmed_scope_v1 and legacy restrictions), developer-side and NOT independent.

    python scripts/b7u5_browser_audit.py [--only workbench|stale|confirmed|legacy] [--label NAME]

* Instrument: the existing, unmodified `scripts/b7u4_browser.py` classes (isolated headless Chrome profile over the DevTools Protocol; REAL mouse/keyboard events; measured viewport; bounded
  state/network waits) against the owned loopback fake backend `scripts/serve_b7u4_fake_workbench.py` (fake generation, fake scoped retrieval, synthetic catalogue; no provider, no network).
* New scenarios here: X1 focus stays on the user's control; X2 server restart / session loss; X3 cross-origin delivery vs acceptance vs readability from a hostile page on another loopback
  origin; X4 reordered preview responses; M1 mobile drawer at a MEASURED 390 px. A requested width that is not measured is NOT RUN, never PASS.
* The scenario matrix, expectations and candidate hash are frozen in configs/group3_b7u5_audit_manifest.json BEFORE the first scored run. Raw records are APPENDED to
  results/group3_b7u5_browser_traces.jsonl (valid JSONL); nothing in earlier B7u4/B7u4a evidence is touched. Waits are polls on state or network completion, never sleeps used as an oracle
  (the only sleeps are rate pacing under the 20-sessions/min boundary limit)."""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import b7u4_browser as b  # noqa: E402
import b7u4a_confirmed_trials as t4a  # noqa: E402

OUT = ROOT / "results" / "group3_b7u5_browser_traces.jsonl"
MANIFEST = ROOT / "configs" / "group3_b7u5_audit_manifest.json"
ATTACK_PORT = 8295
b.KEYS["Escape"] = dict(key="Escape", code="Escape", windowsVirtualKeyCode=27)

SUITES = {
    "workbench": {"mode": "workbench_v1", "port": 8200, "stale": False, "scenarios": ["V0", "N1", "N2", "S1", "E1", "W4", "D1", "K1", "P1", "C1", "C2", "L1", "R1", "V1", "X1", "X4", "M1", "X2", "X3"]},
    "stale": {"mode": "workbench_v1", "port": 8210, "stale": True, "scenarios": ["C3"]},
    "confirmed": {"mode": "confirmed_scope_v1", "port": 8220, "stale": False, "scenarios": ["V0", "N1", "N2", "S1", "E1", "W4", "D1", "K1", "V1", "X1", "X4"]},
    "legacy": {"mode": "legacy", "port": 8230, "stale": False, "scenarios": ["G0"]},
}
EXTRA = {}


def extra(sid, name, expectation, viewport=(1280, 900)):
    def deco(fn):
        EXTRA[sid] = (name, expectation, viewport, fn)
        return fn
    return deco


@extra("X1", "focus stays on the control the user most recently selected", "after a delayed preview chain finishes the Company field still has focus and the typed digits")
def x1(ctx):
    t4a.trial_race(ctx, ctx.mode)


@extra("X4", "reordered preview responses", "a slow older Preview response arriving after a newer one cannot make the OLD draft runnable; Run executes exactly the newer scope")
def x4(ctx):
    b.load(ctx)
    b.fill(ctx, fy="2019")
    ctx.srv.post("/delay?prepare=1800")
    ctx.br.click("#scope-preview")                                  # preview of draft A (FY2019): response delayed
    ctx.br.type("#scope-year", "2018")                              # draft B
    ctx.srv.post("/delay?prepare=0")
    ctx.br.click("#scope-preview")                                  # preview of draft B: answers first
    ctx.check("newer preview made Run available", ctx.br.wait("!document.querySelector('#scope-run').disabled", 8))
    ctx.check("the older response arrived after the newer one (reordered)", b._poll(lambda: len([t for t in ctx.srv.trace() if t["path"] == "/query/prepare" and t.get("status") == 200]) >= 2, 10))
    ctx.br.wait("false", 0.4)
    ctx.check("Run is still enabled for the newer draft only", not b.state(ctx)["run_disabled"])
    ctx.check("the form still shows FY2018", b.state(ctx)["year"] == "2018", b.state(ctx)["year"])
    ctx.br.click("#scope-run")
    ctx.check("executed once", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .badge')", 8) and len(b.execute_requests(ctx)) == 1)
    ctx.check("backend filter is the NEWER scope {cik:111, fiscal_year:2018}", ctx.srv.counters()["dense_filters"] == [{"cik": 111, "fiscal_year": 2018}], ctx.srv.counters()["dense_filters"])


@extra("X2", "server restart / session loss and recovery", "after a restart the old plan cannot run (401, zero backend); the UI says nothing was run; a fresh Preview recovers and runs exactly once")
def x2(ctx):
    b.load(ctx)
    ctx.check("plan ready on the first server", b.preview_ready(ctx))
    mode, port, ctl = ctx.mode, ctx.srv.port, ctx.srv.control
    ctx.srv.stop()                                                 # sessions and plans live in process memory: a restart loses them
    ctx.srv = b.Server(mode=mode, port=port, control=ctl)
    ctx.srv.post("/reset")
    ctx.br.click("#scope-run")
    ctx.check("the old plan is refused with a visible 'nothing was run' message", ctx.br.wait("Array.from(document.querySelectorAll('#chat-messages .chat-msg')).some(m => /Nothing was run|session was reset/i.test(m.textContent))", 8),
              b.bubble_texts(ctx))
    c = ctx.srv.counters()
    ctx.check("zero backend work for the stale session", c["dense"] == 0 and c["xbrl"] == 0 and c["provider_entered"] == 0, c)
    ex = b.execute_requests(ctx)
    ctx.check("the execute request was answered 401 (session invalid)", len(ex) == 1 and ex[0].get("status") == 401, [(e.get("status")) for e in ex])
    ctx.check("Run is disabled after the failed attempt", b.state(ctx)["run_disabled"] is True)
    ctx.br.click("#scope-preview")
    ctx.check("a fresh Preview refreshes the session and is ready", ctx.br.wait("!document.querySelector('#scope-run').disabled", 8))
    ctx.br.click("#scope-run")
    ctx.check("runs exactly once", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .chat-msg-answer')", 8) and ctx.srv.counters()["provider_entered"] == 1, ctx.srv.counters())


HOSTILE_HTML = """<!doctype html><meta charset=utf-8><title>hostile</title><script>
const T = "http://127.0.0.1:%d";
async function attempt(name, url, init) {
  try { const r = await fetch(url, init); return {name, ok: true, type: r.type, status: r.status}; }
  catch (e) { return {name, ok: false, error: String(e).slice(0, 80)}; }
}
(async () => {
  const out = [];
  out.push(await attempt("simple_post_text_plain_no_cors", T + "/query/execute", {method: "POST", mode: "no-cors", headers: {"Content-Type": "text/plain"}, body: "{}"}));
  out.push(await attempt("simple_post_session_no_cors", T + "/session", {method: "POST", mode: "no-cors"}));
  out.push(await attempt("cors_read_session", T + "/session", {method: "POST", mode: "cors"}));
  out.push(await attempt("json_with_custom_header", T + "/query/execute", {method: "POST", mode: "cors", headers: {"Content-Type": "application/json", "X-Session-Token": "x".repeat(40)}, body: "{}"}));
  out.push(await attempt("cors_get_catalogue_read", T + "/workbench/catalogue/search?q=acme", {mode: "cors"}));
  window.__out = out; document.title = "done";
})();
</script>"""


@extra("X3", "cross-origin attack page on another loopback origin", "a simple POST may be DELIVERED but is REJECTED with zero resource use and is not readable; a custom-header JSON request dies at preflight and its POST is never delivered")
def x3(ctx):
    html = (HOSTILE_HTML % ctx.srv.port).encode()

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(html))); self.end_headers(); self.wfile.write(html)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", ATTACK_PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        ctx.srv.post("/reset")
        ctx.br.goto(f"http://127.0.0.1:{ATTACK_PORT}/")
        ctx.check("attack page finished", ctx.br.wait("document.title === 'done'", 15))
        out = {o["name"]: o for o in ctx.br.eval("window.__out || []")}
        ctx.notes["page_view"] = out
        tr = [t for t in ctx.srv.trace() if t.get("origin") == f"http://127.0.0.1:{ATTACK_PORT}"]
        ctx.notes["server_view"] = [{k: t.get(k) for k in ("method", "path", "status", "origin", "content_type", "has_token", "sec_fetch_site", "delta")} for t in tr]
        post_exec = [t for t in tr if t["method"] == "POST" and t["path"] == "/query/execute"]
        c = ctx.srv.counters()
        ctx.check("DELIVERY: the simple text/plain POST reached the server", any(t["content_type"] == "text/plain" for t in post_exec), ctx.notes["server_view"])
        ctx.check("ACCEPTANCE: it was rejected (4xx) and caused zero backend work", all(t.get("status", 0) >= 400 for t in post_exec) and c["dense"] == 0 and c["xbrl"] == 0 and c["provider_entered"] == 0, ctx.notes["server_view"])
        ctx.check("READABILITY: the page saw only an opaque response for the no-cors POST", out["simple_post_text_plain_no_cors"].get("type") == "opaque", out["simple_post_text_plain_no_cors"])
        ctx.check("the /session reply was NOT readable by the foreign page", out["cors_read_session"]["ok"] is False, out["cors_read_session"])
        sess = [t for t in tr if t["path"] == "/session" and t["method"] == "POST"]
        ctx.check("no session was issued to the hostile origin", all(t.get("status", 0) >= 400 for t in sess), [t.get("status") for t in sess])
        ctx.check("the custom-header JSON request failed in the page (preflight)", out["json_with_custom_header"]["ok"] is False, out["json_with_custom_header"])
        pre = [t for t in tr if t["method"] == "OPTIONS" and t["path"] == "/query/execute"]
        json_posts = [t for t in post_exec if (t.get("content_type") or "").startswith("application/json")]
        ctx.check("a preflight (OPTIONS) was sent and refused, and the JSON POST was never delivered", bool(pre) and all(t.get("status", 0) >= 400 for t in pre) and not json_posts, ctx.notes["server_view"])
        get_search = [t for t in tr if t["method"] == "GET" and t["path"].startswith("/workbench/catalogue/search")]
        ctx.notes["catalogue_get_observation"] = {"delivered": bool(get_search), "server_status": get_search[0].get("status") if get_search else None, "page_could_read": out["cors_get_catalogue_read"]["ok"]}
        ctx.check("cross-origin GET of public catalogue data was not READABLE by the page (no CORS headers)", out["cors_get_catalogue_read"]["ok"] is False, out["cors_get_catalogue_read"])
    finally:
        srv.shutdown()


@extra("M1", "mobile drawer navigation at a measured 390 px", "the drawer is closed at load, opens by a real tap on the menu button, shows New Chat, closes by backdrop and Escape, with no horizontal overflow", viewport=(390, 844))
def m1(ctx):
    b.load(ctx)
    m = ctx.br.measure()
    ctx.notes["viewport_measured"] = m
    if m["innerWidth"] != 390:
        raise b.NotRun(f"requested 390 but innerWidth={m['innerWidth']}")
    ctx.check("innerWidth == 390 and clientWidth <= 390", m["innerWidth"] == 390 and m["clientWidth"] <= 390, m)
    ctx.check("no horizontal overflow", m["scrollWidth"] <= m["clientWidth"], m)
    vis = "(function(){const r=document.querySelector('#new-chat-btn').getBoundingClientRect(); return r.width>0 && r.left>=0 && r.right<=window.innerWidth;})()"
    ctx.check("drawer closed: New Chat is off-screen", not ctx.br.eval(vis))
    ctx.br.click("#sidebar-open-btn")
    ctx.check("real tap opens the drawer (is-open, aria-expanded=true)", ctx.br.wait("document.querySelector('#sidebar').classList.contains('is-open') && document.querySelector('#sidebar-open-btn').getAttribute('aria-expanded') === 'true'", 4))
    ctx.check("New Chat is now on-screen", ctx.br.wait(vis, 4))
    ctx.check("page still does not scroll horizontally while the drawer is open", ctx.br.measure()["scrollWidth"] <= ctx.br.measure()["clientWidth"], ctx.br.measure())
    ctx.br.key("Escape")
    ctx.check("Escape closes the drawer", ctx.br.wait("!document.querySelector('#sidebar').classList.contains('is-open')", 4))
    ctx.br.click("#sidebar-open-btn")
    ctx.br.wait("document.querySelector('#sidebar').classList.contains('is-open')", 4)
    ctx.br.click("#sidebar-backdrop")
    ctx.check("backdrop tap closes the drawer", ctx.br.wait("!document.querySelector('#sidebar').classList.contains('is-open')", 4))
    ctx.notes["screenshot"] = ctx.br.screenshot(f"{ctx.label}_M1_390")


def frozen_ids():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["browser_audit"]["scenario_ids"] if MANIFEST.exists() else None


def run_suite(name, label):
    cfg = SUITES[name]
    srv = b.Server(mode=cfg["mode"], port=cfg["port"], control=cfg["port"] + 1, stale=cfg["stale"])
    br = b.Browser(port=9400 + list(SUITES).index(name))
    recs = []
    try:
        for sid in cfg["scenarios"]:
            if sid in b.SCENARIOS:
                nm, exp, vp, fn = b.SCENARIOS[sid]
            else:
                nm, exp, vp, fn = EXTRA[sid]
            ctx = b.Ctx(srv, br, "b7u5", label)
            ctx.mode = cfg["mode"]
            rec = {"id": f"b7u5-{name}-{sid}", "ts": datetime.now(timezone.utc).isoformat(), "suite": name, "mode": cfg["mode"], "stale_inventory": cfg["stale"], "scenario": sid, "name": nm, "expectation": exp,
                   "browser": br.version, "requested_viewport": list(vp), "input": "real CDP Input.dispatchMouseEvent/dispatchKeyEvent/insertText; page JS only reads state"}
            try:
                br.viewport(*vp)
                fn(ctx)
                rec["verdict"] = "PASS" if ctx.checks and all(c["ok"] for c in ctx.checks) else "FAIL"
            except b.NotRun as exc:
                rec["verdict"], rec["reason"] = "NOT RUN", str(exc)
            except Exception as exc:  # noqa: BLE001
                rec["verdict"], rec["error"] = "ERROR", f"{type(exc).__name__}: {str(exc)[:200]}"
            srv = ctx.srv                                          # X2 replaces the server process
            rec["checks"], rec["notes"] = ctx.checks, ctx.notes
            try:
                rec["viewport_measured"] = br.measure()
                rec["page_errors"] = list(br.page_errors)
                del br.page_errors[:]
                c = srv.counters()
                rec["backend_counters"] = {k: c[k] for k in ("dense", "xbrl", "provider_entered", "provider_completed")}
                rec["trace"] = [{k: t.get(k) for k in ("method", "path", "status", "replay", "has_token", "has_plan", "delta", "origin")} for t in srv.trace()]
            except Exception:  # noqa: BLE001
                pass
            recs.append(rec)
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"{name:9} {sid:3} {rec['verdict']:8} {nm}" + ("" if rec["verdict"] == "PASS" else "  <- " + "; ".join(c["label"] for c in ctx.checks if not c["ok"])[:140] + (rec.get("error") or "")), flush=True)
            time.sleep(5)                                          # rate pacing under the boundary's 20 sessions/min limit; NOT an outcome oracle
    finally:
        br.close()
        srv.stop()
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--label", default="scored")
    a = ap.parse_args()
    allrecs = []
    for name in ([a.only] if a.only else list(SUITES)):
        allrecs += run_suite(name, a.label)
    bad = [r["id"] for r in allrecs if r["verdict"] not in ("PASS", "NOT RUN")]
    print("summary:", {v: sum(1 for r in allrecs if r["verdict"] == v) for v in sorted({r["verdict"] for r in allrecs})}, "not-pass:", bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())

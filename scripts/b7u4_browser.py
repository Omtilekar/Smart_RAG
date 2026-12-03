"""B7u4 real-browser harness: an isolated headless Chrome driven over the DevTools Protocol against the owned fake-backend server.

    python scripts/b7u4_browser.py --phase candidate [--scenarios N1,N2,...] [--mode workbench_v1] [--static DIR] [--stale] [--label NAME]

* Fresh, throw-away Chrome profile under artifacts/group3_b7u4_logs/ (never the user's profile); loopback only; no extensions.
* Input is REAL browser input: Input.dispatchMouseEvent (move/press/release, click counts) and Input.dispatchKeyEvent (Enter/Tab/Space/Arrow/Backspace); text goes through
  Input.insertText. Page JavaScript only READS state (and focuses a <select> before Arrow keys, since a native dropdown popup cannot be driven headlessly); it never clicks.
* Viewport: Emulation.setDeviceMetricsOverride; every scored scenario records window.innerWidth and document.documentElement.clientWidth. A request for a width that
  the page does not measure is NOT RUN, never PASS.
* Waits are bounded polls on DOM/state or on the server trace, never fixed sleeps standing in for an outcome.
* Backend deltas (dense, XBRL, provider) and the request trace come from the SERVER (separate control port). Raw records are APPENDED to
  results/group3_b7u4_browser_traces.jsonl; nothing is rewritten. Tokens and request bodies are never recorded."""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from websockets.sync.client import connect  # noqa: E402

CHROME = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if os.path.isfile(p)), None)
LOGS = ROOT / "artifacts" / "group3_b7u4_logs"
TRACES = ROOT / "results" / "group3_b7u4_browser_traces.jsonl"
KEYS = {
    "Enter": dict(key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r"),
    "Tab": dict(key="Tab", code="Tab", windowsVirtualKeyCode=9),
    "Space": dict(key=" ", code="Space", windowsVirtualKeyCode=32, text=" "),
    "ArrowDown": dict(key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40),
    "Backspace": dict(key="Backspace", code="Backspace", windowsVirtualKeyCode=8),
}


class HarnessError(RuntimeError):
    pass


def http_json(url, method="GET", timeout=10):
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class Server:
    def __init__(self, *, mode, port, control, static=None, stale=False):
        self.port, self.control, self.base, self.ctl = port, control, f"http://127.0.0.1:{port}", f"http://127.0.0.1:{control}"
        cmd = [sys.executable, "-u", str(ROOT / "scripts" / "serve_b7u4_fake_workbench.py"), "--mode", mode, "--port", str(port), "--control-port", str(control)]
        if static:
            cmd += ["--static", str(static)]
        if stale:
            cmd += ["--stale-inventory"]
        LOGS.mkdir(parents=True, exist_ok=True)
        self.log = open(LOGS / f"server_{port}.log", "ab")
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=self.log, stderr=self.log, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                if http_json(self.base + "/health")["status"] == "ok":
                    return
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        self.stop()
        raise HarnessError("fake server did not start")

    def post(self, path):
        return http_json(self.ctl + path, "POST")

    def counters(self):
        return http_json(self.ctl + "/counters")

    def trace(self):
        return http_json(self.ctl + "/trace")

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.log.close()


class Browser:
    def __init__(self, port=9333):
        if not CHROME:
            raise HarnessError("Chrome not found")
        LOGS.mkdir(parents=True, exist_ok=True)
        self.profile = tempfile.mkdtemp(prefix="chrome_profile_", dir=LOGS)
        self.proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={port}", "--remote-allow-origins=*", f"--user-data-dir={self.profile}", "--no-first-run",
                                      "--no-default-browser-check", "--disable-extensions", "--disable-background-networking", "--disable-sync", "--mute-audio", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline, tab = time.time() + 30, None
        while time.time() < deadline and not tab:
            try:
                tabs = http_json(f"http://127.0.0.1:{port}/json/list")
                tab = next((t for t in tabs if t.get("type") == "page"), None)
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        if not tab:
            self.close()
            raise HarnessError("Chrome did not expose a page target")
        self.ws = connect(tab["webSocketDebuggerUrl"], max_size=None, open_timeout=10)
        self._id = 0
        self.page_errors = []
        self.call("Page.enable")
        self.call("Runtime.enable")
        self.version = http_json(f"http://127.0.0.1:{port}/json/version").get("Browser")

    def call(self, method, params=None, timeout=20):
        self._id += 1
        i = self._id
        self.ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        end = time.time() + timeout
        while True:
            left = end - time.time()
            if left <= 0:
                raise HarnessError(f"CDP timeout: {method}")
            msg = json.loads(self.ws.recv(timeout=left))
            if msg.get("id") == i:
                if "error" in msg:
                    raise HarnessError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})
            if msg.get("method") == "Runtime.exceptionThrown":          # page exceptions are kept as evidence (capped)
                d = msg["params"]["exceptionDetails"]
                self.page_errors.append((d.get("exception", {}).get("description") or d.get("text") or "")[:300])
                del self.page_errors[:-20]

    def eval(self, expr):
        """Evaluate a JavaScript expression in the isolated test page via CDP Runtime.evaluate. NOT Python eval(): `expr` is harness-authored, read-only page state,
        run in a throw-away headless profile against the owned loopback fake server."""
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if r.get("exceptionDetails"):
            raise HarnessError(f"JS error: {r['exceptionDetails'].get('text')} {r['exceptionDetails'].get('exception', {}).get('description', '')[:200]}")
        return r["result"].get("value")

    def goto(self, url):
        self.call("Page.navigate", {"url": url})
        self.wait("document.readyState === 'complete'", 15)

    def viewport(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
        time.sleep(0.15)

    def measure(self):
        return self.eval("({innerWidth: window.innerWidth, innerHeight: window.innerHeight, clientWidth: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth, dpr: window.devicePixelRatio})")

    def wait(self, cond, timeout=6.0, poll=0.05):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.eval(f"Boolean({cond})"):
                    return True
            except HarnessError:
                pass
            time.sleep(poll)
        return False

    # -------- real input
    def rect(self, sel):
        r = self.eval("(function(s){const e=document.querySelector(s); if(!e) return null; e.scrollIntoView({block:'center',inline:'center',behavior:'instant'});"
                      "const r=e.getBoundingClientRect(); return {x:r.left+r.width/2,y:r.top+r.height/2,left:r.left,right:r.right,w:r.width,h:r.height,disabled:!!e.disabled};})(%s)" % json.dumps(sel))
        if r is None:
            raise HarnessError(f"no element {sel}")
        return r

    def click(self, sel, count=1):
        r = self.rect(sel)
        x, y = r["x"], r["y"]
        self.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
        for n in range(1, count + 1):
            self.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "buttons": 1, "clickCount": n})
            self.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "buttons": 0, "clickCount": n})
        return r

    def key(self, name, shift=False):
        d = KEYS[name]
        mods = 8 if shift else 0
        self.call("Input.dispatchKeyEvent", {"type": "keyDown", "modifiers": mods, **d})
        self.call("Input.dispatchKeyEvent", {"type": "keyUp", "modifiers": mods, **{k: v for k, v in d.items() if k != "text"}})

    def type(self, sel, text, clear=True):
        self.click(sel)
        if clear:
            self.eval("document.querySelector(%s).select && document.querySelector(%s).select()" % (json.dumps(sel), json.dumps(sel)))
            self.key("Backspace")
        if text:
            self.call("Input.insertText", {"text": text})

    def choose(self, sel, label):
        """Real Arrow-key selection on a focused <select> (a native popup cannot be driven headlessly)."""
        js = "(function(s,t){const e=document.querySelector(s); e.focus(); return Array.from(e.options).findIndex(o=>o.textContent.includes(t));})(%s,%s)" % (json.dumps(sel), json.dumps(label))
        target = self.eval(js)
        if target is None or target < 0:
            raise HarnessError(f"no option {label!r} in {sel}")
        for _ in range(80):
            cur = self.eval("document.querySelector(%s).selectedIndex" % json.dumps(sel))
            if cur == target:
                return
            self.key("ArrowDown")
        raise HarnessError(f"could not select {label!r}")

    def text(self, sel):
        return self.eval("(function(s){const e=document.querySelector(s); return e? e.textContent : null;})(%s)" % json.dumps(sel))

    def screenshot(self, name):
        data = self.call("Page.captureScreenshot", {"format": "png"})["data"]
        p = LOGS / "shots" / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(base64.b64decode(data))
        return str(p.relative_to(ROOT)).replace(os.sep, "/")

    def close(self):
        try:
            if getattr(self, "ws", None):
                self.ws.close()
        except Exception:  # noqa: BLE001
            pass
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        for _ in range(20):                       # the profile directory is one this harness created
            try:
                shutil.rmtree(self.profile)
                break
            except OSError:
                time.sleep(0.3)


# ====================================================================== scenario plumbing
class Ctx:
    def __init__(self, srv, br, phase, label):
        self.srv, self.br, self.phase, self.label = srv, br, phase, label
        self.checks, self.notes = [], {}

    def check(self, label, ok, detail=None):
        self.checks.append({"label": label, "ok": bool(ok), "detail": detail})
        return bool(ok)


SCENARIOS = {}


def scenario(sid, name, expectation, *, viewport=(1280, 900)):
    def deco(fn):
        SCENARIOS[sid] = (name, expectation, viewport, fn)
        return fn
    return deco


def load(ctx, wait_ready=True):
    ctx.srv.post("/reset")
    ctx.br.goto(ctx.srv.base + "/")
    ok = ctx.br.wait("document.querySelector('#scope-panel') && !document.querySelector('#scope-panel').hidden && document.querySelector('#scope-status').textContent.length > 0", 10)
    if wait_ready and not ok:
        raise HarnessError("scope panel did not become active")
    ctx.srv.post("/reset")


def fill(ctx, *, kind="narrative", cik="111", fy="2019", topics="employees and human capital", mode="One fiscal year"):
    b = ctx.br
    if cik:
        b.type("#scope-company", cik)
    b.choose("#scope-form", "10-K")
    if kind == "narrative":
        b.choose("#scope-kind", "Summarize")
    else:
        b.choose("#scope-kind", "exact XBRL fact")
    b.choose("#scope-period-mode", mode)
    if mode == "One fiscal year":
        b.type("#scope-year", fy)
    if kind == "narrative":
        b.type("#scope-topics", topics)
    else:
        b.eval("(function(){const s=document.querySelector('#scope-tag'); s.focus(); return s.options.length;})()")
        idx = b.eval("Array.from(document.querySelector('#scope-tag').options).findIndex(o => o.value === 'EarningsPerShareBasic')")
        for _ in range(80):
            if b.eval("document.querySelector('#scope-tag').selectedIndex") == idx:
                break
            b.key("ArrowDown")


def preview_ready(ctx, **kw):
    fill(ctx, **kw)
    ctx.br.click("#scope-preview")
    return ctx.br.wait("!document.querySelector('#scope-run').disabled", 8)


def execute_requests(ctx):
    return [t for t in ctx.srv.trace() if t["path"] == "/query/execute"]


def bubble_texts(ctx):
    return ctx.br.eval("Array.from(document.querySelectorAll('#chat-messages .chat-msg')).map(m => m.textContent.trim())")


def state(ctx):
    return ctx.br.eval("({run_disabled: document.querySelector('#scope-run').disabled, company: document.querySelector('#scope-company').value, choice: document.querySelector('#scope-company-choice').value,"
                       "form: document.querySelector('#scope-form').value, mode: document.querySelector('#scope-period-mode').value, year: document.querySelector('#scope-year').value,"
                       "kind: document.querySelector('#scope-kind').value, topics: document.querySelector('#scope-topics').value, original: document.querySelector('#scope-original').textContent,"
                       "readback: document.querySelector('#scope-readback').textContent, status: document.querySelector('#scope-status').textContent,"
                       "wb_state: document.querySelector('#scope-panel').dataset.wbState || null, messages: document.querySelectorAll('#chat-messages .chat-msg').length,"
                       "empty_visible: !document.querySelector('#chat-empty').hidden})")


def send_note(ctx, text):
    ctx.br.type("#chat-input", text)
    ctx.br.key("Enter")


# ---------------------------------------------------------------------- scenarios
@scenario("V0", "desktop viewport measured", "innerWidth == 1280 and the panel fits without horizontal overflow")
def v0(ctx):
    load(ctx)
    m = ctx.br.measure()
    ctx.notes["viewport_measured"] = m
    ctx.check("innerWidth is 1280", m["innerWidth"] == 1280, m)
    ctx.check("no horizontal overflow", m["scrollWidth"] <= m["clientWidth"], m)
    ctx.notes["screenshot"] = ctx.br.screenshot(f"{ctx.label}_V0_desktop")


@scenario("G0", "legacy mode is untouched by the workbench UI", "in the default legacy mode the scoped panel and every workbench element stay hidden and no prepare or catalogue request is made", viewport=(1280, 900))
def g0(ctx):
    ctx.srv.post("/reset")
    ctx.br.goto(ctx.srv.base + "/")
    ctx.br.wait("document.querySelector('#chat-input') !== null", 8)
    ctx.br.wait("false", 0.8)
    hidden = ctx.br.eval("({panel: document.querySelector('#scope-panel').hidden, wb: Array.from(document.querySelectorAll('.wb-only')).every(n => n.hidden), run: document.querySelector('#scope-run').disabled})")
    ctx.check("scope panel hidden", hidden["panel"] is True, hidden)
    ctx.check("workbench-only elements hidden", hidden["wb"] is True, hidden)
    paths = [t["path"] for t in ctx.srv.trace()]
    ctx.check("no prepare or catalogue request was made", not any(p.startswith(("/query/prepare", "/workbench")) for p in paths), paths)


@scenario("N1", "New chat with a ready plan and an original note", "everything is cleared and Run is disabled; no execute request is sent by clicking Run")
def n1(ctx):
    load(ctx)
    send_note(ctx, "Tell me about the workforce disclosures of this registrant")
    ctx.br.wait("document.querySelector('#scope-original').textContent.includes('workforce')", 5)
    ctx.check("plan became ready", preview_ready(ctx))
    ctx.check("note displayed before reset", "workforce" in ctx.br.text("#scope-original"))
    ctx.br.click("#new-chat-btn")
    st = state(ctx)
    ctx.notes["after_new_chat"] = st
    ctx.check("Run is disabled", st["run_disabled"] is True, st["run_disabled"])
    ctx.check("original note cleared", "workforce" not in st["original"], st["original"])
    ctx.check("draft fields cleared", not any([st["company"], st["choice"], st["form"], st["mode"], st["year"], st["kind"], st["topics"]]), st)
    ctx.check("readback no longer shows the old plan", "Acme" not in st["readback"] and "ACME" not in st["readback"], st["readback"][:120])
    ctx.br.click("#scope-run")
    ctx.check("clicking Run sends no execute request", len(execute_requests(ctx)) == 0, execute_requests(ctx))
    if st["wb_state"] is not None:
        ctx.check("state machine is `empty`", st["wb_state"] == "empty", st["wb_state"])


@scenario("N2", "New chat while an execution is in flight", "late result is discarded, nothing resurrects, Run stays disabled; the provider call is not claimed cancelled")
def n2(ctx):
    load(ctx)
    ctx.srv.post("/mode?provider=slow")
    ctx.check("plan ready", preview_ready(ctx))
    ctx.br.click("#scope-run")
    ctx.check("execution started (provider entered)", ctx.br.wait("true", 1) and _poll(lambda: ctx.srv.counters()["provider_entered"] == 1, 6), ctx.srv.counters()["provider_entered"])
    ctx.br.click("#new-chat-btn")
    ctx.srv.post("/release")
    ctx.check("provider finished server-side (not cancelled)", _poll(lambda: ctx.srv.counters()["provider_completed"] == 1, 8))
    ctx.check("execute response was delivered", _poll(lambda: any(t.get("status") == 200 for t in execute_requests(ctx)), 6))
    ctx.br.wait("false", 0.5)
    st = state(ctx)
    ctx.notes["after_late_result"] = st
    ctx.check("no chat message resurrected", st["messages"] == 0 and st["empty_visible"], st["messages"])
    ctx.check("Run disabled", st["run_disabled"] is True)
    ctx.check("fields still cleared", not any([st["company"], st["form"], st["kind"], st["topics"]]), st)


@scenario("S1", "source-note race: a new note is submitted while a run is in flight", "the result shows the note that was previewed and run, not the newer one")
def s1(ctx):
    load(ctx)
    send_note(ctx, "NOTE-ALPHA original question about workforce")
    ctx.br.wait("document.querySelector('#scope-original').textContent.includes('NOTE-ALPHA')", 5)
    ctx.srv.post("/mode?provider=slow")
    ctx.check("plan ready", preview_ready(ctx))
    ctx.br.click("#scope-run")
    ctx.check("execution in flight", _poll(lambda: ctx.srv.counters()["provider_entered"] == 1, 6))
    send_note(ctx, "NOTE-BETA a different question")
    ctx.check("newer note is now the reference note", ctx.br.wait("document.querySelector('#scope-original').textContent.includes('NOTE-BETA')", 5))
    ctx.srv.post("/release")
    ctx.check("result bubble appeared", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-scope')", 8))
    scope_note = ctx.br.text("#chat-messages .chat-msg-scope") or ""
    ctx.notes["result_note"] = scope_note
    ctx.check("result shows NOTE-ALPHA", "NOTE-ALPHA" in scope_note, scope_note)
    ctx.check("result does not show NOTE-BETA", "NOTE-BETA" not in scope_note, scope_note)
    ctx.check("one execution only", len(execute_requests(ctx)) == 1)


@scenario("E1", "late Preview response after an edit", "the stale response cannot re-enable Run", )
def e1(ctx):
    load(ctx)
    fill(ctx)
    ctx.srv.post("/delay?prepare=1500")
    ctx.br.click("#scope-preview")
    ctx.br.type("#scope-year", "2018")                                      # edit while the preview is in flight
    ctx.check("response for the old draft arrived", _poll(lambda: any(t["path"] == "/query/prepare" and t.get("status") == 200 for t in ctx.srv.trace()[-3:]), 6))
    ctx.br.wait("false", 0.4)
    st = state(ctx)
    ctx.check("Run still disabled", st["run_disabled"] is True, st["status"])
    ctx.check("status does not claim readiness", "Ready." not in st["status"], st["status"])
    ctx.br.click("#scope-run")
    ctx.check("no execute request", len(execute_requests(ctx)) == 0)


@scenario("W4", "edit after Preview", "Run is disabled immediately; clicking it sends nothing")
def w4(ctx):
    load(ctx)
    ctx.check("plan ready", preview_ready(ctx))
    ctx.br.type("#scope-topics", "employees and human capital, and more")
    ctx.check("Run disabled right after the edit", state(ctx)["run_disabled"] is True)
    ctx.br.click("#scope-run")
    ctx.check("no execute request", len(execute_requests(ctx)) == 0)


@scenario("D1", "real double click on Run", "exactly one execute request and one provider entry")
def d1(ctx):
    load(ctx)
    ctx.check("plan ready", preview_ready(ctx))
    ctx.br.click("#scope-run", count=2)
    ctx.check("result shown", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .chat-msg-answer')", 8))
    c = ctx.srv.counters()
    ctx.check("one execute request", len(execute_requests(ctx)) == 1, len(execute_requests(ctx)))
    ctx.check("provider entered once", c["provider_entered"] == 1, c["provider_entered"])
    ctx.check("filters are exactly the chosen scope", c["dense_filters"] == [{"cik": 111, "fiscal_year": 2019}], c["dense_filters"])


@scenario("K1", "keyboard flow", "Enter on Preview previews only; Tab reaches Run; Enter runs once; Space/Enter on disabled Run do nothing")
def k1(ctx):
    load(ctx)
    fill(ctx)
    ctx.br.click("#scope-topics")
    ctx.br.key("Tab")
    ctx.check("Tab from topics focuses Preview", ctx.br.eval("document.activeElement.id") == "scope-preview", ctx.br.eval("document.activeElement.id"))
    ctx.br.key("Enter")
    ctx.check("Enter previewed (ready)", ctx.br.wait("!document.querySelector('#scope-run').disabled", 8))
    ctx.check("Preview executed nothing", ctx.srv.counters()["provider_entered"] == 0 and len(execute_requests(ctx)) == 0)
    ctx.check("focus stayed on Preview", ctx.br.eval("document.activeElement.id") == "scope-preview")
    ctx.br.key("Tab")
    ctx.check("next Tab stop is Run", ctx.br.eval("document.activeElement.id") == "scope-run", ctx.br.eval("document.activeElement.id"))
    ctx.br.key("Enter")
    ctx.check("Enter on Run executed once", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .chat-msg-answer')", 8) and len(execute_requests(ctx)) == 1)
    ctx.br.key("Space")
    ctx.br.key("Enter")
    ctx.br.wait("false", 0.4)
    ctx.check("no further execution from disabled/consumed Run", len(execute_requests(ctx)) == 1 and ctx.srv.counters()["provider_entered"] == 1)


@scenario("P1", "no prefill from prose (workbench)", "typing an original question prefills no company, period, form or task and leaves Run disabled")
def p1(ctx):
    load(ctx)
    send_note(ctx, "What did ACME CORP report as basic EPS for fiscal 2019?")
    ctx.br.wait("document.querySelector('#scope-original').textContent.includes('ACME')", 5)
    ctx.br.wait("false", 0.6)
    st = state(ctx)
    ctx.notes["state"] = st
    ctx.check("nothing prefilled", not any([st["company"], st["choice"], st["form"], st["mode"], st["year"], st["kind"], st["topics"]]), st)
    ctx.check("Run disabled", st["run_disabled"] is True)
    ctx.check("note shown as reference only", "ACME" in st["original"])


@scenario("C1", "catalogue search keeps shared names and requires a deliberate pick", "both CIKs listed with a warning; nothing auto-selected; clicking a candidate selects exactly that CIK")
def c1(ctx):
    load(ctx)
    ctx.br.type("#wb-search", "disneyland")
    ctx.check("two candidates listed", ctx.br.wait("document.querySelectorAll('#wb-results .wb-pick').length === 2", 6), ctx.br.eval("document.querySelectorAll('#wb-results .wb-pick').length"))
    txt = ctx.br.text("#wb-results") or ""
    ctx.check("both CIKs visible", "301" in txt and "302" in txt, txt[:200])
    ctx.check("shared-name warning visible", "shared" in txt.lower(), txt[:300])
    ctx.check("nothing auto-selected", state(ctx)["choice"] == "" and state(ctx)["company"] == "")
    ctx.check("Run disabled", state(ctx)["run_disabled"] is True)
    ctx.br.click("#wb-results li:nth-child(2) .wb-pick")
    ctx.check("selected exactly CIK 302", state(ctx)["choice"] == "302", state(ctx)["choice"])
    ctx.check("coverage shows CIK 302 and three separate sources", ctx.br.wait("document.querySelector('#wb-coverage') && !document.querySelector('#wb-coverage').hidden", 6))
    cov = ctx.br.text("#wb-coverage") or ""
    ctx.notes["coverage_text"] = cov
    ctx.check("dense, XBRL submissions and XBRL facts are labelled separately", all(k in cov for k in ("Dense", "XBRL submissions", "XBRL facts", "Exact")), cov[:400])
    ctx.check("coverage disclaims filing existence", "does not" in cov.lower() or "not show" in cov.lower(), cov[:400])
    ctx.check("plan becomes ready for the picked CIK only", preview_ready(ctx, cik=None, fy="2019"))
    ctx.check("readback names CIK 302", "CIK 302" in (ctx.br.text("#scope-readback") or ""), ctx.br.text("#scope-readback"))
    ctx.br.click("#scope-run")
    ctx.check("backend received exactly the picked CIK", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .badge')", 8) and ctx.srv.counters()["dense_filters"] == [{"cik": 302, "fiscal_year": 2019}], ctx.srv.counters()["dense_filters"])


@scenario("L1", "visible search feedback latency", "after typing, a visible status appears within 500 ms (target, measured) and results follow; repeated over several queries")
def l1(ctx):
    load(ctx)
    feedback, results = [], []
    for q in ("disneyland", "acme", "zebra", "premier corp", "target"):
        ctx.br.type("#wb-search", "", clear=True)
        ctx.br.wait("document.querySelector('#wb-search-status').textContent === ''", 2)
        t0 = time.perf_counter()
        ctx.br.call("Input.insertText", {"text": q})
        ctx.br.wait("document.querySelector('#wb-search-status').textContent.length > 0", 3, poll=0.01)
        t1 = time.perf_counter()
        ctx.br.wait("document.querySelectorAll('#wb-results li').length > 0", 3, poll=0.01)
        t2 = time.perf_counter()
        feedback.append(round((t1 - t0) * 1000)); results.append(round((t2 - t0) * 1000))
    ctx.notes["feedback_ms"], ctx.notes["results_ms"] = feedback, results
    ctx.check("visible feedback within 500 ms for every query (target)", max(feedback) <= 500, feedback)
    ctx.check("results shown for every query", all(r < 3000 for r in results), results)


@scenario("C2", "dense-only CIK is shown without a name and is not made executable", "no name invented; manual CIK entry is rejected by the validator")
def c2(ctx):
    load(ctx)
    ctx.br.type("#wb-search", "9001")
    ctx.br.click("#wb-search")
    ctx.br.key("Enter")
    ctx.check("notice says no registrant name is identified", ctx.br.wait("(document.querySelector('#wb-search-status')||{textContent:''}).textContent.includes('no registrant name is identified') || (document.querySelector('#wb-results')||{textContent:''}).textContent.includes('no registrant name is identified')", 6))
    ctx.check("no pick button for a nameless CIK", ctx.br.eval("document.querySelectorAll('#wb-results .wb-pick').length") == 0)
    fill(ctx, cik="9001", kind="xbrl", fy="2019")
    ctx.br.click("#scope-preview")
    ctx.check("validator rejects the unknown CIK", ctx.br.wait("document.querySelector('#scope-status').textContent.includes('not in the registry')", 6), ctx.br.text("#scope-status"))
    ctx.check("Run stays disabled", state(ctx)["run_disabled"] is True)
    ctx.check("no backend touched", ctx.srv.counters()["dense"] == 0 and ctx.srv.counters()["xbrl"] == 0 and ctx.srv.counters()["provider_entered"] == 0)


@scenario("C3", "inventory that does not match the running index shows unverified", "dense coverage reads unverified with a reason; catalogue search and legitimate preview still work")
def c3(ctx):
    load(ctx)
    ctx.br.type("#wb-search", "acme corp")
    ctx.check("candidate listed", ctx.br.wait("document.querySelectorAll('#wb-results .wb-pick').length >= 1", 6))
    ctx.br.click("#wb-results li:nth-child(1) .wb-pick")
    ctx.br.wait("document.querySelector('#wb-coverage') && !document.querySelector('#wb-coverage').hidden", 6)
    cov = ctx.br.text("#wb-coverage") or ""
    ctx.notes["coverage_text"] = cov
    ctx.check("dense reads unverified", "unverified" in cov.lower(), cov[:400])
    ctx.check("reason shown", "table version" in cov.lower() or "running index" in cov.lower(), cov[:500])
    ctx.check("no absent claim for dense", "dense" in cov.lower() and ("absent" not in cov.lower().split("xbrl submissions")[0]), cov[:400])


@scenario("R1", "result types are rendered honestly", "answered / generation_failed / abstained each get their own label; accepted task and execution id are shown; no claim about the original question")
def r1(ctx):
    for provider, label_expected, answer_expected in (("normal", "Answered", True), ("emoji", "Generation failed", False), ("uncited", "Abstained", False)):
        load(ctx)
        ctx.srv.post(f"/mode?provider={provider}")
        ctx.check(f"[{provider}] plan ready", preview_ready(ctx))
        ctx.br.click("#scope-run")
        ok = ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .badge')", 8)
        ctx.check(f"[{provider}] result rendered", ok)
        msgs = " | ".join(bubble_texts(ctx))
        ctx.notes[f"bubble_{provider}"] = msgs[:600]
        ctx.check(f"[{provider}] label '{label_expected}'", label_expected in msgs, msgs[:300])
        ctx.check(f"[{provider}] accepted task shown", "Accepted task" in msgs and "CIK 111" in msgs and "10-K" in msgs and "2019" in msgs, msgs[:400])
        ctx.check(f"[{provider}] execution id shown", "Execution ID" in msgs, msgs[:400])
        ctx.check(f"[{provider}] answer text present == {answer_expected}", ("Disclosure summary" in msgs) == answer_expected, msgs[:300])
        if provider == "emoji":
            ctx.check("[emoji] the emoji is never presented as an answer", "\U0001F600" not in msgs, msgs[:300])
        ctx.check(f"[{provider}] no claim of answering the original question", "answers the original question" not in msgs.lower())
    load(ctx)
    ctx.srv.post("/mode?provider=cited_short")
    preview_ready(ctx)
    ctx.br.click("#scope-run")
    ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .badge')", 8)
    msgs = " | ".join(bubble_texts(ctx))
    ctx.check("[cited_short] a cited short number stays answered", "Answered" in msgs and "42" in msgs, msgs[:300])
    load(ctx)
    ok = preview_ready(ctx, kind="xbrl", fy="2019")
    ctx.check("[xbrl] plan ready", ok)
    ctx.br.click("#scope-run")
    ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .badge')", 8)
    msgs = " | ".join(bubble_texts(ctx))
    c = ctx.srv.counters()
    ctx.check("[xbrl] exact fact answered with accession, no dense/provider", "Answered" in msgs and "0000111-20-000001" in msgs and c["dense"] == 0 and c["provider_entered"] == 0 and c["xbrl_calls"] == [[111, 2019, "EarningsPerShareBasic"]], msgs[:300])


@scenario("V1", "narrow 390 px viewport", "the viewport is really 390 CSS px wide, nothing overflows horizontally, and the full flow works", viewport=(390, 844))
def v1(ctx):
    load(ctx)
    m = ctx.br.measure()
    ctx.notes["viewport_measured"] = m
    if m["innerWidth"] != 390:
        ctx.notes["not_run"] = f"requested 390 but innerWidth={m['innerWidth']}"
        raise NotRun(ctx.notes["not_run"])
    ctx.check("innerWidth == 390", m["innerWidth"] == 390, m)
    ctx.check("clientWidth <= 390", m["clientWidth"] <= 390, m)
    ctx.check("no horizontal overflow of the page", m["scrollWidth"] <= m["clientWidth"], m)
    ctx.check("plan ready at 390", preview_ready(ctx))
    for sel in ("#scope-preview", "#scope-run"):
        r = ctx.br.rect(sel)
        ctx.check(f"{sel} fully inside the viewport", r["left"] >= 0 and r["right"] <= m["innerWidth"] + 0.5, r)
    wide = ctx.br.eval("Array.from(document.querySelectorAll('#scope-panel *')).filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1).map(e => e.id || e.className || e.tagName).slice(0,8)")
    ctx.check("no panel element extends past the viewport", wide == [], wide)
    ctx.br.click("#scope-run")
    ctx.check("executed at 390", ctx.br.wait("document.querySelector('#chat-messages .chat-msg-assistant .chat-msg-answer')", 8) and len(execute_requests(ctx)) == 1)
    m2 = ctx.br.measure()
    ctx.check("still no horizontal overflow after the result", m2["scrollWidth"] <= m2["clientWidth"], m2)
    ctx.notes["screenshot"] = ctx.br.screenshot(f"{ctx.label}_V1_390")


class NotRun(Exception):
    pass


def _poll(fn, timeout=6.0, step=0.05):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if fn():
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(step)
    return False


def run(args):
    srv = Server(mode=args.mode, port=args.port, control=args.port + 1, static=args.static, stale=args.stale)
    br = Browser(port=args.cdp_port)
    out = []
    try:
        wanted = args.scenarios.split(",") if args.scenarios else list(SCENARIOS)
        for sid in wanted:
            name, expectation, vp, fn = SCENARIOS[sid]
            ctx = Ctx(srv, br, args.phase, args.label)
            rec = {"ts": datetime.now(timezone.utc).isoformat(), "phase": args.phase, "label": args.label, "mode": args.mode, "stale_inventory": args.stale, "static": args.static,
                   "scenario": sid, "name": name, "expectation": expectation, "browser": br.version, "requested_viewport": list(vp)}
            try:
                br.viewport(*vp)
                fn(ctx)
                rec["verdict"] = "PASS" if ctx.checks and all(c["ok"] for c in ctx.checks) else "FAIL"
            except NotRun as exc:
                rec["verdict"] = "NOT RUN"
                rec["reason"] = str(exc)
            except Exception as exc:  # noqa: BLE001
                rec["verdict"] = "ERROR"
                rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
            rec["checks"], rec["notes"] = ctx.checks, ctx.notes
            rec["page_errors"] = list(br.page_errors)
            del br.page_errors[:]
            try:
                rec["viewport_measured"] = br.measure()
                rec["counters_after"] = {k: v for k, v in srv.counters().items() if k not in ("plans",)}
                rec["trace"] = [{k: t.get(k) for k in ("method", "path", "status", "replay", "has_token", "has_plan", "delta")} for t in srv.trace()]
            except Exception:  # noqa: BLE001
                pass
            out.append(rec)
            print(f"{sid:3} {rec['verdict']:8} {name}  " + "; ".join(c["label"] for c in ctx.checks if not c["ok"])[:200], flush=True)
        if not args.no_write:
            TRACES.parent.mkdir(parents=True, exist_ok=True)
            with open(TRACES, "a", encoding="utf-8") as f:                      # append-only
                for rec in out:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    finally:
        br.close()
        srv.stop()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="candidate")
    ap.add_argument("--label", default="run")
    ap.add_argument("--mode", default="workbench_v1")
    ap.add_argument("--scenarios", default=None)
    ap.add_argument("--static", default=None)
    ap.add_argument("--stale", action="store_true")
    ap.add_argument("--port", type=int, default=8100)
    ap.add_argument("--cdp-port", type=int, default=9333)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)
    res = run(args)
    return 0 if all(r["verdict"] in ("PASS", "NOT RUN") for r in res) else 1


if __name__ == "__main__":
    raise SystemExit(main())

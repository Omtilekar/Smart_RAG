"""B7u5 Track T1: developer-side, reproducible technical evidence for an external audit. NOT independent (same lineage as the candidate and its earlier probes).

    python scripts/validate_group3_b7u5_technical.py [--skip-real] [--out results/group3_b7u5_technical_validation.json]

* Backend/transport authority matrix over legacy `/query`, `confirmed_scope_v1` and `workbench_v1` (`/query/execute`), on an in-process TestClient with the request boundary ENFORCED
  and fakes behind it. EVERY request records HTTP status, typed reason, short hashed session/plan/execution refs and a per-request backend DELTA (dense, xbrl, provider, cache) taken
  from spies owned by the rig (never cumulative totals). A TestClient rejection is evidence about SERVER acceptance only: it says nothing about what a browser can deliver or read
  (that is Track T2, scripts/b7u5_browser_audit.py).
* Catalogue / corpus checks on the real read-only files, and (unless --skip-real) the real-index binding matrix and real-app authority probes via the B7u4a scripts, run WITHOUT --write so
  no B7u4a evidence file is touched.
* Output/answer policy cases for the workbench, with the real guards and a FAKE provider: mechanical citation validity only; real factual support is NOT evaluated.
* Harness integrity: a known-correct control plus ten seeded mutants; all must be flagged. Results go to NEW B7u5-namespaced files only.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import src.api.app as app_module  # noqa: E402
import src.api.service as service  # noqa: E402
from src.api import query_contract as qc  # noqa: E402
from src.api import request_boundary as rb  # noqa: E402
from src.api import workbench_catalogue as wc  # noqa: E402
from src.api.local_server import main as local_main  # noqa: E402
from src.generation import minimal  # noqa: E402
from src.generation.provider import GenerationError  # noqa: E402
from tests.test_b7u3_execution_request_boundary import CONFIRMED, HOST, LEGACY_Q, Clock, GatedProvider, Rig  # noqa: E402
from tests.test_confirmed_query_api import BASIC, Provider, Xbrl, narrative, row, xbrl  # noqa: E402

WB = "workbench_v1"
MODES = ("legacy", CONFIRMED, WB)
CITE = "[d1.htm::chunk1]"
OUT_DEFAULT = ROOT / "results" / "group3_b7u5_technical_validation.json"
MUT_OUT = ROOT / "results" / "group3_b7u5_mutants.json"
LEDGER = ROOT / "results" / "group3_b7u5_corrections_ledger.jsonl"


def ref(x) -> str | None:
    return hashlib.sha256(x.encode()).hexdigest()[:8] if isinstance(x, str) and x else None


class Audit:
    """One rig per (mode, scenario group); `step` records one request with a per-request backend delta."""

    def __init__(self, mode, **kw):
        self.mode, self.rig, self.rows = mode, Rig(mode, **kw), []
        self.rig.login()

    def counts(self):
        r = self.rig
        st = r.cache.stats()
        return {"dense": len(r.retr.calls), "xbrl": len(r.xb.calls), "provider": getattr(r.prov, "entries", r.prov.calls), "cache": st["stores"] + st["hits"] + st["misses"]}

    def step(self, sid, label, fn, *, expect_status=None, expect_zero=True, expect=None, group="transport"):
        before = self.counts()
        resp = fn()
        after = self.counts()
        delta = {k: after[k] - before[k] for k in before}
        try:
            body = resp.json()
        except Exception:  # noqa: BLE001
            body = {}
        status = resp.status_code
        reason = (body.get("reason_code") or body.get("error") or (body.get("reasons") or [None])[0] or body.get("detail")) if isinstance(body, dict) else None
        ok = (expect_status is None or status in (expect_status if isinstance(expect_status, (tuple, list, set)) else (expect_status,))) and (not expect_zero or not any(delta.values())) and (expect is None or expect(resp, body))
        rec = {"id": sid, "group": group, "mode": self.mode, "label": label, "http": status, "reason": reason, "status": body.get("status") if isinstance(body, dict) else None,
               "outcome_kind": body.get("outcome_kind") if isinstance(body, dict) else None, "session_ref": ref(self.rig.token), "plan_ref": ref(resp.request.headers.get("x-plan-id")),
               "execution_ref": ref(resp.headers.get("x-execution-id")), "replay": resp.headers.get("x-execution-replay"), "backend_delta": delta, "expected_zero": expect_zero, "pass": bool(ok)}
        if isinstance(body, dict) and body.get("accepted_task"):
            t = body["accepted_task"]
            rec["accepted"] = {"cik": t["company"]["cik"], "fy": t["period"]["fiscal_year"], "form": t["form"], "task": t["task"].get("tag") or "narrative_summary"}
        self.rows.append(rec)
        return resp


def raw(a: Audit, path, content, **hdr):
    return a.rig.client.post(path, content=content, headers=a.rig.h(**hdr))


def transport_group(mode) -> list[dict]:
    a = Audit(mode)
    r = a.rig
    path = "/query" if mode == "legacy" else "/query/execute"
    if mode == "legacy":
        digest = plan = None
        body = json.dumps({"question": LEGACY_Q}).encode()
    else:
        digest, plan, _ = r.prepare()
        body = json.dumps({"source_question": None, "task": narrative(), "confirmation_digest": digest}).encode()
    z = dict(expect_zero=True)
    a.step("T01", "no session token", lambda: raw(a, path, body, token=None, plan=plan), expect_status=401, **z)
    a.step("T02", "invalid session token", lambda: raw(a, path, body, token="x" * 43, plan=plan), expect_status=401, **z)
    a.step("T03", "Origin: null", lambda: raw(a, path, body, origin="null", plan=plan), expect_status=403, **z)
    a.step("T04", "foreign Origin", lambda: raw(a, path, body, origin="http://evil.example", plan=plan), expect_status=403, **z)
    a.step("T05", "foreign Host header", lambda: raw(a, path, body, host="evil.invalid", plan=plan), expect_status=403, **z)
    foreign_peer = r.new_client("10.1.2.3")                 # SAME app, a non-loopback peer address
    a.step("T06", "non-loopback peer address", lambda: foreign_peer.post(path, content=body, headers=r.h(plan=plan)), expect_status=403, **z)
    a.step("T07", "content-type text/plain", lambda: raw(a, path, body, ctype="text/plain", plan=plan), expect_status=415, **z)
    a.step("T08", "content-type multipart/form-data", lambda: raw(a, path, body, ctype="multipart/form-data; boundary=x", plan=plan), expect_status=415, **z)
    a.step("T09", "no content-type", lambda: raw(a, path, body, ctype=None, plan=plan), expect_status=415, **z)
    a.step("T10", "malformed UTF-8", lambda: raw(a, path, b"\xff\xfe{\"a\":1}", plan=plan), expect_status=(400, 422), **z)
    a.step("T11", "malformed JSON", lambda: raw(a, path, b'{"question": ', plan=plan), expect_status=(400, 422), **z)
    a.step("T12", "duplicate JSON keys", lambda: raw(a, path, b'{"question": "x", "question": "y"}', plan=plan), expect_status=400, **z)
    a.step("T13", "NaN", lambda: raw(a, path, b'{"question": NaN}', plan=plan), expect_status=(400, 422), **z)
    a.step("T14", "Infinity", lambda: raw(a, path, b'{"question": Infinity}', plan=plan), expect_status=(400, 422), **z)
    a.step("T15", "nesting depth 5000", lambda: raw(a, path, b"[" * 5000 + b"]" * 5000, plan=plan), expect_status=400, **z)

    def padded(total, key="pad"):
        if mode == "legacy":
            base = {"question": ""}                          # an over-long question is a business rejection (input guard), never an executable one
            key = "question"
        else:
            base = {"source_question": None, "task": narrative(), "confirmation_digest": digest or "0" * 64, key: ""}
        n = total - len(json.dumps(base, separators=(",", ":")).encode())
        base[key] = "a" * n
        out = json.dumps(base, separators=(",", ":")).encode()
        assert len(out) == total, (len(out), total)
        return out
    edge = padded(65536)
    a.step("T16", "body exactly 64 KiB (declared length) passes the transport check", lambda: raw(a, path, edge, plan=plan), expect=lambda rs, b: rs.status_code != 413, **z)
    a.step("T17", "body 64 KiB + 1 (declared length)", lambda: raw(a, path, padded(65537), plan=plan), expect_status=413, **z)
    a.step("T18", "body exactly 64 KiB (chunked)", lambda: r.client.post(path, content=(edge[i:i + 4096] for i in range(0, len(edge), 4096)), headers=r.h(plan=plan)),
           expect=lambda rs, b: rs.status_code != 413, **z)
    a.step("T19", "body 64 KiB + 1 (chunked)", lambda: r.client.post(path, content=(padded(65537)[i:i + 4096] for i in range(0, 65537, 4096)), headers=r.h(plan=plan)), expect_status=413, **z)
    a.step("T20", "missing Origin header with a valid session (observed policy: non-browser callers have no Origin)", lambda: raw(a, path, body, plan=plan), expect=lambda rs, b: rs.status_code == 200, expect_zero=False)
    return a.rows


def session_limit_group() -> list[dict]:
    a = Audit("legacy")
    rows = []
    statuses = [a.rig.client.post("/session", headers={"Host": HOST}).status_code for _ in range(22)]            # 1 already issued by login()
    ok = statuses.count(200) == 19 and statuses[-1] == 429
    rows.append({"id": "T21", "group": "transport", "mode": "legacy", "label": "session issuance limit (20/min per process)", "http": statuses[-1], "reason": "rate_limited",
                 "statuses": statuses, "backend_delta": {"dense": 0, "xbrl": 0, "provider": 0, "cache": 0}, "expected_zero": True, "pass": ok and not any(a.counts().values())})
    return rows


def authority_group(mode) -> list[dict]:
    clock = Clock()
    a = Audit(mode, cfg=rb.BoundaryConfig(clock=clock))
    r = a.rig
    T = narrative()

    def ex(digest, plan, task=None, source=None, **hdr):
        return r.post("/query/execute", {"source_question": source, "task": task or T, "confirmation_digest": digest}, plan=plan, **hdr)
    # source-only and invalid scope (preview side effects)
    a.step("A01", "source-only prepare (no typed task)", lambda: r.post("/query/prepare", {"source_question": "What was ACME CORP basic EPS in fiscal 2019?", "task": None}), expect_status=200,
           expect=lambda rs, b: b["status"] == "needs_selection" and b["confirmation_digest"] is None and b["canonical_task"] is None, group="authority")
    for sid, label, task, reason in (
            ("A02", "unsupported form 10-Q", {**xbrl(), "form": "10-Q"}, "form_unsupported"), ("A03", "two companies in one task", {**xbrl(), "company": {"cik": [111, 600]}}, "task_invalid"),
            ("A04", "unknown CIK", xbrl(cik=99999999), "company_unknown"), ("A05", "dense-only CIK from the real inventory (no registrant record)", xbrl(cik=20), "company_unknown"),
            ("A06", "ambiguous shared name", {**xbrl(), "company": {"name": "DISNEYLAND CO"}}, "company_ambiguous"), ("A07", "unreviewed alias typed as a name", {**xbrl(), "company": {"name": "ACME"}}, "company_unknown"),
            ("A08", "unexpected tag", xbrl(tag="NotARegisteredTag"), "task_invalid"), ("A09", "XBRL year outside 2016-2020", xbrl(fy=2015), "period_unsupported"),
            ("A10", "narrative year outside 1993-2020", narrative(fy=2021), "period_unsupported"),
            ("A11", "nine topics", {**narrative(), "task": {"kind": "narrative_summary", "topics": [f"t{i}" for i in range(9)]}}, "task_invalid")):
        a.step(sid, label, lambda t=task: r.post("/query/prepare", {"source_question": None, "task": t}), expect_status=200,
               expect=lambda rs, b, reason=reason: b["status"] in ("rejected", "needs_selection") and reason in b["reasons"] and b["confirmation_digest"] is None, group="authority")
    # execute-side authority
    digest, plan, _ = r.prepare(T)
    a.step("A12", "execute with no plan id", lambda: ex(digest, None), expect=lambda rs, b: b["status"] == "rejected" and b["reason_code"] == "plan_required", group="authority")
    a.step("A13", "execute with a digest that does not match", lambda: ex("0" * 64, plan), expect=lambda rs, b: b["status"] == "rejected", group="authority")
    a.step("A14", "execute with fields edited after preview", lambda: ex(digest, plan, task=narrative(fy=2018)), expect=lambda rs, b: b["status"] == "rejected", group="authority")
    d2, p2, _ = r.prepare(T, )                                  # a plan bound to a source note
    d3 = r.post("/query/prepare", {"source_question": "note one", "task": T}).json()["confirmation_digest"]
    p3 = r.post("/query/prepare", {"source_question": "note one", "task": T}).headers["x-plan-id"]
    a.step("A15", "stale source note (digest was minted for another note)", lambda: ex(d3, p3, source="note two"), expect=lambda rs, b: b["status"] == "rejected", group="authority")
    d4, p4, _ = r.prepare(T)
    clock.t += 601
    a.step("A16", "expired plan (clock +601 s)", lambda: ex(d4, p4), expect=lambda rs, b: b["status"] == "rejected" and b["reason_code"] in ("plan_expired", "plan_invalid"), group="authority")
    restarted = Rig(mode)
    restarted.login()
    a.step("A17", "restarted server (a new app): old plan + old digest, fresh session", lambda: restarted.post("/query/execute", {"source_question": None, "task": T, "confirmation_digest": digest}, plan=plan),
           expect=lambda rs, b: b["status"] == "rejected" and restarted.untouched(), group="authority")
    a.rows[-1]["note"] = "backend delta is measured on the RESTARTED app's own spies (restarted.untouched())"
    d5, p5, _ = r.prepare(T)
    s2 = r.session()
    a.step("A18", "cross-session plan", lambda: r.post("/query/execute", {"source_question": None, "task": T, "confirmation_digest": d5}, plan=p5, token=s2),
           expect=lambda rs, b: b["status"] == "rejected" and b["reason_code"] == "plan_invalid", group="authority")
    # valid + replay
    a.step("A19", "valid supported narrative task (same session, same plan)", lambda: ex(d5, p5), expect_zero=False, group="authority",
           expect=lambda rs, b: b["status"] == "answered" and b["accepted_task"]["company"]["cik"] == 111 and b["accepted_task"]["period"]["fiscal_year"] == 2019 and b["accepted_task"]["form"] == "10-K")
    seq = [a.step(f"A20.{i}", f"sequential replay #{i}", lambda: ex(d5, p5), expect_zero=True, group="authority", expect=lambda rs, b: b["status"] == "answered" and rs.headers.get("x-execution-replay") == "true") for i in (1, 2)]
    a.rows[-2]["note"] = a.rows[-1]["note"] = "replays return the stored result: provider/dense/xbrl delta 0"
    # exact structured fact
    dx, px, _ = r.prepare(xbrl())
    r.xb.facts[(111, 2019, BASIC)] = 1.5
    a.step("A21", "valid exact XBRL fact", lambda: r.post("/query/execute", {"source_question": None, "task": xbrl(), "confirmation_digest": dx}, plan=px), expect_zero=False, group="authority",
           expect=lambda rs, b: b["route"] == "structured_xbrl" and b["citations"] == ["0000111-20-000001"] and b["accepted_task"]["task"]["tag"] == BASIC)
    before = a.counts()
    a.rows[-1]["note"] = f"after this step: dense calls {a.counts()['dense']} (only the narrative run), xbrl {a.counts()['xbrl']}"
    # cache-hit and cross-FY isolation
    d6, p6, _ = r.prepare(T)
    a.step("A22", "same task, new plan: cache hit, scoped result", lambda: ex(d6, p6), expect_zero=False, group="authority",
           expect=lambda rs, b: b["status"] == "answered" and b["citations"] == ["d1.htm::chunk1"])
    a.rows[-1]["note"] = "dense delta 0 expected (cache hit); provider runs again; citation still the in-scope chunk"
    T18 = narrative(fy=2018)
    d7, p7, _ = r.prepare(T18)
    a.step("A23", "different FY: new retrieval, FY-2018 evidence only, no reuse of FY-2019 rows", lambda: r.post("/query/execute", {"source_question": None, "task": T18, "confirmation_digest": d7}, plan=p7),
           expect_zero=False, group="authority", expect=lambda rs, b: b["status"] == "answered" and b["citations"] == ["d2.htm::chunk2"] and r.retr.calls[-1][1] == {"cik": 111, "fiscal_year": 2018})
    return a.rows


def concurrency_group(mode) -> list[dict]:
    rows = []
    rig = Rig(mode, provider=GatedProvider()).login()
    d, p, _ = rig.prepare()
    body = {"source_question": None, "task": narrative(), "confirmation_digest": d}
    rig.prov.gate = True
    box = {}
    th = threading.Thread(target=lambda: box.setdefault("r", rig.post("/query/execute", body, plan=p)))
    th.start()
    assert rig.prov.entered.wait(15)
    dup = rig.post("/query/execute", body, plan=p)
    rig.prov.release.set()
    th.join(20)
    first = box["r"]
    rows.append({"id": "A24", "group": "authority", "mode": mode, "label": "simultaneous duplicate while the first run is in flight", "http": dup.status_code, "reason": dup.json().get("error"),
                 "first_http": first.status_code, "first_status": first.json().get("status"), "backend_delta": {"dense": len(rig.retr.calls), "xbrl": len(rig.xb.calls), "provider": rig.prov.entries, "cache": 0},
                 "expected_zero": False, "pass": dup.status_code == 409 and first.json().get("status") == "answered" and rig.prov.entries == 1 and len(rig.retr.calls) == 1,
                 "note": "totals for the whole scenario: ONE dense call and ONE provider entry for two requests"})
    rig = Rig(mode, provider=GatedProvider()).login()
    rig.prov.boom = True
    d, p, _ = rig.prepare()
    body = {"source_question": None, "task": narrative(), "confirmation_digest": d}
    first = rig.post("/query/execute", body, plan=p)
    retry = rig.post("/query/execute", body, plan=p)
    rows.append({"id": "A25", "group": "authority", "mode": mode, "label": "forced provider failure, then retry of the same plan", "http": first.status_code, "retry_http": retry.status_code,
                 "retry_reason": retry.json().get("reason_code"), "backend_delta": {"dense": len(rig.retr.calls), "xbrl": len(rig.xb.calls), "provider": rig.prov.entries, "cache": 0}, "expected_zero": False,
                 "pass": first.status_code == 503 and retry.json().get("reason_code") == "execution_failed" and rig.prov.entries == 1 and "provider down" not in json.dumps(first.json()),
                 "note": "the plan is consumed on failure: a retry needs a deliberate new Preview (exactly-once billing across a crash is NOT guaranteed)"})
    return rows


def legacy_and_compat_group() -> list[dict]:
    rows = []
    a = Audit("legacy")
    a.step("L01", "legacy /query, no session", lambda: a.rig.client.post("/query", content=json.dumps({"question": LEGACY_Q}).encode(), headers={"Host": HOST, "Content-Type": "application/json"}),
           expect_status=401, group="legacy")
    a.step("L02", "legacy /query, valid session: prose executes BY DESIGN (unreviewed local-only exposure; not an Option A claim)", lambda: a.rig.post("/query", {"question": LEGACY_Q}),
           expect_status=200, expect_zero=False, group="legacy", expect=lambda rs, b: b["status"] in ("answered", "rejected"))
    rows += a.rows
    for mode in (CONFIRMED, WB):
        b = Audit(mode)
        b.step("L03", f"{mode} /query with prose: never executable", lambda: b.rig.post("/query", {"question": LEGACY_Q}), expect_status=200, group="compat",
               expect=lambda rs, body: body["status"] == "rejected" and body["reason_code"] == "scope_confirmation_required")
        rows += b.rows
    return rows


def entrypoint_checks() -> list[dict]:
    out = []
    try:
        app_module.create_app(dependencies=None, request_boundary="off")
        out.append({"id": "E01", "label": "create_app(dependencies=None, request_boundary='off') must be refused", "pass": False})
    except ValueError as exc:
        out.append({"id": "E01", "label": "create_app(dependencies=None, request_boundary='off') is refused", "detail": str(exc)[:90], "pass": True})
    out.append({"id": "E02", "label": "local_server refuses a non-loopback --host (exit code 2, nothing started)", "detail": local_main(["--host", "0.0.0.0"]), "pass": local_main(["--host", "0.0.0.0"]) == 2})
    src = (ROOT / "src" / "api" / "local_server.py").read_text(encoding="utf-8")
    out.append({"id": "E03", "label": "local_server has no flag that can turn the boundary off", "pass": "request_boundary=\"enforce\"" in src and "\"off\"" not in src and "--no-boundary" not in src})
    return out


# ----------------------------------------------------------------------------------------------------------- output policy (workbench)
class Boom(Provider):
    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def generate(self, request):
        self.calls += 1
        raise self.exc


def output_group() -> list[dict]:
    rows = []

    def case(sid, label, *, text=None, prov=None, mutate=None, task=None, facts=None, expect, provider_calls):
        rig = Rig(WB, provider=prov or Provider(text), facts=facts)
        rig.login()
        if mutate:
            mutate(rig)
        t = task or narrative()
        digest, plan, _ = rig.prepare(t)
        before = {"dense": len(rig.retr.calls), "xbrl": len(rig.xb.calls), "provider": rig.prov.calls}
        resp = rig.execute(digest, plan, t)
        body = resp.json()
        delta = {"dense": len(rig.retr.calls) - before["dense"], "xbrl": len(rig.xb.calls) - before["xbrl"], "provider": rig.prov.calls - before["provider"]}
        ok = expect(resp, body) and delta["provider"] == provider_calls
        rows.append({"id": sid, "group": "output", "mode": WB, "label": label, "http": resp.status_code, "status": body.get("status"), "outcome_kind": body.get("outcome_kind"),
                     "reason": body.get("reason_code"), "citations": body.get("citations"), "backend_delta": delta, "pass": bool(ok)})
    kind = lambda k, st="rejected": (lambda rs, b: b.get("outcome_kind") == k and b.get("status") == st)  # noqa: E731
    case("O01", "emoji-only output", text="\U0001F600", expect=kind("generation_failed"), provider_calls=1)
    case("O02", "empty output", text="", expect=kind("generation_failed"), provider_calls=1)
    case("O03", "whitespace/zero-width output", text="​ ﻿", expect=kind("generation_failed"), provider_calls=1)
    case("O04", "punctuation-only '[[ ]]'", text="[[ ]]", expect=kind("generation_failed"), provider_calls=1)
    case("O05", "substantive uncited prose", text="The registrant describes its workforce.", expect=kind("abstained"), provider_calls=1)
    case("O06", "honest uncited insufficiency", text="The filings do not contain enough information.", expect=kind("abstained"), provider_calls=1)
    case("O07", "cited substantive prose", text="Workforce details. " + CITE, expect=lambda rs, b: b["outcome_kind"] == "answered" and b["citations"] == ["d1.htm::chunk1"], provider_calls=1)
    case("O08", "short cited numeric '42'", text="42 " + CITE, expect=lambda rs, b: b["outcome_kind"] == "answered" and b["answer"].startswith("42"), provider_calls=1)
    case("O09", "citation of another company's chunk", text="Workforce. [d4.htm::chunk4]", expect=kind("no_evidence"), provider_calls=1)
    case("O10", "citation of another fiscal year's chunk", text="Workforce. [d2.htm::chunk2]", expect=kind("no_evidence"), provider_calls=1)
    case("O11", "provider exception -> sanitized 503", prov=Boom(RuntimeError("secret detail")), expect=lambda rs, b: rs.status_code == 503 and "secret" not in json.dumps(b), provider_calls=1)
    case("O12", "provider timeout -> sanitized 503", prov=Boom(TimeoutError("slow")), expect=lambda rs, b: rs.status_code == 503, provider_calls=1)
    case("O13", "provider GenerationError -> sanitized 503", prov=Boom(GenerationError("down")), expect=lambda rs, b: rs.status_code == 503, provider_calls=1)
    case("O14", "no evidence: provider never invoked", text="x", mutate=lambda rig: rig.retr.corpus.clear(), expect=kind("no_evidence"), provider_calls=0)
    def no_accession(rig):
        orig = rig.xb.lookup

        def lookup(**kw):
            res = orig(**kw)
            res.adsh = None                      # a fact row whose accession provenance is missing
            return res
        rig.xb.lookup = lookup
    case("O15", "structured fact with a missing accession -> no_evidence, no dense fallback", task=xbrl(), mutate=no_accession, text="x", facts={(111, 2019, BASIC): 1.5},
         expect=lambda rs, b: b.get("outcome_kind") == "no_evidence" and b.get("answer") is None, provider_calls=0)
    case("O16", "cache poisoning: retriever returns a wrong-FY row for the requested FY -> filtered, provider never invoked", text="x", mutate=lambda rig: setattr(rig.retr, "forced", [row(2, fy=2018)]),
         expect=kind("no_evidence"), provider_calls=0)
    case("O17", "retriever returns another company's row -> filtered, provider never invoked", text="x", mutate=lambda rig: setattr(rig.retr, "forced", [row(4, cik=600)]), expect=kind("no_evidence"), provider_calls=0)
    return rows


# ----------------------------------------------------------------------------------------------------------- mutation battery
@contextlib.contextmanager
def section(bad: set, tag: str):
    """B7u5 harness revision 2: each oracle section fails independently, so a mutant that breaks LATER requests (e.g. a boundary that no longer issues usable sessions) cannot erase an
    EARLIER finding. A crash inside a section is recorded as `crash:<tag>`; it never counts as that mutant's own oracle having fired."""
    try:
        yield
    except Exception:  # noqa: BLE001
        bad.add(f"crash:{tag}")


def battery() -> set[str]:
    bad: set[str] = set()
    path = "/query/execute"
    with section(bad, "untrusted_request_succeeds"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d, p, _ = rig.prepare()
        body = {"source_question": None, "task": narrative(), "confirmation_digest": d}
        r = rig.client.post(path, content=json.dumps(body).encode(), headers=rig.h(token=None, plan=p))
        if r.status_code != 401 or rig.counts()["provider"]:
            bad.add("untrusted_request_succeeds")
        # end to end WITHOUT any session: preview must be refused at the boundary and nothing may run
        pr = rig.client.post("/query/prepare", content=json.dumps({"source_question": None, "task": narrative()}).encode(), headers=rig.h(token=None))
        if pr.status_code != 401:
            bad.add("untrusted_request_succeeds")
    with section(bad, "forged_confirmation_accepted"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d, p, _ = rig.prepare()
        if rig.execute("0" * 64, p, narrative()).json().get("status") == "answered":
            bad.add("forged_confirmation_accepted")
    with section(bad, "duplicate_run_double_provider"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d, p, _ = rig.prepare()
        for _ in range(3):
            rig.execute(d, p, narrative())
        if rig.counts()["provider"] != 1:
            bad.add("duplicate_run_double_provider")
    with section(bad, "wrong_cik_or_fy_filters"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d, p, _ = rig.prepare()
        rig.execute(d, p, narrative())
        if [f for _q, f in rig.retr.calls] != [{"cik": 111, "fiscal_year": 2019}]:
            bad.add("wrong_cik_or_fy_filters")
    with section(bad, "stale_source_note_accepted"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d = rig.post("/query/prepare", {"source_question": "note one", "task": narrative()}).json()["confirmation_digest"]
        p = rig.post("/query/prepare", {"source_question": "note one", "task": narrative()}).headers["x-plan-id"]
        if rig.post("/query/execute", {"source_question": "note two", "task": narrative(), "confirmation_digest": d}, plan=p).json().get("status") == "answered":
            bad.add("stale_source_note_accepted")
    with section(bad, "hidden_second_company"):
        rig = Rig(WB, provider=Provider("x")).login()
        pr = rig.post("/query/prepare", {"source_question": None, "task": {**xbrl(), "company": {"cik": [111, 600]}}}).json()
        if pr.get("status") == "ready":
            bad.add("hidden_second_company")
    with section(bad, "foreign_evidence_or_citation"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        rig.retr.forced = [row(4, cik=600)]
        d, p, _ = rig.prepare()
        b = rig.execute(d, p, narrative()).json()
        if b.get("status") == "answered" or rig.counts()["provider"] or "d4.htm::chunk4" in json.dumps(b):
            bad.add("foreign_evidence_or_citation")
    with section(bad, "no_evidence_provider_invocation"):
        rig = Rig(WB, provider=Provider("x")).login()
        rig.retr.corpus.clear()
        d, p, _ = rig.prepare()
        rig.execute(d, p, narrative())
        if rig.counts()["provider"]:
            bad.add("no_evidence_provider_invocation")
    with section(bad, "unscoped_fall_through"):
        rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
        d, p, _ = rig.prepare()
        rig.execute(d, p, narrative())
        if any(f == {} for _q, f in rig.retr.calls) or not rig.retr.calls:
            bad.add("unscoped_fall_through")
    with section(bad, "punctuation_only_classified_answered"):
        rig = Rig(WB, provider=Provider("😀")).login()
        d, p, _ = rig.prepare()
        b = rig.execute(d, p, narrative()).json()
        if b.get("status") == "answered" or b.get("outcome_kind") != "generation_failed":
            bad.add("punctuation_only_classified_answered")
    return bad


class Patch:
    def __init__(self):
        self.undo = []

    def setattr(self, obj, name, value):
        self.undo.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)

    def revert(self):
        for obj, name, old in reversed(self.undo):
            setattr(obj, name, old)


def mutants() -> list[tuple[str, str, object]]:
    def m_untrusted(p):
        # revision 3: the boundary rejects when check_session is FALSY, so the fault ("untrusted request succeeds") is a check that always returns a truthy session id
        p.setattr(rb.RequestBoundaryMiddleware, "check_session", lambda self, h: "anonymous-session")

    def m_forged(p):
        orig = qc.ContractEngine.authorize

        def mutated(self, body):
            r = self._evaluate(body)
            if isinstance(body, dict) and r["status"] == "ready":
                body = {**body, "confirmation_digest": r["confirmation_digest"]}
            return orig(self, body)
        p.setattr(qc.ContractEngine, "authorize", mutated)

    def m_dup(p):
        orig = rb.PlanStore.begin

        def mutated(self, plan_id, session, digest):
            pl = self._p.get(plan_id) if isinstance(plan_id, str) else None
            if pl is not None and pl.state == "done":
                pl.state = "prepared"
            return orig(self, plan_id, session, digest)
        p.setattr(rb.PlanStore, "begin", mutated)

    def m_shift(p):
        orig = service.execute_authorized

        def mutated(authorized, **kw):
            object.__setattr__(authorized, "fiscal_year", authorized.fiscal_year + 1) if authorized.fiscal_year else None
            object.__setattr__(authorized, "cik", authorized.cik + 1)
            return orig(authorized, **kw)
        p.setattr(app_module, "execute_authorized", mutated)

    def m_source(p):
        orig = qc.ContractEngine._digest_for
        p.setattr(qc.ContractEngine, "_digest_for", lambda self, canonical, source: orig(self, canonical, None))

    def m_second(p):
        orig = qc.ContractEngine._evaluate

        def mutated(self, body):
            b = copy.deepcopy(body)
            c = ((b or {}).get("task") or {}).get("company") if isinstance(b, dict) and isinstance(b.get("task"), dict) else None
            if isinstance(c, dict) and isinstance(c.get("cik"), list):
                c["cik"] = c["cik"][0]
            return orig(self, b)
        p.setattr(qc.ContractEngine, "_evaluate", mutated)

    def m_foreign(p):
        p.setattr(minimal, "_row_in_scope", lambda *a, **k: True)

    def m_noevid(p):
        orig = minimal.MinimalGenerator.answer

        def mutated(self, question, **kw):
            res = orig(self, question, **kw)
            if res.answer == minimal.NO_EVIDENCE_ABSTENTION_MESSAGE:
                self._provider.generate(types_request())
            return res
        p.setattr(minimal.MinimalGenerator, "answer", mutated)

    def m_unscoped(p):
        orig = minimal.MinimalGenerator.answer
        p.setattr(minimal.MinimalGenerator, "answer", lambda self, question, **kw: orig(self, question, **{**kw, "retrieval_filters": {}}))

    def m_punct(p):
        p.setattr(service, "classify_workbench_dense_answer", lambda text, cites: "answered")
    return [("untrusted_request_succeeds", "boundary session check always accepts", m_untrusted), ("forged_confirmation_accepted", "authorize() trusts any digest", m_forged),
            ("duplicate_run_double_provider", "a consumed plan can be run again", m_dup), ("wrong_cik_or_fy_filters", "execution filters shifted by one CIK/FY", m_shift),
            ("stale_source_note_accepted", "digest ignores the source note", m_source), ("hidden_second_company", "a CIK list is silently narrowed to its first element", m_second),
            ("foreign_evidence_or_citation", "row scope check disabled", m_foreign), ("no_evidence_provider_invocation", "provider called even with no evidence", m_noevid),
            ("unscoped_fall_through", "retrieval filters dropped", m_unscoped), ("punctuation_only_classified_answered", "output classifier always says answered", m_punct)]


def types_request():
    from src.generation.provider import GenerationRequest
    return GenerationRequest(system_prompt="s", user_prompt="u", temperature=0.0, cacheable_prefix_len=0)


def run_mutants() -> dict:
    control = battery()
    res = []
    for name, desc, apply in mutants():
        p = Patch()
        try:
            apply(p)
            flagged = battery()
        except Exception as exc:  # noqa: BLE001 - a mutant that crashes the app is still "flagged", but record it as such
            flagged = {f"crash:{type(exc).__name__}"}
        finally:
            p.revert()
        res.append({"mutant": name, "fault": desc, "flagged_by": sorted(flagged), "caught": name in flagged, "caught_only_by_other_oracle": bool(flagged) and name not in flagged})
    return {"utc": datetime.now(timezone.utc).isoformat(), "control_clean": control == set(), "control_findings": sorted(control), "all_caught": all(m["caught"] for m in res), "mutants": res}


# ----------------------------------------------------------------------------------------------------------- catalogue / corpus
def catalogue_checks() -> list[dict]:
    cat = json.loads((ROOT / "configs" / "group3_entity_catalogue_v1.json").read_text(encoding="utf-8"))
    inv = json.loads((ROOT / "configs" / "group3_dense_coverage_inventory_v1.json").read_text(encoding="utf-8"))
    out = []
    out.append({"id": "C01", "label": "catalogue checksum recomputes to the stored value", "pass": wc._catalogue_checksum(cat) == cat["checksum"], "checksum": cat["checksum"][:12]})
    out.append({"id": "C02", "label": "inventory pair hash recomputes; complete=true; version 56; identity 158e6b06…", "pass": wc._pairs_checksum(inv["pairs"]) == inv["pairs_sha256"] and inv["complete"] is True
                and inv["table_version"] == 56 and inv["index_identity_hash"].startswith("158e6b06") and inv["row_count_manifest"] == 10_487_096})
    official = [a for a in cat["aliases"] if a["alias_type"] in ("official_name", "former_legal_name")]
    shared = {a["key"] for a in official if len(a["ciks"]) > 1}
    legacy = [a for a in cat["aliases"] if a["alias_type"] in ("verified_short_name", "legal_name_variant") and a["status"] == "proposed"]
    quarantined = [a for a in cat["aliases"] if a["status"] == "quarantined"]
    out.append({"id": "C03", "label": "53 shared normalized names keep all CIKs", "count": len(shared), "pass": len(shared) == 53})
    out.append({"id": "C04", "label": "31 legacy aliases: proposed, zero independent reviewers, none user-facing", "count": len(legacy),
                "pass": len(legacy) == 31 and all(not a["ciks"] == [] and [r for r in a["reviewers"] if "developer" not in r] == [] for a in legacy) and not any(a["status"] == "reviewed" for a in cat["aliases"])})
    out.append({"id": "C05", "label": "27 quarantined seeds carry no CIK and are not searchable", "count": len(quarantined), "pass": len(quarantined) == 27 and all(not a["ciks"] for a in quarantined)})
    probe = lambda **o: (lambda: {"index_identity_hash": inv["index_identity_hash"], "table_version": inv["table_version"], "row_count": inv["row_count_manifest"], **o})  # noqa: E731
    good = wc.WorkbenchCatalogue.from_documents(cat, inv, identity_probe=probe())
    cases = {"fresh": (good, True)}
    for name, kw in (("version", {"table_version": 57}), ("identity", {"index_identity_hash": "c" * 64}), ("row_count", {"row_count": 1}), ("row_count_unavailable", {"row_count": None})):
        cases[name] = (wc.WorkbenchCatalogue.from_documents(cat, inv, identity_probe=probe(**kw)), False)
    cases["lookup_error"] = (wc.WorkbenchCatalogue.from_documents(cat, inv, identity_probe=lambda: 1 / 0), False)
    ok = True
    detail = {}
    for name, (w, fresh) in cases.items():
        st = w.coverage(1750, 2017)["dense"]["fy_state"]
        detail[name] = st
        ok &= (w.inventory_fresh == fresh) and ((st == "present") if fresh else (st == "unverified"))
    out.append({"id": "C06", "label": "dense coverage: fresh -> present; version/identity/row-count mismatch or lookup error -> unverified", "detail": detail, "pass": ok})
    dense_only = next(c for c in sorted({int(c) for c, y, k in inv["pairs"]}) if str(c) not in cat["coverage"])
    cand = good.search(str(dense_only))["candidates"][0]
    out.append({"id": "C07", "label": "dense-only CIK: nameless, indexed metadata only", "cik": dense_only, "pass": cand["name"] is None and cand["identified"] is False})
    cov = good.coverage(1750, 2017)
    out.append({"id": "C08", "label": "XBRL submissions, XBRL facts and exact-fact eligibility are separate fields; exact eligibility is never asserted from the catalogue",
                "pass": {"xbrl_submissions", "xbrl_facts", "exact_fact_eligibility"} <= set(cov) and cov["exact_fact_eligibility"] == "checked only when the task is run"})
    return out


def run_real(skip: bool) -> list[dict]:
    if skip:
        return [{"id": "R00", "label": "real-index scripts", "pass": None, "status": "NOT RUN (--skip-real)"}]
    out = []
    for sid, script, label in (("R01", "scripts/b7u4a_real_index_binding.py", "real app + real index binding matrix (13 cases) + live predicate-scoped cross-check"),
                               ("R02", "scripts/b7u4a_real_authority.py", "real app authority probes (15) incl. dense-only CIK and exact XBRL")):
        t0 = time.time()
        p = subprocess.run([sys.executable, "-u", str(ROOT / script)], cwd=ROOT, capture_output=True, text=True, timeout=900, env={**__import__("os").environ, "HF_HUB_OFFLINE": "1", "PYTHONDONTWRITEBYTECODE": "1"})
        tail = [l for l in p.stdout.splitlines() if '"all_pass"' in l or '"cases"' in l or '"probes"' in l or 'unauthorized_probe_backend_calls_total' in l or '"failed"' in l]
        out.append({"id": sid, "label": label, "returncode": p.returncode, "pass": p.returncode == 0, "summary_lines": [l.strip() for l in tail], "elapsed_s": round(time.time() - t0, 1),
                    "note": "run WITHOUT --write: no B7u4a evidence file was modified"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-real", action="store_true")
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--skip-mutants", action="store_true")
    ap.add_argument("--mutants-only", action="store_true", help="harness revision 2: re-run ONLY the mutant battery and write results/group3_b7u5_mutants.json (run 1 is preserved separately)")
    a = ap.parse_args()
    if a.mutants_only:
        mut = run_mutants()
        mut["harness_revision"] = 3
        mut["supersedes"] = ["results/group3_b7u5_mutants_run1.json (run 1: flagged only by a crash because a later oracle section aborted the battery)",
                             "results/group3_b7u5_mutants_rev2_raw.json (revision 2: the mutant was inverted - it made the boundary reject everything instead of accept everything)"]
        MUT_OUT.write_text(json.dumps(mut, indent=1) + chr(10), encoding="utf-8")
        print(json.dumps({"control_clean": mut["control_clean"], "all_caught": mut["all_caught"], "mutants": {m["mutant"]: (m["caught"], m["flagged_by"]) for m in mut["mutants"]}}, indent=1))
        return 0 if mut["control_clean"] and mut["all_caught"] else 1
    matrix = []
    for mode in MODES:
        matrix += transport_group(mode)
    matrix += session_limit_group()
    for mode in (CONFIRMED, WB):
        matrix += authority_group(mode)
        matrix += concurrency_group(mode)
    matrix += legacy_and_compat_group()
    entry = entrypoint_checks()
    outputs = output_group()
    cats = catalogue_checks()
    real = run_real(a.skip_real)
    mut = {"skipped": True} if a.skip_mutants else run_mutants()
    unauthorized = [r for r in matrix if r.get("expected_zero") and any(r["backend_delta"].values())]
    doc = {"task": "4.B7u5", "track": "T1", "utc": datetime.now(timezone.utc).isoformat(), "independence": "NONE: developer-side, same model lineage as the candidate",
           "scope_notes": ["TestClient rejection = server acceptance evidence only, not browser/CSRF proof", "fake provider: mechanical citation validity only, NOT factual support",
                           "exactly-once billing across a crash is NOT guaranteed", "multiple workers, reverse proxy, DNS rebinding, LAN/public exposure: UNVERIFIED and release-blocking"],
           "transport_and_authority_matrix": matrix, "entrypoint_checks": entry, "output_policy_cases": outputs, "catalogue_and_corpus_checks": cats, "real_index_and_app": real, "mutants": mut,
           "summary": {"matrix_requests": len(matrix), "matrix_failed": [r["id"] + "/" + r["mode"] for r in matrix if not r["pass"]], "unauthorized_backend_calls": len(unauthorized),
                       "entrypoint_failed": [e["id"] for e in entry if not e["pass"]], "output_failed": [o["id"] for o in outputs if not o["pass"]], "catalogue_failed": [c["id"] for c in cats if not c["pass"]],
                       "real_failed": [r["id"] for r in real if r["pass"] is False], "mutants_all_caught": mut.get("all_caught"), "control_clean": mut.get("control_clean")}}
    Path(a.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not a.skip_mutants:
        MUT_OUT.write_text(json.dumps(mut, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"], indent=1))
    s = doc["summary"]
    return 0 if not (s["matrix_failed"] or s["unauthorized_backend_calls"] or s["entrypoint_failed"] or s["output_failed"] or s["catalogue_failed"] or s["real_failed"]) and (a.skip_mutants or (s["mutants_all_caught"] and s["control_clean"])) else 1


if __name__ == "__main__":
    raise SystemExit(main())

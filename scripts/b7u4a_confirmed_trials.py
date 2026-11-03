"""B7u4a Phase 2: finite, PREDECLARED trials for the intermittent `confirmed_scope_v1` browser failure seen in B7u4 (N1 ERROR 'could not select 10-K' and S1 FAIL one second later).

    python scripts/b7u4a_confirmed_trials.py --phase prefix|postfix --kinds race,natural --trials-race 10 --trials-natural 30 --modes confirmed_scope_v1,workbench_v1

Predeclared trial kinds (written to artifacts/group3_b7u4a_logs/confirmed_trials_plan.txt before the first run):
  race     deterministic: the server delays /query/prepare by 900 ms; the user submits an original note, then IMMEDIATELY clicks the Company field and types a CIK with real input
           events. Correct behaviour: when the delayed preview chain finishes, focus is still in the Company field and the digits are in it. Observed (suspected): the chat box steals focus.
  natural  the B7u4 failing sequence at natural speed: scenarios N1 then S1 (scripts/b7u4_browser.py, unmodified) back to back in one browser.
Records (raw, append-only) -> results/group3_b7u4a_confirmed_mode_browser.jsonl, one JSON object per trial with a unique id. Nothing in the frozen B7u4 traces is touched."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import b7u4_browser as b  # noqa: E402

OUT = ROOT / "results" / "group3_b7u4a_confirmed_mode_browser.jsonl"
PLAN = ROOT / "artifacts" / "group3_b7u4a_logs" / "confirmed_trials_plan.txt"


def trial_race(ctx, mode):
    b.load(ctx)
    ctx.srv.post("/delay?prepare=900")
    br = ctx.br
    b.send_note(ctx, "Tell me about the workforce disclosures of this registrant")
    br.click("#scope-company")                                  # the user moves on while the preview chain is still in flight
    br.call("Input.insertText", {"text": "111"})
    expected_prepares = 1          # CORRECTED (ledger): the prefix phase assumed 2 for confirmed mode, but a note with no suggestions triggers exactly one prepare
    done = b._poll(lambda: len([t for t in ctx.srv.trace() if t["path"] == "/query/prepare" and t.get("status") == 200]) >= expected_prepares, 12)
    br.wait("false", 0.35)                                      # short settle after the last response (the focus effect runs right after the chain ends)
    obs = br.eval("({active: document.activeElement && document.activeElement.id, company: document.querySelector('#scope-company').value, chat: document.querySelector('#chat-input').value})")
    ctx.notes["observed"] = obs
    ctx.check("preview chain completed", done)
    ctx.check("focus is still in the Company field", obs["active"] == "scope-company", obs)
    ctx.check("typed digits are in the Company field", obs["company"] == "111", obs)
    ctx.check("nothing leaked into the chat box", obs["chat"] == "", obs)


FOCUS_JS = ("(function(){window.__focus=[];document.addEventListener('focusin',function(e){window.__focus.push(e.target.id||e.target.tagName)},true);})();")


def focus_theft(log):
    """True when the chat box receives focus AFTER a scoped-form control already had it in the same page (the user/harness had moved on)."""
    seen_scope = False
    for fid in log or []:
        if str(fid).startswith("scope-"):
            seen_scope = True
        elif fid == "chat-input" and seen_scope:
            return True
    return False


def trial_natural(ctx, mode):
    verdicts = {}
    for sid in ("N1", "S1"):
        name, exp, vp, fn = b.SCENARIOS[sid]
        sub = b.Ctx(ctx.srv, ctx.br, ctx.phase, ctx.label)
        try:
            fn(sub)
            verdicts[sid] = "PASS" if sub.checks and all(c["ok"] for c in sub.checks) else "FAIL"
            for c in sub.checks:
                ctx.checks.append({"label": f"{sid}: {c['label']}", "ok": c["ok"], "detail": c["detail"]})
        except Exception as exc:  # noqa: BLE001
            verdicts[sid] = f"ERROR {type(exc).__name__}: {str(exc)[:80]}"
            ctx.checks.append({"label": f"{sid}: scenario raised", "ok": False, "detail": verdicts[sid]})
        try:
            log = ctx.br.eval("window.__focus || []")
        except Exception:  # noqa: BLE001
            log = None
        ctx.notes[f"focus_log_{sid}"] = log
        ctx.notes[f"focus_theft_{sid}"] = focus_theft(log)
    ctx.notes["scenario_verdicts"] = verdicts


WB_SUITE = ["V0", "N1", "N2", "S1", "E1", "W4", "D1", "K1", "P1", "C1", "C2", "L1", "R1", "V1"]
CONFIRMED_SUITE = ["V0", "N1", "N2", "S1", "E1", "W4", "D1", "K1", "V1"]


def trial_suite(ctx, mode):
    """Every B7u4 scenario for the mode, paced under the session-issue limit; each scenario's checks are namespaced into this trial's record."""
    verdicts = {}
    for sid in (WB_SUITE if mode == "workbench_v1" else CONFIRMED_SUITE):
        name, exp, vp, fn = b.SCENARIOS[sid]
        ctx.br.viewport(*vp)
        sub = b.Ctx(ctx.srv, ctx.br, ctx.phase, ctx.label)
        try:
            fn(sub)
            verdicts[sid] = "PASS" if sub.checks and all(c["ok"] for c in sub.checks) else "FAIL"
        except Exception as exc:  # noqa: BLE001
            verdicts[sid] = f"ERROR {type(exc).__name__}: {str(exc)[:80]}"
        ctx.checks.append({"label": f"{sid} {name}", "ok": verdicts[sid] == "PASS", "detail": {"verdict": verdicts[sid], "viewport": ctx.br.measure() if sid in ("V0", "V1") else None,
                                                                                            "failed": [c["label"] for c in sub.checks if not c["ok"]]}})
        time.sleep(5)                    # pacing under the 20 sessions/min limit (not an outcome oracle)
    ctx.notes["scenario_verdicts"] = verdicts


def trial_densecopy(ctx, mode):
    b.load(ctx)
    ctx.br.type("#wb-search", "9001")
    ctx.br.key("Enter")
    ctx.check("nameless result shown", ctx.br.wait("document.querySelectorAll('#wb-results .wb-nameless').length === 1", 6))
    txt = (ctx.br.text("#wb-results") or "") + " " + (ctx.br.text("#wb-search-status") or "")
    ctx.notes["text"] = txt[:600]
    for phrase in ("indexed metadata only", "not verified by this catalogue", "not currently executable", "no registrant name is identified"):
        ctx.check(f"says: {phrase}", phrase in txt, txt[:200])
    ctx.check("no pick button for a nameless CIK", ctx.br.eval("document.querySelectorAll('#wb-results .wb-pick').length") == 0)
    ctx.check("does not claim a filing/answer", "filing exists" not in txt.replace("do not show that a filing exists", ""), txt[:200])
    b.fill(ctx, cik="9001", kind="xbrl", fy="2019")
    ctx.br.click("#scope-preview")
    ctx.check("validator rejection shown", ctx.br.wait("document.querySelector('#scope-status').textContent.includes('not in the registry')", 6))
    ctx.check("Run stays disabled; no backend call", b.state(ctx)["run_disabled"] is True and ctx.srv.counters()["provider_entered"] == 0 and ctx.srv.counters()["dense"] == 0)


KINDS = {"race": trial_race, "natural": trial_natural, "suite": trial_suite, "densecopy": trial_densecopy}

NEW_CHAT_VISIBLE = "(function(){const r=document.querySelector('#new-chat-btn').getBoundingClientRect(); return r.width>0 && r.left>=0 && r.right<=window.innerWidth;})()"


def drawer_aware_click(br):
    """At narrow widths the sidebar (and New Chat) is an off-canvas drawer. A real user opens it first with the menu button; so does this wrapper (a real click). The frozen
    B7u4 harness is NOT modified: the wrapper is installed on this run's Browser instance only."""
    orig = br.click

    def click(sel, count=1):
        if sel == "#new-chat-btn" and not br.eval(NEW_CHAT_VISIBLE):
            orig("#sidebar-open-btn")
            br.wait("document.querySelector('#sidebar').classList.contains('is-open')", 3)
            br.wait(NEW_CHAT_VISIBLE, 3)
        return orig(sel, count)
    br.click = click


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
    ap.add_argument("--kinds", default="race,natural")
    ap.add_argument("--modes", default="confirmed_scope_v1,workbench_v1")
    ap.add_argument("--trials-race", type=int, default=10)
    ap.add_argument("--trials-natural", type=int, default=30)
    ap.add_argument("--port", type=int, default=8140)
    ap.add_argument("--cdp-port", type=int, default=9360)
    ap.add_argument("--viewport", default="1280x900")
    ap.add_argument("--min-trial-seconds", type=float, default=0.0, help="pace trials (session issuance is limited to 20/min per process by the B7u3 boundary)")
    ap.add_argument("--no-plan", action="store_true")
    ap.add_argument("--static", default=None, help="serve this static dir (used to re-run the PRE-fix UI from the verified backup)")
    a = ap.parse_args()
    w, h = (int(x) for x in a.viewport.split("x"))
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    if not a.no_plan and not PLAN.exists():
        PLAN.write_text(__doc__ + f"\nCounts: race x{a.trials_race} per mode; natural x{a.trials_natural} per mode; modes={a.modes}; written_utc={datetime.now(timezone.utc).isoformat()}\n", encoding="utf-8")
    recs = []
    for mode in a.modes.split(","):
        srv = b.Server(mode=mode, port=a.port, control=a.port + 1, static=a.static)
        br = b.Browser(port=a.cdp_port)
        try:
            br.viewport(w, h)
            drawer_aware_click(br)
            br.call("Page.addScriptToEvaluateOnNewDocument", {"source": FOCUS_JS})        # diagnostic only: records focus targets, changes nothing
            for kind in a.kinds.split(","):
                n = a.trials_race if kind == "race" else (1 if kind in ("suite", "densecopy") and a.trials_natural > 1 else a.trials_natural)
                for i in range(1, n + 1):
                    ctx = b.Ctx(srv, br, a.phase, "b7u4a")
                    rec = {"id": f"b7u4a-{a.phase}-{kind}-{mode}-{i:03d}", "ts": datetime.now(timezone.utc).isoformat(), "phase": a.phase, "mode": mode, "kind": kind, "trial": i,
                           "browser": br.version, "requested_viewport": [w, h]}
                    t0 = time.time()
                    try:
                        KINDS[kind](ctx, mode)
                        rec["verdict"] = "PASS" if ctx.checks and all(c["ok"] for c in ctx.checks) else "FAIL"
                    except Exception as exc:  # noqa: BLE001
                        rec["verdict"] = "ERROR"
                        rec["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
                    rec["elapsed_s"] = round(time.time() - t0, 2)
                    rec["paced_min_trial_seconds"] = a.min_trial_seconds
                    left = a.min_trial_seconds - (time.time() - t0)
                    pace_after = max(0.0, left)
                    rec["checks"], rec["notes"] = ctx.checks, ctx.notes
                    try:
                        rec["viewport_measured"] = br.measure()
                        rec["page_errors"] = list(br.page_errors)
                        del br.page_errors[:]
                        c = srv.counters()
                        rec["backend_deltas"] = {k: c[k] for k in ("dense", "xbrl", "provider_entered", "provider_completed")}
                        rec["trace"] = [{k: t.get(k) for k in ("method", "path", "status", "has_token", "has_plan")} for t in srv.trace()]
                    except Exception:  # noqa: BLE001
                        pass
                    recs.append(rec)
                    with open(OUT, "a", encoding="utf-8") as f:
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    if pace_after:
                        time.sleep(pace_after)          # deliberate rate pacing, not an outcome oracle
                    print(f"{rec['id']} {rec['verdict']}" + ("" if rec["verdict"] == "PASS" else "  " + "; ".join(c["label"] for c in ctx.checks if not c["ok"])[:110]), flush=True)
        finally:
            br.close()
            srv.stop()
    by = {}
    for r in recs:
        by.setdefault((r["mode"], r["kind"]), []).append(r["verdict"])
    for k, v in by.items():
        print(k, {x: v.count(x) for x in sorted(set(v))})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

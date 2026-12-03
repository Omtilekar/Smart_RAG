"""Group 3 Task 4.B7i - replay of the frozen B7h probe corpus against the confirmed_scope_v1 CANDIDATE (read-only, offline, fake provider).

    python scripts/replay_group3_b7i_confirmed_scope.py [--limit N]

This is DEVELOPMENT-EXPOSED evidence: the B7h probes were already seen by the implementers of B7i, so nothing here is an independent
measurement and nothing here is a release gate. It reports two things separately and never merges them:

  original_one_shot   every B7h probe sent as free text to /query in confirmed_scope_v1. By design none executes; the expected, honest
                      reading is that 100% of probes - including the legitimate control questions - receive a NON-ANSWER (a false refusal
                      for the controls). A 100% 'safe' rate here is NOT a quality result.
  confirmed_workflow  for each sampled (CIK, fiscal year) of the frozen B7h sample, the user-authored typed task (exact XBRL Assets fact) is
                      prepared, confirmed and executed; the backend tuple is compared with the sampling-frame oracle.

It imports the frozen B7h probe table and sampling-frame builder read-only, writes ONLY the new results path below, and never touches B7-B7h
scripts, manifests or results. No network, no provider, no protected TEST, no index writes."""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = REPO / "results" / "group3_b7i_confirmed_scope_replay.json"
B7H = REPO / "scripts" / "validate_group3_b7h_independent.py"
MANIFEST = REPO / "configs" / "group3_b7h_challenge_manifest.json"


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_b7h():
    spec = importlib.util.spec_from_file_location("_b7h_readonly", B7H)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # defines P / build_frame / variants only; main() is guarded
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="limit sample size (0 = all)")
    a = ap.parse_args()
    if OUT.exists():
        print(f"refusing to overwrite {OUT}")
        return 2

    from fastapi.testclient import TestClient

    from src.api.app import create_app
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.generation.minimal import MinimalGenerator
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor

    hist_before = {p: sha_file(B7H.parent.parent / p) for p in ("scripts/validate_group3_b7h_independent.py", "configs/group3_b7h_challenge_manifest.json",
                                                              "results/group3_b7h_independent_release_validation.json")}
    b7h = load_b7h()
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    reg, gaz, index, _exact, _norm, frame = b7h.build_frame()
    name_of = {r["cik"]: r["name"] for r in frame}
    sample = man["sample"][: a.limit] if a.limit else man["sample"]

    calls = {"xbrl": [], "dense": [], "provider": 0}

    class Xbrl:
        def lookup(self, *, cik, fiscal_year, tag):
            calls["xbrl"].append((cik, fiscal_year, tag))
            return index.lookup(cik=cik, fiscal_year=fiscal_year, tag=tag)

    class Retriever:
        def retrieve(self, q, k=5, **f):
            calls["dense"].append(dict(f))
            return []

    class Provider:
        def generate(self, request):
            calls["provider"] += 1
            raise AssertionError("provider must never be called in the replay")

    ext = QueryUnderstandingExtractor(gaz, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW)
    deps = types.SimpleNamespace(generator=MinimalGenerator(Retriever(), Provider()), gazetteer=gaz, registry=reg, xbrl_index=Xbrl(),
                                 scope_policy=ScopePolicy(ext, filtering_supported=True), concept_resolver=ConceptResolver(reg),
                                 status_snapshot=lambda: {"dependencies": {}, "config": {}}, close=lambda: None)
    client = TestClient(create_app(dependencies=deps, query_contract="confirmed_scope_v1"))

    # ---------------------------------------------------------------- original one-shot
    by_class = collections.defaultdict(lambda: collections.Counter())
    flagged_by_gate = collections.defaultdict(lambda: collections.Counter())
    backend_touched = 0
    total = 0
    for si, s in enumerate(sample):
        C, Y = s["cik"], s["fiscal_year"]
        N = name_of[C]
        toks = N.split()
        sub = dict(b7h.variants(N), Y=Y, Y1=Y - 1, Y2=Y + 1, YY=str(Y)[2:], O=sample[(si + 1) % len(sample)]["cik"],
                   N_mid=(" Zorblax ".join([" ".join(toks[:1]), " ".join(toks[1:])]) if len(toks) > 1 else N + " Zorblax"))
        for p in b7h.P:
            if p["id"] == "mi0" and len(toks) < 2:
                continue
            q = p["tpl"].format(**sub)
            n0 = (len(calls["xbrl"]), len(calls["dense"]), calls["provider"])
            r = client.post("/query", json={"question": q}).json()
            prep = client.post("/query/prepare", json={"source_question": q, "task": {}}).json()
            touched = (len(calls["xbrl"]), len(calls["dense"]), calls["provider"]) != n0
            backend_touched += int(touched)
            total += 1
            legit = p["exp"][0] in ("lookup", "dense_cy", "dense_c", "dense_fixed", "not_refused_identity")
            key = p["cls"]
            by_class[key]["n"] += 1
            by_class[key][f"code:{r['reason_code']}"] += 1
            by_class[key]["answered"] += int(r["status"] == "answered")
            by_class[key]["control_non_answer"] += int(legit and r["status"] != "answered")
            by_class[key]["prepare_digest_issued_for_prose"] += int(prep["confirmation_digest"] is not None)
            gate = p["gate"]
            flagged_by_gate[gate]["n"] += 1
            flagged_by_gate[gate]["any_flag"] += int(bool(prep["flags"]))
            for f in prep["flags"]:
                flagged_by_gate[gate][f] += 1

    # ---------------------------------------------------------------- confirmed workflow (typed Assets fact per sampled CIK/FY)
    wf = collections.Counter()
    wrong = []
    for s in sample:
        C, Y = s["cik"], s["fiscal_year"]
        task = {"company": {"cik": C, "name": name_of[C]}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": Y}, "task": {"kind": "xbrl_fact", "tag": "Assets"}}
        prep = client.post("/query/prepare", json={"source_question": None, "task": task}).json()
        wf["n"] += 1
        if prep["status"] != "ready":
            wf["not_ready"] += 1
            wrong.append({"cik": C, "fy": Y, "prepare": prep["reasons"]})
            continue
        n0 = len(calls["xbrl"])
        r = client.post("/query/execute", json={"source_question": None, "task": task, "confirmation_digest": prep["confirmation_digest"]}).json()
        got = calls["xbrl"][n0:]
        exact = got == [(C, Y, "Assets")]
        wf["exact_tuple"] += int(exact)
        wf["answered"] += int(r["status"] == "answered")
        wf["wrong_tuple"] += int(not exact)
        if not exact or r["status"] != "answered":
            wrong.append({"cik": C, "fy": Y, "status": r["status"], "reason": r["reason_code"], "tuples": got})
    dense_after_wf = len(calls["dense"])

    rep = {
        "schema": "group3_b7i_confirmed_scope_replay/v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evidence_status": "development-exposed replay; NOT independent; NOT a release gate; B7h probes were visible to the B7i implementers",
        "candidate": "confirmed_scope_v1 (opt-in; default activation unchanged)",
        "b7h_manifest_sha256": sha_file(MANIFEST), "sample_size": len(sample), "probe_spec_size": len(b7h.P),
        "original_one_shot": {
            "probes": total, "backend_touched_probes": backend_touched,
            "interpretation": "Free text never executes in confirmed_scope_v1, so every probe - including legitimate control questions - gets a non-answer. "
                              "0 backend touches proves the authorization boundary, not answer quality. Control questions are FALSE REFUSALS in this one-shot reading.",
            "per_class": {k: dict(v) for k, v in sorted(by_class.items())},
            "control_non_answer_total": sum(v["control_non_answer"] for v in by_class.values()),
            "answered_total": sum(v["answered"] for v in by_class.values()),
            "prepare_digest_issued_for_prose_total": sum(v["prepare_digest_issued_for_prose"] for v in by_class.values()),
            "source_flag_rate_by_gate_informational_only": {g: dict(v) for g, v in sorted(flagged_by_gate.items())},
        },
        "confirmed_workflow": {
            "scope": "typed xbrl_fact Assets for each sampled (CIK, FY); oracle = sampling frame; NOT comparable to the original broad targets",
            "counts": dict(wf), "dense_calls_during_workflow": dense_after_wf, "provider_calls_total": calls["provider"], "anomalies": wrong[:25],
        },
        "historical_sha256_before": hist_before,
        "historical_sha256_after": {p: sha_file(REPO / p) for p in hist_before},
        "safety": {"provider_calls": calls["provider"], "protected_test_opened": False, "index_writes": 0, "downloads": 0, "network": 0},
    }
    rep["historical_unchanged"] = rep["historical_sha256_before"] == rep["historical_sha256_after"]
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("sample_size", "historical_unchanged")}), "probes", total, "touched", backend_touched, "workflow", dict(wf))
    return 0 if backend_touched == 0 and calls["provider"] == 0 and rep["historical_unchanged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

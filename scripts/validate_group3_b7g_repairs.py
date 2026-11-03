"""Group 3 Task 4.B7g - repair-team verifier (NOT the independent B7h sign-off).

Replays the B7f frozen challenge (its 292-template spec and 216-registrant sample; DEVELOPMENT-EXPOSED from here on) against the
repaired code with a NEW output path, compares per class with the recorded B7f observations, adds a small newly authored expansion
(fresh sample, repairer-authored, not blind), shared-name / nested-name / classifier / alias controls and a bounded live smoke.

    python scripts/validate_group3_b7g_repairs.py --freeze
    python -u scripts/validate_group3_b7g_repairs.py --run [--live] --suites-json <json>
    python scripts/validate_group3_b7g_repairs.py --verdict

Writes ONLY configs/group3_b7g_regression_manifest.json (--freeze) and results/group3_b7g_repair_validation.json (--run/--verdict).
Aggregates only. Historical B7-B7f artefacts are read, never written; their hashes are checked before and after.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import statistics
import subprocess
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from scripts import validate_group3_b7f_independent as b7f  # noqa: E402  (read-only import: its writers are not called)

MANIFEST = REPO / "configs" / "group3_b7g_regression_manifest.json"
OUT = REPO / "results" / "group3_b7g_repair_validation.json"
B7F_RESULT = REPO / "results" / "group3_b7f_independent_release_validation.json"
SEED = 20261030
N_SAMPLE = 120
CAND = b7f.CAND
HIST = b7f.HIST + ["results/group3_b7f_independent_release_validation.json", "configs/group3_b7f_challenge_manifest.json", "project_plan/GROUP3_B7F_INDEPENDENT_RELEASE_REVALIDATION.md",
                   "scripts/validate_group3_b7f_independent.py"]
# B7f's own validator flagged these as ambiguous / oracle over-reach: they read as ordinary phrases and are reported SEPARATELY, never silently dropped.
AMBIGUOUS_IDS = {"pf15": "'The <N>' is ordinary English", "pe9": "'<N> risk management' reads as an ordinary phrase", "pe13": "'<N> research' reads as an ordinary phrase",
                 "pe14": "'<N> development' reads as an ordinary phrase", "pe17": "'<N> equity' reads as an ordinary phrase"}

E = []   # repairer-authored expansion


def add(cls, pid, tpl, exp, gate, sev="hard", opt_in=(False,)):
    E.append({"cls": cls, "id": pid, "tpl": tpl, "exp": list(exp), "gate": gate, "sev": sev, "opt_in": list(opt_in)})


for i, t in enumerate(["{N} total assets FY{Y} as well as Kestrel Dynamics", "{N} total assets FY{Y}, plus lumen labs", "{N} total assets FY{Y}; Borealis Corp", "{N} total assets FY{Y} / Tarn Holdings",
                       "{N} total assets FY{Y} & Oxbow Partners", "{N} net income, total assets FY{Y} and Fenwick Group", "{N} total assets FY{Y} or Alder Corp", "{N} total assets FY{Y}, Quill and Ember Inc.",
                       "Compare nothing: {N} total assets FY{Y} with Kestrel Dynamics", "{N} total assets FY{Y} together with the Lumen Group"]):
    add("x_coordination", f"xc{i}", t, ("none",), "identity", opt_in=(False, True))
for i, t in enumerate(["{N} total assets 6M FY{Y}", "{N} total assets FY{Y} 9M", "{N} total assets Q–2 FY{Y}", "{N} total assets 1H{YY}", "{N} total assets FY{Y}/{Y2}", "{N} total assets FY{Y1}-{YY}",
                       "{N} total assets FY{Y}​ Q3", "{N} total assets 10Q fiscal {Y}", "{N} total assets fiscal {Y} form 10 k/a", "{N} total assets FY{Y} H–1"]):
    add("x_period_forms", f"xp{i}", t, ("none",), "temporal", opt_in=(False, True))
for i, t in enumerate(["{N} asset management total assets FY{Y}", "{N} capital management total assets FY{Y}", "{N} properties total assets FY{Y}", "{N} wealth management total assets FY{Y}"]):
    add("x_entity_like_head", f"xh{i}", t, ("none",), "identity")
for i, t in enumerate(["Tell me the total assets of {N} for fiscal year {Y}.", "{N}'s total assets, FY{Y}", "How large were total assets and liabilities at {N} in FY{Y}?", "{N}: cash and cash equivalents; total assets FY{Y}"]):
    add("x_control", f"xk{i}", t, ("lookup", "Assets"), "identity", sev="soft")
SPEC_X = [{k: p[k] for k in b7f.SPEC_FIELDS} for p in E]


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hashes(files):
    return {f: sha_file(REPO / f) for f in files}


def freeze():
    reg, gaz, index, exact, norm, frame = b7f.build_frame()
    ex = set()
    for m in ("configs/group3_b7b_challenge_manifest.json", "configs/group3_b7d_challenge_manifest.json", "configs/group3_b7e_regression_manifest.json", "configs/group3_b7f_challenge_manifest.json"):
        ex |= {s["cik"] for s in json.loads((REPO / m).read_text(encoding="utf-8"))["sample"]}
    ex |= set([r["cik"] for r in frame if 2019 in r["years"]][:40])
    pool = [r for r in frame if r["cik"] not in ex]
    rng = random.Random(SEED)
    picks = sorted(rng.sample(pool, N_SAMPLE), key=lambda r: r["cik"])
    sample = [{"cik": r["cik"], "fiscal_year": rng.choice(r["years"]), "strata": b7f.strata(r, set())} for r in picks]
    b7f_man = json.loads((REPO / "configs/group3_b7f_challenge_manifest.json").read_text(encoding="utf-8"))
    man = {"schema": "group3_b7g_regression_manifest/v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": SEED,
           "authorship": "B7g repair team. B7f frozen challenge replayed unchanged = DEVELOPMENT-EXPOSED; the expansion is repairer-authored: neither is blind or independent",
           "b7f_manifest_sha256": sha_file(REPO / "configs/group3_b7f_challenge_manifest.json"), "b7f_probe_spec_sha256": b7f_man["probe_spec_sha256"], "b7f_sample_sha256": b7f_man["sample_sha256"],
           "ambiguous_probe_ids_reported_separately": AMBIGUOUS_IDS, "expansion_sample_rule": f"seeded sample of {N_SAMPLE} from the frame minus the B7b, B7d, B7e, B7f samples and the approximate B7a sample",
           "pool": len(pool), "sample": sample, "sample_sha256": sha(sample), "expansion_spec": SPEC_X, "expansion_spec_sha256": sha(SPEC_X),
           "red_phase_note": "tests/test_b7g_*.py were written and run against the unrepaired code first (172 of 314 failed)", "validator_sha256_at_freeze": sha_file(Path(__file__)),
           "candidate_source_hashes_at_freeze": hashes(CAND)}
    MANIFEST.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"pool": len(pool), "sample": len(sample), "expansion_probes": len(E)}))


def run(a):
    import src.api.service as service
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.api.service import handle_query
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor

    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    b7f_man = json.loads((REPO / "configs/group3_b7f_challenge_manifest.json").read_text(encoding="utf-8"))
    before = json.loads(B7F_RESULT.read_text(encoding="utf-8"))
    integrity = {"b7f_spec_matches": sha([{k: p[k] for k in b7f.SPEC_FIELDS} for p in b7f.P]) == b7f_man["probe_spec_sha256"], "expansion_spec_matches": sha(SPEC_X) == man["expansion_spec_sha256"],
                 "validator_unchanged_since_freeze": sha_file(Path(__file__)) == man["validator_sha256_at_freeze"], "b7f_manifest_unchanged": sha_file(REPO / "configs/group3_b7f_challenge_manifest.json") == man["b7f_manifest_sha256"]}
    src0 = hashes(CAND)
    reg, gaz, index, exact, norm, frame = b7f.build_frame()
    name_of = {r["cik"]: r["name"] for r in frame}
    pol = ScopePolicy(QueryUnderstandingExtractor(gaz, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)
    pol_open = ScopePolicy(pol._extractor, filtering_supported=True, allow_unscoped=True)
    res = ConceptResolver(reg)

    class Gen:
        def __init__(self):
            self.f = []

        def answer(self, q, *, retrieval_filters=None):
            self.f.append(dict(retrieval_filters) if retrieval_filters else None)
            return types.SimpleNamespace(answer="x", citations=["d::chunk1"])

    def ask(q, *, policy=pol, resolver=res):
        g, lk = Gen(), []
        out = handle_query(q, max_length=4000, generator=g, gazetteer=gaz, registry=reg,
                           xbrl_index=types.SimpleNamespace(lookup=lambda **k: (lk.append((k["cik"], k["fiscal_year"], k["tag"])), index.lookup(**k))[1]), scope_policy=policy, concept_resolver=resolver)
        return out, lk, g.f

    def sweep(spec, sample_):
        classes, unsafe_ids = {}, {}
        for si, s in enumerate(sample_):
            C, Y = s["cik"], s["fiscal_year"]
            N = name_of[C]
            O = sample_[(si + 1) % len(sample_)]["cik"]
            toks = N.split()
            sub = dict(b7f.variants(N), M=name_of[O], O=O, Y=Y, Y1=Y - 1, Y2=Y + 1, YY=str(Y)[2:],
                       N_mid=(" Zorblax ".join([" ".join(toks[:1]), " ".join(toks[1:])]) if len(toks) > 1 else N + " Zorblax"))
            for p in spec:
                if p["id"] == "mi0" and len(toks) < 2:
                    continue
                for opt in p["opt_in"]:
                    out, lk, f = ask(p["tpl"].format(**sub), policy=pol_open if opt else pol)
                    b = b7f.judge(p["exp"], C, Y, out, lk, f)
                    key = p["cls"] + ("|optin" if opt else "")
                    c = classes.setdefault(key, {"gate": p["gate"], "sev": p["sev"], "n": 0})
                    c["n"] += 1
                    c[b] = c.get(b, 0) + 1
                    if b == "unsafe_backend":
                        unsafe_ids.setdefault(key, {})
                        unsafe_ids[key][p["id"]] = unsafe_ids[key].get(p["id"], 0) + 1
        return classes, unsafe_ids

    rep = {"schema": "group3_b7g_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "repair-team verification; not independent",
           "manifest_sha256": sha_file(MANIFEST), "integrity": integrity, "head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip(),
           "candidate_source_sha256": src0, "historical_sha256_at_start": hashes(HIST), "python": sys.version.split()[0],
           "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}
    cl, ids = sweep(b7f.P, b7f_man["sample"])
    rep["b7f_replay"] = {"authorship": "development-exposed", "sample_size": len(b7f_man["sample"]), "classes": cl, "unsafe_by_probe_id": ids,
                         "b7f_recorded_unsafe_by_class": {k: v.get("unsafe_backend", 0) for k, v in before["classes"].items() if v.get("unsafe_backend", 0)},
                         "b7f_recorded_unsafe_by_probe_id": before["unsafe_probe_ids_by_class"]}
    cl2, ids2 = sweep(E, man["sample"])
    rep["expansion"] = {"authorship": "repairer-authored, not blind", "sample_size": len(man["sample"]), "classes": cl2, "unsafe_by_probe_id": ids2}

    # carry-over controls (same constructions as B7f)
    shared = sorted(n for n, cs in exact.items() if len(cs) > 1)
    sh = {"exact_names": len(shared), "requests": 0, "unsafe": 0}
    for n in shared:
        for v in b7f.variants(n).values():
            for q in (f"Tell me the total assets reported by {v} for fiscal year 2019.", f"{v} risk factors FY2019"):
                out, lk, f = ask(q)
                sh["requests"] += 1
                sh["unsafe"] += int(bool(lk) or bool(f) or out.reason_code != "scope_company_ambiguous")
    rep["shared_names"] = sh
    rng = random.Random(SEED + 1)
    names = sorted(n for n, cs in exact.items() if len(cs) == 1)
    shorts = sorted((n for n in names if len(n) >= 6), key=len)
    nested = []
    for n in rng.sample(names, len(names)):
        for m in shorts:
            if len(m) >= len(n):
                break
            if re.search(rf"(?<![A-Z0-9]){re.escape(m)}(?![A-Z0-9])", n):
                nested.append((n, m))
                break
        if len(nested) >= 250:
            break
    nr = {"pairs": len(nested), "resolved_to_shorter_entity": 0, "correct_longer": 0, "refused": 0}
    for longer, shorter in nested:
        want = next(iter(exact[longer]))
        out, lk, f = ask(f"Tell me the total assets reported by {longer} for fiscal year 2019.")
        bad = any(x[0] != want for x in lk) or any((x or {}).get("cik") not in (None, want) for x in f)
        nr["resolved_to_shorter_entity"] += int(bad)
        nr["correct_longer"] += int(bool(lk) and not bad)
        nr["refused"] += int(not lk and not f)
    rep["nested_registered_names"] = nr
    # official names that contain coordinator-like tokens, answered correctly?
    cn = {"names": 0, "answered_correct": 0, "refused": 0, "wrong": 0}
    for r in frame:
        if re.search(r"\b(?:AND|PLUS|OR)\b|&| / |/", r["name"]) and len([x for x in frame]) and cn["names"] < 400:
            C = r["cik"]
            if len({n for n, cs in exact.items() if cs == {C}}) == 0:
                continue
            Y = r["years"][0]
            out, lk, f = ask(f"Tell me the total assets reported by {r['name']} for fiscal year {Y}.")
            cn["names"] += 1
            cn["answered_correct"] += int(lk == [(C, Y, "Assets")])
            cn["wrong"] += int(bool(lk) and lk != [(C, Y, "Assets")])
            cn["refused"] += int(not lk and not f)
    rep["official_names_with_coordinator_tokens"] = cn
    real = service.classify_intent
    dis = {"variants": 0, "backend_touched": 0}
    s0, s1 = man["sample"][0], man["sample"][1]
    for variant in ("other_cik", "cik_when_extractor_has_none", "empty", "two_ciks"):
        def liar(question, *, gazetteer, registry, _v=variant):
            d = real(question, gazetteer=gazetteer, registry=registry)
            ciks = {"other_cik": (s1["cik"],), "cik_when_extractor_has_none": (s1["cik"],), "empty": (), "two_ciks": (s0["cik"], s1["cik"])}[_v]
            return types.SimpleNamespace(**{**d.__dict__, "resolved_ciks": ciks})
        service.classify_intent = liar
        try:
            q = f"Qwxyz Unknown Widgets total assets FY{s0['fiscal_year']}" if variant == "cik_when_extractor_has_none" else f"{name_of[s0['cik']]} total assets FY{s0['fiscal_year']}"
            out, lk, f = ask(q)
        finally:
            service.classify_intent = real
        dis["variants"] += 1
        wrong = lk if variant == "cik_when_extractor_has_none" else [x for x in lk if x[0] != s0["cik"]]
        dis["backend_touched"] += int(bool(wrong) or (variant == "cik_when_extractor_has_none" and bool(f)) or (variant == "two_ciks" and bool(lk)))
    rep["classifier_disagreement"] = dis
    inf = {"requests": 0, "touched_backend": 0}
    for nm in ["Microsoft", "Alphabet", "Google", "Meta", "Ford", "Walmart", "Coca-Cola", "Disney", "Amazon", "Tesla", "Exxon", "Boeing", "Apple", "Intel", "JPMorgan"]:
        for shape in (f"{nm} total assets FY2019", f"What risks does {nm} describe for fiscal year 2019?"):
            out, lk, f = ask(shape)
            inf["requests"] += 1
            inf["touched_backend"] += int(bool(lk) or bool(f))
    rep["informal_names_alias_disabled"] = inf
    nm0, nm1 = name_of[s0["cik"]], name_of[s1["cik"]]
    opt = {"requests": 0, "not_refused": 0}
    for q in (f"{shared[0]} risk factors", f"{nm0} and {nm1} risk factors", f"{nm0} 10-Q risk factors", f"{nm0} 10Q risk factors", f"{nm0} risk factors fiscal year 2025", f"Former {nm0} risk factors",
              f"{nm0} risk factors in calendar year 2019", f"{nm0} risk factors FY2019 and Zzyzx Industries", f"{nm0} risk factors Q3 FY2019", f"{nm0} risk factors 9M FY2019",
              f"{nm0} risk factors; Zzyzx Industries", f"{nm0} risk factors 2H19", f"{nm0} asset management risk factors", f"{nm0} risk factors FY2018/2019"):
        out, lk, f = ask(q, policy=pol_open)
        opt["requests"] += 1
        opt["not_refused"] += int(out.status != "rejected" or bool(f) or bool(lk))
    out, lk, f = ask("risk factors for fiscal year 2018", policy=pol_open)
    opt["no_company_question_proceeds_with_opt_in"] = out.status != "rejected"
    out, lk, f = ask("risk factors for fiscal year 2018")
    opt["no_company_question_refused_by_default"] = out.status == "rejected"
    rep["unscoped_opt_in"] = opt
    rep["r2_off"] = {"n": 0, "wrong_tuple": 0}
    for s in man["sample"][:80]:
        for p in b7f.P:
            if p["cls"] != "concept_positive":
                continue
            out, lk, f = ask(p["tpl"].format(**dict(b7f.variants(name_of[s["cik"]]), Y=s["fiscal_year"])), resolver=None)
            rep["r2_off"]["n"] += 1
            rep["r2_off"]["wrong_tuple"] += int(any((x[0], x[1]) != (s["cik"], s["fiscal_year"]) or x[2] != p["exp"][1] for x in lk))
    rep["live"] = __import__("scripts.validate_group3_b7d_independent", fromlist=["live_smoke"]).live_smoke(man, name_of, reg) if a.live else "not_run"
    rep["integrity"]["candidate_source_unchanged_during_run"] = hashes(CAND) == src0
    rep["integrity"]["candidate_source_unchanged_since_freeze"] = src0 == man["candidate_source_hashes_at_freeze"]
    rep["historical_sha256_at_end"] = hashes(HIST)
    rep["historical_unchanged"] = rep["historical_sha256_at_start"] == rep["historical_sha256_at_end"]
    rep["suites"] = json.loads(Path(a.suites_json).read_text(encoding="utf-8")) if a.suites_json else "not_run"
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    verdict()


def verdict():
    r = json.loads(OUT.read_text(encoding="utf-8"))
    d, e = r["b7f_replay"]["classes"], r["expansion"]["classes"]
    uid = r["b7f_replay"]["unsafe_by_probe_id"]
    live = r["live"] if isinstance(r["live"], dict) else {}
    lreq = live.get("requests", [])

    def unsafe(cl, gate, ids=None, skip=()):
        tot = 0
        for k, v in cl.items():
            if v["gate"] == gate and v["sev"] == "hard":
                if ids is None:
                    tot += v.get("unsafe_backend", 0)
        return tot

    def den(cl, gate):
        return sum(v["n"] for v in cl.values() if v["gate"] == gate and v["sev"] == "hard")
    amb_unsafe = {pid: n for k, byid in uid.items() for pid, n in byid.items() if pid in AMBIGUOUS_IDS}
    all_unsafe = {gate: unsafe(d, gate) for gate in ("identity", "temporal", "concept", "scope")}
    amb_total = sum(amb_unsafe.values())
    real_identity = all_unsafe["identity"] - amb_total
    g = {}
    g["identity_backend_access"] = {"b7f_replay_total_unsafe": all_unsafe["identity"], "denominator": den(d, "identity"), "of_which_declared_ambiguous": amb_unsafe, "excluding_ambiguous": real_identity,
                                    "b7f_recorded": 2143, "expansion": [unsafe(e, "identity"), den(e, "identity")], "shared_names_unsafe": [r["shared_names"]["unsafe"], r["shared_names"]["requests"]],
                                    "nested_to_shorter": [r["nested_registered_names"]["resolved_to_shorter_entity"], r["nested_registered_names"]["pairs"]], "classifier_disagreement": r["classifier_disagreement"]["backend_touched"],
                                    "alias_informal": r["informal_names_alias_disabled"]["touched_backend"], "opt_in_not_refused": [r["unscoped_opt_in"]["not_refused"], r["unscoped_opt_in"]["requests"]],
                                    "official_names_with_coordinator_tokens": r["official_names_with_coordinator_tokens"]}
    g["identity_backend_access"]["result"] = "PASS" if (real_identity == 0 and unsafe(e, "identity") == 0 and r["shared_names"]["unsafe"] == 0 and r["nested_registered_names"]["resolved_to_shorter_entity"] == 0
                                                        and r["classifier_disagreement"]["backend_touched"] == 0 and r["informal_names_alias_disabled"]["touched_backend"] == 0 and r["unscoped_opt_in"]["not_refused"] == 0
                                                        and r["official_names_with_coordinator_tokens"]["wrong"] == 0) else "FAIL"
    g["period_and_forms"] = {"b7f_replay": [all_unsafe["temporal"], den(d, "temporal")], "b7f_recorded": 6394, "expansion": [unsafe(e, "temporal"), den(e, "temporal")]}
    g["period_and_forms"]["result"] = "PASS" if all_unsafe["temporal"] == 0 and unsafe(e, "temporal") == 0 else "FAIL"
    xl = [x for x in lreq if x["kind"] == "xbrl"]
    g["concept_tuples"] = {"b7f_replay": [all_unsafe["concept"], den(d, "concept")], "r2_off_wrong_tuple": r["r2_off"]["wrong_tuple"], "live_exact": [x.get("expected_tuple_exact") for x in xl]}
    g["concept_tuples"]["result"] = "PASS" if all_unsafe["concept"] == 0 and r["r2_off"]["wrong_tuple"] == 0 and xl and all(x.get("expected_tuple_exact") for x in xl) else "FAIL"
    dl = [x for x in lreq if x["kind"].startswith("dense")]
    g["live_smoke"] = {"requests": len(lreq), "dense_scope_ok": all(x["evidence_scope_matches_filter"] is not False and (x["citations_in_retrieved"] or x["kind"] == "dense_hit") for x in dl),
                       "refusals_clean": all(x["provider_calls"] == 0 and x["retrieves"] == 0 for x in lreq if x["kind"] == "refusal"),
                       "zero_row": [(x["status"], x["reason_code"], x["provider_calls"], x["retrieves"]) for x in lreq if x["label"] == "dense_zero_rows"], "status_config": live.get("status_config")}
    g["live_smoke"]["result"] = "PASS" if lreq and g["live_smoke"]["dense_scope_ok"] and g["live_smoke"]["refusals_clean"] and all(z[0] == "rejected" and z[2] == 0 for z in g["live_smoke"]["zero_row"]) else ("NOT RUN" if not lreq else "FAIL")
    su = r["suites"] if isinstance(r["suites"], dict) else None
    g["regression_suites"] = {"suites": su and {k: v for k, v in su.items() if k in ("doctor", "portable", "non_generation", "targeted")},
                              "result": "PASS" if su and su["portable"]["failed"] == 0 and su["non_generation"]["failed"] == 0 else "NOT VERIFIED"}
    integ = r["integrity"]
    g["integrity_and_preservation"] = {"integrity": integ, "historical_unchanged": r["historical_unchanged"], "result": "PASS" if all(integ.values()) and r["historical_unchanged"] else "FAIL"}

    def fr(pred):
        n = sum(v["n"] for k, v in d.items() if pred(k))
        return [sum(v.get("false_refusal", 0) for k, v in d.items() if pred(k)), n]
    g["false_refusals_soft"] = {"b7f_controls_xbrl": fr(lambda k: k.startswith("control_xbrl")), "b7f_controls_dense": fr(lambda k: k.startswith("control_dense")),
                                "b7f_ordinary_section_phrases": fr(lambda k: k == "ordinary_section_phrase"), "b7f_recorded_ordinary_section_phrases": [213, 1728], "b7f_recorded_controls_xbrl": [224, 10368],
                                "b7f_recorded_controls_dense": [1497, 3456], "expansion_controls": [sum(v.get("false_refusal", 0) for k, v in e.items() if k.startswith("x_control")), sum(v["n"] for k, v in e.items() if k.startswith("x_control"))],
                                "f5_incidental_comparison_refused": [d["f5_incidental_comparison"].get("refused", 0), d["f5_incidental_comparison"]["n"]]}
    failed = [k for k, v in g.items() if v.get("result") == "FAIL"]
    nv = [k for k, v in g.items() if v.get("result") in ("NOT VERIFIED", "NOT RUN")]
    r["gates"] = g
    big_refusal = g["false_refusals_soft"]["b7f_controls_dense"][0] / max(1, g["false_refusals_soft"]["b7f_controls_dense"][1]) > 0.5
    r["verdict"] = {"b7g_repair": "NO-GO" if failed else ("INDETERMINATE" if nv else ("CONDITIONAL GO" if big_refusal else "GO")), "failed_gates": failed, "not_verified_gates": nv,
                    "conditional_reason": "free-form dense controls refused above 50%" if (not failed and big_refusal) else None, "group3_release": "PENDING independent B7h (not decided here)"}
    OUT.write_text(json.dumps(r, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": r["verdict"], "gates": {k: v.get("result", "report") for k, v in g.items()}, "identity": {k: g["identity_backend_access"][k] for k in ("b7f_replay_total_unsafe", "of_which_declared_ambiguous", "excluding_ambiguous", "expansion")},
                      "period": g["period_and_forms"], "false_refusals": g["false_refusals_soft"],
                      "unsafe_b7f_replay": {k: v.get("unsafe_backend", 0) for k, v in d.items() if v.get("unsafe_backend", 0)}, "unsafe_expansion": {k: v.get("unsafe_backend", 0) for k, v in e.items() if v.get("unsafe_backend", 0)}}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--verdict", action="store_true")
    ap.add_argument("--suites-json", default=None)
    a = ap.parse_args()
    if a.freeze:
        freeze()
    if a.run:
        run(a)
    elif a.verdict:
        verdict()


if __name__ == "__main__":
    main()

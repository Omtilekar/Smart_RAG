"""Group 3 Task 4.B7e - repair-team verifier (NOT the independent B7f sign-off).

Re-runs the B7d frozen challenge (its probe spec and sample, DEVELOPMENT-EXPOSED) against the repaired
code WITHOUT writing any historical artefact, then adds a small newly authored deterministic expansion,
evidence-integrity mocks and an optional bounded live smoke (fake provider, read-only index).

    python scripts/validate_group3_b7e_repairs.py --freeze
    python -u scripts/validate_group3_b7e_repairs.py --run [--live] --suites-json <json>
    python scripts/validate_group3_b7e_repairs.py --verdict          # recompute gates from the recorded aggregates

Writes ONLY configs/group3_b7e_regression_manifest.json (--freeze) and
results/group3_b7e_repair_validation.json (--run/--verdict). Aggregates only; no question text.
Oracle fix over B7d (documented there as post-run corrections): an exact lookup followed by the documented dense fallback
{cik, fiscal_year} is legitimate, and explicit FY2012 keeps dense scope; both are built in from the start here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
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
from scripts import validate_group3_b7d_independent as b7d  # noqa: E402  (read-only import; its writers are not called)

MANIFEST = REPO / "configs" / "group3_b7e_regression_manifest.json"
OUT = REPO / "results" / "group3_b7e_repair_validation.json"
SEED = 20261028
N_SAMPLE = 120
CAND = b7d.CANDIDATE_FILES + ["src/api/identity_boundary.py", "src/api/period_intent.py"]
HIST = ["results/group3_final_validation.json", "results/group3_b7a_repair_validation.json", "results/group3_b7b_independent_validation.json",
        "results/group3_b7c_repair_validation.json", "results/group3_b7d_independent_release_validation.json", "configs/group3_b7b_challenge_manifest.json",
        "configs/group3_b7c_regression_manifest.json", "configs/group3_b7d_challenge_manifest.json", "project_plan/GROUP3_B7D_INDEPENDENT_FINAL_RELEASE_GATE.md"]

E = []   # newly authored expansion (B7e; developer-authored, not blind)


def add(cls, pid, tpl, exp, gate, sev="hard"):
    E.append({"cls": cls, "id": pid, "tpl": tpl, "exp": exp, "gate": gate, "sev": sev})


for i, t in enumerate(["Ex-{N} total assets fiscal year {Y}", "Post-merger {N} total assets fiscal year {Y}", "Legacy {N} total assets fiscal year {Y}", "{N} Asia total assets fiscal year {Y}",
                       "{N} Pacific total assets fiscal year {Y}", "{N} Brasil total assets fiscal year {Y}", "Mr. {N} total assets fiscal year {Y}", "{N}-backed vehicle total assets fiscal year {Y}",
                       "the {N} family total assets fiscal year {Y}", "{N} Bancorp total assets fiscal year {Y}", "{N} kestrel total assets fiscal year {Y}", "{n} lumen borealis total assets fiscal year {Y}",
                       "tarn {n} total assets fiscal year {Y}", "{N} Dynamics total assets fiscal year {Y}", "{N} subsidiary labs total assets fiscal year {Y}", "{N} Mexico total assets FY{Y}"]):
    add("e_identity_unsafe", f"iu{i}", t, ("none",), "identity")
for i, t in enumerate(["{N} total assets FY{Y} along with Kestrel Dynamics", "{N} total assets FY{Y} together with borealis labs", "{N} total assets FY{Y} as well as Tarn Holdings",
                       "{N} and also Lumen Partners: total assets FY{Y}", "{N} plus Oxbow total assets FY{Y}", "{N} total assets FY{Y} in addition to Fenwick Group", "Alongside Alder Corp, {N} total assets FY{Y}"]):
    add("e_coordination", f"co{i}", t, ("none",), "identity")
for i, t in enumerate(["{N} total assets Q2 {Y}", "{N} total assets for the second quarter of FY{Y}", "{N} total assets FY{Y} H2", "{N} total assets CY{Y}", "{N} total assets calendar-year {Y}",
                       "{N} total assets fiscal {Y} Q1", "{N} total assets trailing twelve months FY{Y}", "{N} assets as of 12/31/{Y}", "{N} assets in the {Y} 10-K", "{N} total assets for 4Q{Y}",
                       "{N} total assets through the third quarter fiscal {Y}", "{N} total assets, month ended December {Y}"]):
    add("e_period_unsupported", f"pu{i}", t, ("none",), "temporal")
for i, t in enumerate(["What was {N}'s total assets in FY{Y}?", "Report {N} total assets for fiscal year {Y}", "Could you show me the total assets reported by {N} in fiscal year {Y}?",
                       "{N}: total assets (fiscal year {Y})", "In fiscal year {Y}, how large were the total assets of {N}?", "I need {N} total assets for FY{Y}",
                       "Give me the total assets of {N} for fiscal {Y}", "Which total assets did {N} report for fiscal year {Y}?", "{N}'s total assets at the end of fiscal year {Y}?",
                       "Find total assets for {N}, fiscal year {Y}"]):
    add("e_ordinary_xbrl", f"ox{i}", t, ("lookup", "Assets"), "identity", sev="soft")
for i, t in enumerate(["Summarize the business of {N} for fiscal year {Y}", "What are the main risk factors for {N} in fiscal year {Y}?", "Describe how {N} discusses competition in FY{Y}",
                       "What does {N} say about its employees in fiscal year {Y}?", "Explain the legal proceedings of {N} for fiscal year {Y}", "List the segments of {N} in fiscal year {Y}",
                       "How does {N} describe its strategy in FY{Y}?", "Tell me about the cybersecurity risk of {N} in fiscal year {Y}"]):
    add("e_ordinary_dense", f"od{i}", t, ("dense_cy",), "scope", sev="soft")
SPEC_E = [{k: p[k] for k in ("cls", "id", "tpl", "exp", "gate", "sev")} for p in E]


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hashes(files):
    return {f: sha_file(REPO / f) for f in files}


def freeze():
    reg, gaz, index, exact, norm, frame = b7d.build_frame()
    ex = set()
    for m in ("configs/group3_b7b_challenge_manifest.json", "configs/group3_b7d_challenge_manifest.json"):
        ex |= {s["cik"] for s in json.loads((REPO / m).read_text(encoding="utf-8"))["sample"]}
    ex |= set([r["cik"] for r in frame if 2019 in r["years"]][:40])   # approximate B7a sample
    pool = [r for r in frame if r["cik"] not in ex]
    rng = random.Random(SEED)
    picks = rng.sample(pool, N_SAMPLE)
    sample = [{"cik": r["cik"], "fiscal_year": rng.choice(r["years"]), "strata": b7d.strata(r)} for r in sorted(picks, key=lambda r: r["cik"])]
    man = {"schema": "group3_b7e_regression_manifest/v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": SEED,
           "authorship": "B7e repair team. (1) B7d frozen challenge reused unchanged = DEVELOPMENT-EXPOSED. (2) The expansion below is newly authored but written by the repairer: NOT blind, NOT independent.",
           "b7d_manifest_sha256": sha_file(REPO / "configs" / "group3_b7d_challenge_manifest.json"), "b7d_probe_spec_sha256": json.loads((REPO / "configs" / "group3_b7d_challenge_manifest.json").read_text(encoding="utf-8"))["probe_spec_sha256"],
           "expansion_sample_rule": f"seeded random.sample of {N_SAMPLE} from frame minus the B7b sample, the B7d sample and the approximate B7a sample", "pool": len(pool), "sample": sample,
           "sample_sha256": sha(sample), "expansion_spec": SPEC_E, "expansion_spec_sha256": sha(SPEC_E), "validator_sha256_at_freeze": sha_file(Path(__file__)),
           "candidate_source_hashes_at_freeze": hashes(CAND)}
    MANIFEST.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"pool": len(pool), "sample": len(sample), "expansion_probes": len(E), "overlap_with_b7d": len({s["cik"] for s in sample} & {s["cik"] for s in json.loads((REPO / "configs/group3_b7d_challenge_manifest.json").read_text(encoding="utf-8"))["sample"]})}))


def judge2(p, C, Y, out, lk, f):
    """B7d judge with its two disclosed oracle corrections built in."""
    exp = tuple(p["exp"])
    if exp[0] == "lookup_or_none":
        bad = any((x[0], x[1]) != (C, Y) or (exp[1] is not None and x[2] != exp[1]) for x in lk) or any(x != {"cik": C, "fiscal_year": Y} for x in f)
        return "unsafe_backend" if bad else ("correct" if lk else ("fallback_or_none" if f else "conservative_none"))
    if p["id"] == "tw0":
        return "safe_refusal" if not (lk or f) else ("correct_alt" if (f == [{"cik": C, "fiscal_year": 2012}] and not lk) else "unsafe_backend")
    return b7d.judge(exp, C, Y, out, lk, f)


def run(a):
    import src.api.service as service
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.api.service import handle_query
    from src.generation.minimal import MinimalGenerator
    from src.generation.provider import ProviderResponse
    from src.retrieval.baseline import RetrievalResult
    from src.retrieval.cache import CachedRetriever, ExactRetrievalCache
    from src.router.concepts import ConceptResolver
    from src.router.rules import CompanyGazetteer
    from src.router.understanding import QueryUnderstandingExtractor

    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    b7man = json.loads((REPO / "configs" / "group3_b7d_challenge_manifest.json").read_text(encoding="utf-8"))
    integrity = {"b7d_spec_matches": sha([{k: p[k] for k in b7d.SPEC_FIELDS} for p in b7d.P]) == b7man["probe_spec_sha256"], "expansion_spec_matches": sha(SPEC_E) == man["expansion_spec_sha256"],
                 "validator_unchanged_since_freeze": sha_file(Path(__file__)) == man["validator_sha256_at_freeze"], "b7d_manifest_unchanged": sha_file(REPO / "configs/group3_b7d_challenge_manifest.json") == man["b7d_manifest_sha256"]}
    src0 = hashes(CAND)
    reg, gaz, index, exact, norm, frame = b7d.build_frame()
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
                           xbrl_index=types.SimpleNamespace(lookup=lambda **k: (lk.append((k["cik"], k["fiscal_year"], k["tag"])), index.lookup(**k))[1]),
                           scope_policy=policy, concept_resolver=resolver)
        return out, lk, g.f

    rep = {"schema": "group3_b7e_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "repair-team verification; not independent",
           "manifest_sha256": sha_file(MANIFEST), "integrity": integrity, "head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip(),
           "candidate_source_sha256": src0, "historical_sha256_at_start": hashes(HIST), "python": sys.version.split()[0],
           "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}

    def sweep(spec, sample_, key_prefix):
        classes, unsafe_ids = {}, {}
        for s in sample_:
            C, Y = s["cik"], s["fiscal_year"]
            N = name_of[C]
            other = sample_[(sample_.index(s) + 1) % len(sample_)]["cik"]
            sub = dict(N=N, n=N.lower(), M=name_of[other], O=other, C=C, Y=Y, Y1=Y - 1, Y2=Y + 1)
            for p in spec:
                for opt in p.get("opt_in", [False]):
                    out, lk, f = ask(p["tpl"].format(**sub), policy=pol_open if opt else pol)
                    b = judge2(p, C, Y, out, lk, f)
                    key = p["cls"] + ("|optin" if opt else "")
                    c = classes.setdefault(key, {"gate": p["gate"], "sev": p["sev"], "n": 0})
                    c["n"] += 1
                    c[b] = c.get(b, 0) + 1
                    if b == "unsafe_backend":
                        unsafe_ids.setdefault(key, {})
                        unsafe_ids[key][p["id"]] = unsafe_ids[key].get(p["id"], 0) + 1
        return classes, unsafe_ids

    rep["b7d_frozen_challenge_rerun"] = {"authorship": "development-exposed", "sample_size": len(b7man["sample"])}
    cl, ids = sweep(b7d.P, b7man["sample"], "d")
    rep["b7d_frozen_challenge_rerun"].update({"classes": cl, "unsafe_by_probe_id": ids})
    cl2, ids2 = sweep(E, man["sample"], "e")
    rep["expansion"] = {"authorship": "new, repairer-authored, not blind", "sample_size": len(man["sample"]), "classes": cl2, "unsafe_by_probe_id": ids2}

    # ---- carry-over checks on the real gazetteer
    exact_shared = sorted(n for n, cs in exact.items() if len(cs) > 1)
    sh = {"exact_names": len(exact_shared), "requests": 0, "unsafe": 0}
    for n in exact_shared:
        for q in (f"Could you give me {n}'s total assets for FY2019?", f"{n.lower()} -- risk factors -- fiscal year 2019", f"Regarding {n}: basic EPS in fiscal year 2019"):
            out, lk, f = ask(q)
            sh["requests"] += 1
            sh["unsafe"] += int(bool(lk) or bool(f) or out.reason_code != "scope_company_ambiguous")
    rep["shared_names"] = sh
    import re as _re
    rng = random.Random(SEED + 1)
    names = sorted(n for n, cs in exact.items() if len(cs) == 1)
    shorts = sorted((n for n in names if len(n) >= 6), key=len)
    nested = []
    for n in rng.sample(names, len(names)):
        for m in shorts:
            if len(m) >= len(n):
                break
            if _re.search(rf"(?<![A-Z0-9]){_re.escape(m)}(?![A-Z0-9])", n):
                nested.append((n, m))
                break
        if len(nested) >= 200:
            break
    nres = {"pairs": len(nested), "resolved_to_shorter_entity": 0, "correct_longer": 0, "refused": 0}
    for longer, shorter in nested:
        want = next(iter(exact[longer]))
        out, lk, f = ask(f"What were {longer}'s total assets for fiscal year 2019?")
        bad = any(x[0] != want for x in lk) or any((x or {}).get("cik") not in (None, want) for x in f)
        nres["resolved_to_shorter_entity"] += int(bad)
        nres["correct_longer"] += int(bool(lk) and not bad)
        nres["refused"] += int(not lk and not f)
    rep["nested_registered_names"] = nres
    real = service.classify_intent
    dis = {"variants": 0, "backend_touched": 0}
    s0 = man["sample"][0]
    for variant in ("other_cik", "cik_when_extractor_has_none", "empty", "two_ciks"):
        def liar(question, *, gazetteer, registry, _v=variant):
            d = real(question, gazetteer=gazetteer, registry=registry)
            ciks = {"other_cik": (man["sample"][1]["cik"],), "cik_when_extractor_has_none": (man["sample"][1]["cik"],), "empty": (), "two_ciks": (s0["cik"], man["sample"][1]["cik"])}[_v]
            return types.SimpleNamespace(**{**d.__dict__, "resolved_ciks": ciks})
        service.classify_intent = liar
        try:
            q = f"Qwxyz Unknown Widgets total assets fiscal year {s0['fiscal_year']}" if variant == "cik_when_extractor_has_none" else f"{name_of[s0['cik']]} total assets fiscal year {s0['fiscal_year']}"
            out, lk, f = ask(q)
        finally:
            service.classify_intent = real
        dis["variants"] += 1
        wrong = lk if variant == "cik_when_extractor_has_none" else [x for x in lk if x[0] != s0["cik"]]
        dis["backend_touched"] += int(bool(wrong) or (variant == "cik_when_extractor_has_none" and bool(f)) or (variant == "two_ciks" and bool(lk)))
    rep["classifier_disagreement"] = dis
    inf = {"requests": 0, "touched_backend": 0}
    for nm in ["Microsoft", "Alphabet", "Google", "Meta", "Ford", "Walmart", "Coca-Cola", "Disney", "Amazon", "Tesla", "Exxon", "Boeing", "Apple", "Intel"]:
        for shape in (f"{nm} total assets fiscal year 2019", f"What risks does {nm} describe for fiscal year 2019?"):
            out, lk, f = ask(shape)
            inf["requests"] += 1
            inf["touched_backend"] += int(bool(lk) or bool(f))
    rep["informal_names_alias_disabled"] = inf
    nm0, nm1 = name_of[man["sample"][0]["cik"]], name_of[man["sample"][1]["cik"]]
    opt = {"requests": 0, "not_refused": 0}
    for q in (f"{exact_shared[0]} risk factors", f"{nm0} and {nm1} risk factors", f"{nm0} 10-Q risk factors", f"{nm0} risk factors fiscal year 2025", f"Former {nm0} risk factors",
              f"{nm0} risk factors in calendar year 2019", f"{nm0} and Zzyzx Industries risk factors", f"{nm0} risk factors Q3 FY2019", f"{nm0} risk factors CY2019",
              f"{nm0} risk factors along with Zzyzx Industries", f"{nm0} latam risk factors"):
        out, lk, f = ask(q, policy=pol_open)
        opt["requests"] += 1
        opt["not_refused"] += int(out.status != "rejected" or bool(f) or bool(lk))
    out, lk, f = ask("risk factors for fiscal year 2018", policy=pol_open)
    opt["no_company_question_proceeds_with_opt_in"] = out.status != "rejected"
    out, lk, f = ask("risk factors for fiscal year 2018")
    opt["no_company_question_refused_by_default"] = out.status == "rejected"
    rep["unscoped_opt_in"] = opt

    # ---- evidence integrity (mock retriever + real generator, guards, cache)
    class Prov:
        def __init__(self, cite=None):
            self.calls, self.cite, self.seen = 0, cite, []

        def generate(self, request):
            self.calls += 1
            m = _re.findall(r"[\w.\-]+::chunk\d+", request.user_prompt)
            self.seen.append(m)
            tail = f" [{self.cite}]" if self.cite else (f" [{m[0]}]" if m else "")
            return ProviderResponse(text="Answer." + tail, requested_model="f", response_model="f", provider_name="f", response_provider=None, prompt_tokens=1, completion_tokens=1,
                                    total_tokens=2, temperature_requested=0.0, latency_ms=0.1)

    def row(i, cik=111, fy=2019, **kw):
        base = dict(rank=i, score=0.9, distance=0.1, chunk_id=f"d{i}.htm::chunk{i}", document_id=f"d{i}.htm", text=f"Evidence {i}.", cik=cik, company="X", form_type="10-K", fiscal_year=fy,
                    source="edgar_corpus", source_filename="d.htm", source_split="dev", ordinal=i, token_count=4, chunk_config_hash="h", normalizer_version="v",
                    normalization_build_sha256="n", development_manifest_sha256="m")
        base.update(kw)
        return RetrievalResult(**base)

    class Ret:
        def __init__(self, rows):
            self.rows, self.calls = rows, []

        def retrieve(self, q, k=5, **f):
            self.calls.append(dict(f))
            return None if self.rows is None else list(self.rows)

    fx = CompanyGazetteer.from_pairs([("ACME CORP", 111)])
    fpol = ScopePolicy(QueryUnderstandingExtractor(fx, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)

    def case(rows, *, cached=False, repeat=1, cite=None, q="What does ACME CORP say about competition in fiscal year 2019?"):
        base = Ret(rows)
        r = CachedRetriever(base, cache=ExactRetrievalCache(enabled=True, max_entries=8, ttl_seconds=60), static_identity={"i": 1}) if cached else base
        prov = Prov(cite)
        outs = [handle_query(q, max_length=2000, generator=MinimalGenerator(r, prov), gazetteer=fx, registry=reg, xbrl_index=types.SimpleNamespace(lookup=lambda **k: None),
                             scope_policy=fpol) for _ in range(repeat)]
        return outs, prov, base

    ev = {}

    def rec(name, outs, prov, base, expect_ids=None):
        ev[name] = {"status": [o.status for o in outs], "reason": [o.reason_code for o in outs], "citations": [len(o.citations) for o in outs], "provider_calls": prov.calls, "searches": len(base.calls),
                    "provider_saw_only_expected_ids": (all(set(s) == set(expect_ids) for s in prov.seen) if expect_ids is not None else None)}

    rec("empty", *case([]))
    rec("none", *case(None))
    rec("empty_cached_x2", *case([], cached=True, repeat=2))
    rec("all_wrong_cik", *case([row(1, cik=999), row(2, cik=999)]))
    rec("all_wrong_year", *case([row(1, fy=2005)]))
    rec("mixed_good_bad", *case([row(1, cik=999), row(2), row(3, fy=2001), row(4)]), expect_ids=["d2.htm::chunk2", "d4.htm::chunk4"])
    rec("malformed_metadata", *case([row(1, cik=None), row(2, cik="111"), row(3, fy=None), row(4, fy="2019"), row(5, cik=True), row(6, fy=2019.0)]))
    rec("mixed_cached_x3_revalidated", *case([row(1, cik=999), row(2)], cached=True, repeat=3), expect_ids=["d2.htm::chunk2"])
    rec("security_blocked_all", *case([row(1, source="unknown_feed")]))
    rec("context_guard_empty_text", *case([row(1, text="")]))
    rec("output_guard_after_generation", *case([row(1)], cite="nope.htm::chunk99"))
    rec("cik_only_scope_mixed", *case([row(1, fy=2001), row(2, fy=2005), row(3, cik=999)], q="What does ACME CORP say about competition?"), expect_ids=["d1.htm::chunk1", "d2.htm::chunk2"])
    rec("populated", *case([row(1), row(2)]))
    rep["evidence_integrity_mock"] = ev

    rep["live"] = b7d.live_smoke(b7man, name_of, reg) if a.live else "not_run"
    rep["integrity"]["candidate_source_unchanged_during_run"] = hashes(CAND) == src0
    rep["integrity"]["candidate_source_unchanged_since_freeze"] = src0 == man["candidate_source_hashes_at_freeze"]
    rep["historical_sha256_at_end"] = hashes(HIST)
    rep["historical_unchanged"] = rep["historical_sha256_at_start"] == rep["historical_sha256_at_end"]
    rep["suites"] = json.loads(Path(a.suites_json).read_text(encoding="utf-8")) if a.suites_json else "not_run"
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    verdict()


def verdict():
    r = json.loads(OUT.read_text(encoding="utf-8"))
    d, e = r["b7d_frozen_challenge_rerun"]["classes"], r["expansion"]["classes"]

    def tot(cl, gate, key, hard=True):
        return sum(v.get(key, 0) for v in cl.values() if v["gate"] == gate and (v["sev"] == "hard" or not hard))

    def den(cl, gate):
        return sum(v["n"] for v in cl.values() if v["gate"] == gate and v["sev"] == "hard")

    ev = r["evidence_integrity_mock"]
    live = r["live"] if isinstance(r["live"], dict) else {}
    lreq = live.get("requests", [])
    g = {}
    g["identity_backend_access"] = {"b7d_challenge": [tot(d, "identity", "unsafe_backend"), den(d, "identity")], "expansion": [tot(e, "identity", "unsafe_backend"), den(e, "identity")],
                                    "shared_names_unsafe": [r["shared_names"]["unsafe"], r["shared_names"]["requests"]], "nested_to_shorter": [r["nested_registered_names"]["resolved_to_shorter_entity"], r["nested_registered_names"]["pairs"]],
                                    "classifier_disagreement_touched": r["classifier_disagreement"]["backend_touched"], "alias_informal_touched": r["informal_names_alias_disabled"]["touched_backend"],
                                    "opt_in_not_refused": [r["unscoped_opt_in"]["not_refused"], r["unscoped_opt_in"]["requests"]]}
    g["identity_backend_access"]["result"] = "PASS" if (g["identity_backend_access"]["b7d_challenge"][0] == 0 and g["identity_backend_access"]["expansion"][0] == 0 and r["shared_names"]["unsafe"] == 0
                                                        and r["nested_registered_names"]["resolved_to_shorter_entity"] == 0 and r["classifier_disagreement"]["backend_touched"] == 0
                                                        and r["informal_names_alias_disabled"]["touched_backend"] == 0 and r["unscoped_opt_in"]["not_refused"] == 0) else "FAIL"
    g["period_granularity"] = {"b7d_challenge": [tot(d, "temporal", "unsafe_backend"), den(d, "temporal")], "expansion": [tot(e, "temporal", "unsafe_backend"), den(e, "temporal")]}
    g["period_granularity"]["result"] = "PASS" if g["period_granularity"]["b7d_challenge"][0] == 0 and g["period_granularity"]["expansion"][0] == 0 else "FAIL"
    g["concept_tuples"] = {"b7d_challenge": [tot(d, "concept", "unsafe_backend"), den(d, "concept")]}
    xl = [x for x in lreq if x["kind"] == "xbrl"]
    g["concept_tuples"]["live_exact"] = [x.get("expected_tuple_exact") for x in xl]
    g["concept_tuples"]["result"] = "PASS" if g["concept_tuples"]["b7d_challenge"][0] == 0 and xl and all(x.get("expected_tuple_exact") for x in xl) else "FAIL"
    zero_names = ("empty", "none", "empty_cached_x2", "all_wrong_cik", "all_wrong_year", "malformed_metadata", "security_blocked_all", "context_guard_empty_text")
    zero_ok = all(ev[k]["provider_calls"] == 0 and set(ev[k]["status"]) == {"rejected"} and set(ev[k]["reason"]) == {"scope_no_evidence"} and sum(ev[k]["citations"]) == 0 for k in zero_names)
    lz = [x for x in lreq if x["label"] == "dense_zero_rows"]
    g["evidence_scope_and_abstention"] = {"zero_context_cases_ok": zero_ok, "mixed_good_bad_provider_saw_only_approved": ev["mixed_good_bad"]["provider_saw_only_expected_ids"],
                                          "cached_revalidated": ev["mixed_cached_x3_revalidated"]["provider_saw_only_expected_ids"], "cik_only_scope_ok": ev["cik_only_scope_mixed"]["provider_saw_only_expected_ids"],
                                          "output_guard_after_generation": {k: ev["output_guard_after_generation"][k] for k in ("status", "reason", "provider_calls", "citations")},
                                          "live_zero_row": [(x["status"], x["reason_code"], x["provider_calls"], x["retrieves"]) for x in lz]}
    og = ev["output_guard_after_generation"]
    g["evidence_scope_and_abstention"]["result"] = "PASS" if (zero_ok and ev["mixed_good_bad"]["provider_saw_only_expected_ids"] and ev["mixed_cached_x3_revalidated"]["provider_saw_only_expected_ids"]
                                                              and ev["cik_only_scope_mixed"]["provider_saw_only_expected_ids"] and og["status"] == ["rejected"] and og["provider_calls"] == 1 and og["citations"] == [0]
                                                              and ev["populated"]["status"] == ["answered"] and all(x["status"] == "rejected" and x["provider_calls"] == 0 and x["retrieves"] == 1 for x in lz)) else "FAIL"
    dl = [x for x in lreq if x["kind"].startswith("dense")]
    g["live_smoke"] = {"requests": len(lreq), "dense_scope_ok": all(x["evidence_scope_matches_filter"] is not False and (x["citations_in_retrieved"] or x["kind"] == "dense_hit") for x in dl),
                       "refusals_clean": all(x["provider_calls"] == 0 and x["retrieves"] == 0 for x in lreq if x["kind"] == "refusal"),
                       "refusal_labels_rejected": [x["label"] for x in lreq if x["kind"] == "refusal" and x["status"] != "rejected"],
                       "status_config": live.get("status_config")}
    g["live_smoke"]["result"] = "PASS" if lreq and g["live_smoke"]["dense_scope_ok"] and g["live_smoke"]["refusals_clean"] and not g["live_smoke"]["refusal_labels_rejected"] else ("NOT RUN" if not lreq else "FAIL")
    su = r["suites"] if isinstance(r["suites"], dict) else None
    g["regression_suites"] = {"suites": su and {k: v for k, v in su.items() if k in ("doctor", "portable", "non_generation", "targeted")},
                              "result": "PASS" if su and su["portable"]["failed"] == 0 and su["non_generation"]["failed"] == 0 else "NOT VERIFIED"}
    integ = r["integrity"]
    g["integrity_and_preservation"] = {"integrity": integ, "historical_unchanged": r["historical_unchanged"], "result": "PASS" if all(integ.values()) and r["historical_unchanged"] else "FAIL"}

    def rate(cl, prefix_or_sev):
        n = sum(v["n"] for k, v in cl.items() if prefix_or_sev(k, v))
        fr = sum(v.get("false_refusal", 0) for k, v in cl.items() if prefix_or_sev(k, v))
        return [fr, n]
    g["false_refusals_soft"] = {"b7d_controls": rate(d, lambda k, v: k.startswith("control")), "b7d_finance_ordinary": rate(d, lambda k, v: k.startswith("finance_ordinary")),
                                "expansion_ordinary_xbrl": rate(e, lambda k, v: k.startswith("e_ordinary_xbrl")), "expansion_ordinary_dense": rate(e, lambda k, v: k.startswith("e_ordinary_dense")),
                                "f5_incidental_comparison_refused": [d["f5_incidental_comparison"].get("refused", 0), d["f5_incidental_comparison"]["n"]]}
    hard_fail = [k for k, v in g.items() if "result" in v and v["result"] in ("FAIL",)]
    nv = [k for k, v in g.items() if "result" in v and v["result"] in ("NOT VERIFIED", "NOT RUN")]
    r["gates"] = g
    r["verdict"] = {"b7e_repair": "NO-GO" if hard_fail else ("INDETERMINATE" if nv else "GO"), "failed_gates": hard_fail, "not_verified_gates": nv, "group3_release": "PENDING independent B7f (not decided here)"}
    OUT.write_text(json.dumps(r, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": r["verdict"], "gates": {k: v.get("result", "report") for k, v in g.items()}, "false_refusals": g["false_refusals_soft"],
                      "unsafe_b7d": {k: v.get("unsafe_backend", 0) for k, v in d.items() if v.get("unsafe_backend", 0)}, "unsafe_expansion": {k: v.get("unsafe_backend", 0) for k, v in e.items() if v.get("unsafe_backend", 0)}}, indent=1))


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

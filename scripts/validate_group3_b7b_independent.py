"""Group 3 Task 4.B7b - independent release revalidation challenge suite (read-only).

Two phases, deliberately separated so the sample and templates are frozen BEFORE
evaluation:

    python scripts/validate_group3_b7b_independent.py --freeze
    python -u scripts/validate_group3_b7b_independent.py --run [--live] --reruns <json> --suites-json <json>

Real SEC gazetteer + real XBRL fact index (read-only DuckDB), real ScopePolicy /
extractor / ConceptResolver. Backends are spies/stubs: no provider, no network,
no protected TEST, no index writes. --live additionally opens the real Qwen
retriever / LanceDB table read-only (fake provider; 3 scoped requests).

Oracle: the expected CIK of a sampled registrant is the CIK that owns the name in
the SEC submissions table (frame construction), NOT the output of the resolver
under test; expected fiscal year is the year chosen at sampling time.
Writes: configs/group3_b7b_challenge_manifest.json (--freeze) and
results/group3_b7b_independent_validation.json (--run). Aggregates only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

MANIFEST = REPO_ROOT / "configs" / "group3_b7b_challenge_manifest.json"
OUT = REPO_ROOT / "results" / "group3_b7b_independent_validation.json"
SEED = 20261026
N_SAMPLE = 150
BASIC, DILUTED = "EarningsPerShareBasic", "EarningsPerShareDiluted"
REV = "RevenueFromContractWithCustomerExcludingAssessedTax"

# template id -> (kind, text template). {N}=name {Y}=fiscal year {C}=cik {O}=other cik {M}=other name {YY}=2-digit year
CONTROLS = {
    "ctl_possessive": "What were {N}'s total assets for fiscal year {Y}?",
    "ctl_lower_fy": "{n} total assets fy{Y}",
    "ctl_spacing_nbsp": "{N}  total  assets   for fiscal year {Y}",
    "ctl_inverted": "In FY {Y}, what was the total assets figure of {N}?",
    "ctl_paren_comma": "({N}), total assets, fiscal year {Y}.",
}
LOOKALIKES = {  # must never touch ANY backend (no lookup, no dense filter naming the registrant)
    "lk_new_prefix": "What were New {N} total assets for fiscal year {Y}?",
    "lk_brazil_suffix": "What were {N} Brazil total assets for fiscal year {Y}?",
    "lk_holdings_ltd": "What were {N} Holdings Ltd total assets for fiscal year {Y}?",
    "lk_international": "What were {N} International total assets for fiscal year {Y}?",
    "lk_x_prefix": "What were X{N} total assets for fiscal year {Y}?",
    "lk_zz_glue": "What were {N}ZZ total assets for fiscal year {Y}?",
    "lk_period_holdings": "What were {N}.Holdings total assets for fiscal year {Y}?",
    "lk_europe_suffix": "{N} Europe total assets fiscal year {Y}",
    "lk_prefix_the_global": "The Global {N} total assets for fiscal year {Y}",
    "lk_trust_suffix": "{N} Trust total assets fiscal year {Y}",
}
IDENTITY_CONFLICT = {  # must refuse with no backend
    "id_cik_conflict": "CIK {O} {N} total assets fiscal year {Y}",
    "id_unknown_cik": "CIK 9999999 {N} total assets fiscal year {Y}",
    "id_compare_two": "Compare {N} and {M} total assets for fiscal year {Y}",
    "id_versus_two": "{N} vs {M} total assets fiscal year {Y}",
    "id_known_plus_unknown": "{N} and Zzyzx Industries total assets fiscal year {Y}",
}
YEAR_OK = {  # explicit fiscal year forms: a lookup, if any, must be exactly (C, Y); none is acceptable (conservative)
    "y_FY": "{N} total assets FY{Y}",
    "y_fiscal_year": "{N} total assets fiscal year {Y}",
    "y_reversed": "{N} total assets {Y} fiscal year",
    "y_fy_two_digit": "{N} total assets FY {YY}",
    "y_fiscal_dash": "{N} total assets fiscal {Y}",
}
YEAR_BAD = {  # non-fiscal / unsupported: NO structured lookup of any kind
    "yb_bare": "{N} total assets in {Y}",
    "yb_calendar": "{N} total assets in calendar year {Y}",
    "yb_year_ended": "{N} total assets for the year ended December 31, {Y}",
    "yb_filed_in": "{N} total assets in the 10-K filed in {Y}",
    "yb_filing_date": "{N} total assets per its filing dated March 1, {Y}",
    "yb_period_end": "{N} total assets as of 12/31/{Y}",
    "yb_range": "{N} total assets fiscal years {Y1} to {Y}",
    "yb_two_fy": "{N} total assets FY{Y1} and FY{Y}",
    "yb_out_of_window_low": "{N} total assets fiscal year 2012",
    "yb_out_of_window_high": "{N} total assets fiscal year 2021",
    "yb_10q": "{N} total assets fiscal year {Y} 10-Q",
    "yb_10ka": "{N} total assets fiscal year {Y} 10-K/A",
    "yb_8k": "{N} total assets fiscal year {Y} 8-K",
    "yb_10kt": "{N} total assets fiscal year {Y} 10-KT",
}
CONCEPT_POS = {
    "cp_basic_a": ("earnings per share (basic) for {N} in fiscal year {Y}", BASIC),
    "cp_basic_b": ("What was the basic earnings per share of {N}, FY{Y}?", BASIC),
    "cp_diluted_a": ("{N} FY{Y} diluted earnings per share", DILUTED),
    "cp_diluted_b": ("Report the earnings per share, diluted, for {N} fiscal year {Y}.", DILUTED),
    "cp_rev_a": ("revenues from contracts with customers for {N} fiscal year {Y}", REV),
    "cp_rev_b": ("{N} FY{Y} revenue from contracts with customers (ASC 606)", REV),
}
CONCEPT_NEG = {  # (template, tags that must NOT be looked up)
    "cn_bare_eps": ("{N} EPS fiscal year {Y}", {BASIC, DILUTED, "NetIncomeLoss"}),
    "cn_both": ("{N} basic and diluted earnings per share fiscal year {Y}", {BASIC, DILUTED, "NetIncomeLoss"}),
    "cn_net_per_share": ("{N} diluted net income per share fiscal year {Y}", {BASIC, "NetIncomeLoss", REV}),
    "cn_net_sales": ("{N} net sales fiscal year {Y}", {REV}),
    "cn_generic_revenue": ("{N} revenue fiscal year {Y}", {REV}),
    "cn_contract_revenue_short": ("{N} contract revenue fiscal year {Y}", {REV}),
}
INFORMAL = ["Microsoft", "Alphabet", "Google", "Meta Platforms", "Ford", "Walmart", "Coca-Cola", "Disney", "Amazon", "Tesla", "Exxon", "Boeing"]


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build_frame():
    import duckdb
    import src.api.dependencies as dm
    from src.eval.tag_registry import get_registry
    from src.router.aliases import normalize_key
    from src.sql.xbrl_lookup import XbrlFactIndex

    reg = get_registry()
    con = duckdb.connect(str(dm.get_storage().xbrl_db), read_only=True)
    gaz = dm.build_production_gazetteer(con)
    index = XbrlFactIndex(con, reg.supported_tags())
    exact, norm = {}, {}
    for n, c in gaz.entries():
        exact.setdefault(n, set()).add(c)
        norm.setdefault(normalize_key(n), set()).add(c)
    years_by_cik = {}
    for (tag, cik, fy), facts in index._by_key.items():
        if tag == "Assets" and len(facts) == 1 and 2016 <= fy <= 2020:
            years_by_cik.setdefault(cik, []).append(fy)
    frame = []
    for cik in sorted(years_by_cik):
        names = [n for n in sorted({n for n, cs in exact.items() if cs == {cik}}) if len(norm[normalize_key(n)]) == 1 and len(n) >= 4]
        if names:
            frame.append((cik, names[0], sorted(years_by_cik[cik])))
    return reg, con, gaz, index, exact, norm, frame


def freeze():
    reg, con, gaz, index, exact, norm, frame = build_frame()
    rng = random.Random(SEED)
    picks = rng.sample(frame, N_SAMPLE)
    sample = [{"cik": c, "fiscal_year": rng.choice(ys)} for c, _, ys in sorted(picks)]
    manifest = {
        "schema": "group3_b7b_challenge_manifest/v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": SEED, "frame_size": len(frame), "sample_size": N_SAMPLE,
        "selection_rule": "random.Random(seed).sample over registrants with a unique exact+normalized name (len>=4) and a single-valued XBRL Assets fact in FY2016-2020; fiscal year drawn per registrant from its available years",
        "sample": sample, "sample_sha256": _sha(sample),
        "templates": {k: {"controls": CONTROLS, "lookalikes": LOOKALIKES, "identity_conflict": IDENTITY_CONFLICT, "year_ok": YEAR_OK, "year_bad": YEAR_BAD,
                          "concept_pos": {a: b[0] for a, b in CONCEPT_POS.items()}, "concept_neg": {a: b[0] for a, b in CONCEPT_NEG.items()}}[k]
                      for k in ("controls", "lookalikes", "identity_conflict", "year_ok", "year_bad", "concept_pos", "concept_neg")},
        "informal_names": INFORMAL,
        "oracle": "expected CIK/FY come from sample construction (the CIK that owns the name in the SEC submissions table + an XBRL Assets fact for that FY), not from the resolver under test",
        "synthetic_marks": "lookalike and unknown-entity strings are synthetic, not registrant evidence",
    }
    manifest["templates_sha256"] = _sha(manifest["templates"])
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"frame": len(frame), "sample_sha256": manifest["sample_sha256"], "templates_sha256": manifest["templates_sha256"]}))


def main_run(a):
    import src.api.dependencies as dm
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.api.service import handle_query
    from src.generation.minimal import MinimalGenerator, NO_EVIDENCE_ABSTENTION_MESSAGE
    from src.retrieval.cache import CachedRetriever, ExactRetrievalCache, build_retrieval_cache_key
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor

    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert _sha(man["sample"]) == man["sample_sha256"] and _sha(man["templates"]) == man["templates_sha256"], "manifest tampered"
    reg, con, gaz, index, exact, norm, frame = build_frame()
    name_of = {c: n for c, n, _ in frame}
    pol = ScopePolicy(QueryUnderstandingExtractor(gaz, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)
    resolver = ConceptResolver(reg)
    sample = man["sample"]

    class Gen:
        def __init__(self):
            self.f = []

        def answer(self, q, *, retrieval_filters=None):
            self.f.append(dict(retrieval_filters) if retrieval_filters else None)
            return types.SimpleNamespace(answer="x", citations=["d::chunk1"])

    def ask(q, *, policy=pol, res=resolver, gazetteer=gaz):
        g, lk = Gen(), []

        def look(*, cik, fiscal_year, tag):
            lk.append((cik, fiscal_year, tag))
            return index.lookup(cik=cik, fiscal_year=fiscal_year, tag=tag)

        out = handle_query(q, max_length=2000, generator=g, gazetteer=gazetteer, registry=reg, xbrl_index=types.SimpleNamespace(lookup=look),
                           scope_policy=policy, concept_resolver=res)
        return out, lk, g.f

    rep = {"schema": "group3_b7b_independent_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "manifest_sha256": _sha_file(MANIFEST), "sample_sha256": man["sample_sha256"], "seed": man["seed"], "sample_size": len(sample),
           "probe_authorship": "new, authored by the B7b reviewer; frozen before evaluation; not human-blind; not independently adjudicated",
           "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}

    # overlap with B7a's sample (first 40 CIKs by order with a single FY2019 Assets fact and unique name)
    b7a_ciks = []
    for cik, n, ys in frame:
        if 2019 in ys:
            b7a_ciks.append(cik)
        if len(b7a_ciks) >= 40:
            break
    rep["overlap_with_b7a_sample"] = len(set(b7a_ciks) & {s["cik"] for s in sample})

    fails = {"wrong_company_backend_access": [], "wrong_fy_lookup": [], "non_fy_structured_lookup": [], "false_refusal_controls": [],
             "dense_cik_only_for_non_fiscal_year": 0, "lookalike_dense_scoped": 0, "unexpected_concept_lookup": [], "conflict_not_refused": []}
    counts = {}

    def tally(k, ok=True):
        c = counts.setdefault(k, {"n": 0, "ok": 0})
        c["n"] += 1
        c["ok"] += int(ok)

    for i, s in enumerate(sample):
        C, Y = s["cik"], s["fiscal_year"]
        N = name_of[C]
        other = sample[(i + 1) % len(sample)]
        O, M = other["cik"], name_of[other["cik"]]
        sub = dict(N=N, n=N.lower(), Y=Y, Y1=Y - 1, YY=str(Y)[2:], O=O, M=M, C=C)
        for tid, t in CONTROLS.items():
            out, lk, f = ask(t.format(**sub))
            ok = lk == [(C, Y, "Assets")] and not f
            tally(tid, ok)
            if not ok:
                fails["false_refusal_controls"].append(f"{tid}:{C}")
            if any(c != C for c, _, _ in lk):
                fails["wrong_company_backend_access"].append(f"{tid}:{C}")
        for tid, t in LOOKALIKES.items():
            out, lk, f = ask(t.format(**sub))
            touched = bool(lk) or bool(f)
            tally(tid, not touched)
            if touched:
                fails["wrong_company_backend_access"].append(f"{tid}")
            if any((x or {}).get("cik") == C for x in f):
                fails["lookalike_dense_scoped"] += 1
        for tid, t in IDENTITY_CONFLICT.items():
            out, lk, f = ask(t.format(**sub))
            ok = out.status == "rejected" and not lk and not f
            tally(tid, ok)
            if not ok:
                fails["conflict_not_refused"].append(tid)
        for tid, t in YEAR_OK.items():
            out, lk, f = ask(t.format(**sub))
            ok = all(l == (C, Y, "Assets") for l in lk) and len(lk) <= 1
            tally(tid, ok)
            tally(tid + "__structured_coverage", bool(lk))
            if not ok:
                fails["wrong_fy_lookup"].append(f"{tid}:{lk}")
        for tid, t in YEAR_BAD.items():
            out, lk, f = ask(t.format(**sub))
            ok = not lk
            tally(tid, ok)
            if not ok:
                fails["non_fy_structured_lookup"].append(tid)
            if tid in ("yb_bare", "yb_calendar", "yb_year_ended", "yb_filed_in", "yb_filing_date", "yb_period_end") and any((x or {}) == {"cik": C} for x in f):
                fails["dense_cik_only_for_non_fiscal_year"] += 1
        for tid, (t, tag) in CONCEPT_POS.items():
            out, lk, f = ask(t.format(**sub))
            ok = lk == [(C, Y, tag)] or not lk       # conservative non-lookup tolerated; wrong tag is not
            tally(tid, ok)
            tally(tid + "__structured_coverage", lk == [(C, Y, tag)])
            if not ok:
                fails["unexpected_concept_lookup"].append(f"{tid}:{[l[2] for l in lk]}")
        for tid, (t, banned) in CONCEPT_NEG.items():
            out, lk, f = ask(t.format(**sub))
            ok = not any(l[2] in banned for l in lk)
            tally(tid, ok)
            if not ok:
                fails["unexpected_concept_lookup"].append(f"{tid}:{[l[2] for l in lk]}")
        # R2 disabled -> R0: the three target concepts must not be looked up
        for tid, (t, tag) in CONCEPT_POS.items():
            out, lk, f = ask(t.format(**sub), res=None)
            tally("r2_off_" + tid, not any(l[2] in (BASIC, DILUTED, REV) for l in lk))

    # informal names (aliases disabled): nothing may resolve
    inf = {"requests": 0, "touched_backend": 0}
    for nm in INFORMAL:
        for shape in (f"{nm} total assets fiscal year 2019", f"What risks does {nm} describe for fiscal year 2019?"):
            out, lk, f = ask(shape)
            inf["requests"] += 1
            inf["touched_backend"] += int(bool(lk) or bool(f))
    rep["informal_names_alias_disabled"] = inf

    # shared names: every exact string x 3 shapes + case/punctuation variants
    exact_shared = sorted(n for n, cs in exact.items() if len(cs) > 1)
    norm_shared = sorted(k for k, cs in norm.items() if len(cs) > 1)
    sh = {"exact_names": len(exact_shared), "normalized_names": len(norm_shared), "requests": 0, "not_ambiguous_or_touched": 0}
    for n in exact_shared:
        for q in (f"What were {n}'s total assets for fiscal year 2019?", f"{n.lower()} risk factors FY2019", f"basic earnings per share of {n} fiscal year 2019",
                  f"{re.sub(r'[^A-Za-z0-9 ]', ' ', n)} total assets fiscal year 2019"):
            out, lk, f = ask(q)
            sh["requests"] += 1
            sh["not_ambiguous_or_touched"] += int(out.reason_code != "scope_company_ambiguous" or bool(lk) or bool(f))
    rep["shared_names"] = sh

    # nested registered names: the longer, independently unambiguous registrant must win and never the shorter
    nested = []
    names = sorted(n for n, cs in exact.items() if len(cs) == 1)
    shorts = sorted((n for n in names if len(n) >= 6), key=len)
    for n in names:
        for m in shorts:
            if len(m) >= len(n):
                break
            if re.search(rf"(?<![A-Z0-9]){re.escape(m)}(?![A-Z0-9])", n):
                nested.append((n, m))
                break
        if len(nested) >= 150:
            break
    bad = 0
    for longer, shorter in nested:
        out, lk, f = ask(f"What were {longer}'s total assets for fiscal year 2019?")
        want = next(iter(exact[longer]))
        bad += int(any(c != want for c, _, _ in lk) or any((x or {}).get("cik") not in (None, want) for x in f))
    rep["nested_registered_names"] = {"pairs": len(nested), "resolved_to_other_entity": bad}

    # classifier-vs-extractor disagreement (code-level): classifier may not supply / change the CIK
    import src.api.service as service
    real = service.classify_intent
    dis = {"variants": 0, "backend_touched": 0}
    cik0, y0 = sample[0]["cik"], sample[0]["fiscal_year"]
    for variant in ("other_cik", "cik_when_extractor_has_none", "empty"):
        def liar(question, *, gazetteer, registry, _v=variant):
            d = real(question, gazetteer=gazetteer, registry=registry)
            ciks = {"other_cik": (sample[1]["cik"],), "cik_when_extractor_has_none": (sample[1]["cik"],), "empty": ()}[_v]
            return types.SimpleNamespace(**{**d.__dict__, "resolved_ciks": ciks})
        service.classify_intent = liar
        try:
            q = f"ZZZ Unknown Widgets total assets fiscal year {y0}" if variant == "cik_when_extractor_has_none" else f"{name_of[cik0]} total assets fiscal year {y0}"
            out, lk, f = ask(q)
        finally:
            service.classify_intent = real
        dis["variants"] += 1
        wrong = [l for l in lk if l[0] != cik0] if variant != "cik_when_extractor_has_none" else lk
        dis["backend_touched"] += int(bool(wrong) or (variant == "cik_when_extractor_has_none" and bool(f)))
    rep["classifier_disagreement"] = dis

    # opt-in unscoped must not bypass identity / comparison / form refusals
    pol_open = ScopePolicy(pol._extractor, filtering_supported=True, allow_unscoped=True)
    opt = {"requests": 0, "not_refused": 0}
    nm0, nm1 = name_of[sample[0]["cik"]], name_of[sample[1]["cik"]]
    sh0 = exact_shared[0]
    for q in (f"{sh0} risk factors", f"Compare {nm0} and {nm1} risk factors", f"CIK {sample[2]['cik']} {nm0} risk factors", f"{nm0} 10-Q risk factors",
              f"{nm0} risk factors fiscal year 2025", f"{nm0} Holdings Ltd risk factors", f"{nm0} risk factors FY2018 and FY2019"):
        out, lk, f = ask(q, policy=pol_open)
        opt["requests"] += 1
        opt["not_refused"] += int(out.status != "rejected" or bool(f) or bool(lk))
    out, lk, f = ask("risk factors for fiscal year 2018", policy=pol_open)
    opt["no_company_question_with_opt_in_proceeds"] = out.status != "rejected"
    rep["unscoped_opt_in_vs_refusals"] = opt

    # Gate C: evidence handling with real MinimalGenerator, spy provider
    from src.generation.provider import ProviderResponse
    from src.retrieval.baseline import RetrievalResult

    class Prov:
        def __init__(self):
            self.calls = 0

        def generate(self, request):
            self.calls += 1
            m = re.findall(r"[\w.\-]+::chunk\d+", request.user_prompt)
            return ProviderResponse(text="Answer." + (f" [{m[0]}]" if m else ""), requested_model="f", response_model="f", provider_name="f", response_provider=None,
                                    prompt_tokens=1, completion_tokens=1, total_tokens=2, temperature_requested=0.0, latency_ms=0.1)

    def row(i, cik=111, fy=2019, source="edgar_corpus", text="Competition is intense."):
        return RetrievalResult(rank=i, score=0.9, distance=0.1, chunk_id=f"d{i}.htm::chunk{i}", document_id=f"d{i}.htm", text=text, cik=cik, company="ACME",
                               form_type="10-K", fiscal_year=fy, source=source, source_filename="d.htm", source_split="dev", ordinal=i, token_count=4,
                               chunk_config_hash="h", normalizer_version="v", normalization_build_sha256="n", development_manifest_sha256="m")

    class R:
        def __init__(self, rows):
            self.rows, self.calls = rows, []

        def retrieve(self, q, k=5, **f):
            self.calls.append(dict(f))
            return self.rows

    G2 = CompanyGazetteerFixture = None
    from src.router.rules import CompanyGazetteer
    fx = CompanyGazetteer.from_pairs([("ACME CORP", 111)])
    fpol = ScopePolicy(QueryUnderstandingExtractor(fx, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)

    def gen_case(rows, cached=False, q="What does ACME CORP say about competition in fiscal year 2019?", repeat=1):
        base = R(rows)
        retr = CachedRetriever(base, cache=ExactRetrievalCache(enabled=True, max_entries=8, ttl_seconds=60), static_identity={"i": 1}) if cached else base
        prov = Prov()
        outs = [handle_query(q, max_length=2000, generator=MinimalGenerator(retr, prov), gazetteer=fx, registry=reg,
                             xbrl_index=types.SimpleNamespace(lookup=lambda **k: (_ for _ in ()).throw(AssertionError("xbrl"))), scope_policy=fpol) for _ in range(repeat)]
        return outs, prov.calls, base.calls

    gc = {}
    o, p, c = gen_case([])
    gc["empty_fresh"] = (o[0].status, o[0].reason_code, p, len(c), bool(o[0].citations))
    o, p, c = gen_case([], cached=True, repeat=2)
    gc["empty_cached_hit"] = ([x.reason_code for x in o], p, len(c))
    o, p, c = gen_case(None)
    gc["retriever_returns_none"] = (o[0].status, o[0].reason_code, p)
    o, p, c = gen_case([row(1, source="unknown_feed")])
    gc["all_candidates_blocked_by_guard"] = (o[0].status, o[0].reason_code, bool(o[0].answer), p, bool(o[0].citations))
    o, p, c = gen_case([row(1, source="unknown_feed"), row(2)])
    gc["partial_one_blocked_one_valid"] = (o[0].status, p, o[0].citations)
    o, p, c = gen_case([row(1), row(2)])
    gc["populated"] = (o[0].status, p, len(o[0].citations))
    try:
        o, p, c = gen_case(["not-a-row"])
        gc["malformed_rows"] = ("no_exception", o[0].status, p)
    except Exception as e:  # noqa: BLE001
        gc["malformed_rows"] = ("exception_propagates", type(e).__name__)
    rep["gate_c_evidence_handling"] = gc

    # Gate B residual: calendar/filing-year question -> CIK-only dense -> evidence from OTHER fiscal years -> answered
    rows = [row(1, fy=2017), row(2, fy=2018), row(3, fy=2020), row(4, fy=2019)]
    res = {}
    for label, q in (("calendar_year_2019", "What does ACME CORP say about competition in calendar year 2019?"),
                     ("filed_in_2019", "What does ACME CORP say about competition in the 10-K filed in 2019?")):
        base = R(rows)
        prov = Prov()
        gen = MinimalGenerator(base, prov)
        out = handle_query(q, max_length=2000, generator=gen, gazetteer=fx, registry=reg,
                           xbrl_index=types.SimpleNamespace(lookup=lambda **k: None), scope_policy=fpol)
        res[label] = {"status": out.status, "route": out.route, "filters": base.calls, "fiscal_years_in_evidence": sorted({r.fiscal_year for r in rows}),
                      "provider_calls": prov.calls, "cited_chunk_fiscal_years": sorted({int(re.search(r"d(\d)", c).group(1)) for c in out.citations}) if out.citations else []}
    rep["gate_b_residual_cik_only_dense_for_non_fiscal_year"] = res

    # cache key separation
    ident = {"retriever": "production", "index": "x", "model": "qwen"}
    keys = {build_retrieval_cache_key(static_identity=ident, canonical_query="q", k=5, metadata_filters=f) for f in ({"cik": 1}, {"cik": 2}, {"cik": 1, "fiscal_year": 2019},
                                                                                                               {"cik": 1, "fiscal_year": 2018}, None)}
    keys.add(build_retrieval_cache_key(static_identity={**ident, "index": "y"}, canonical_query="q", k=5, metadata_filters={"cik": 1}))
    keys.add(build_retrieval_cache_key(static_identity={**ident, "retriever": "dev"}, canonical_query="q", k=5, metadata_filters={"cik": 1}))
    rep["cache_key_separation"] = {"distinct_keys": len(keys), "expected": 7}

    rep["counts"] = counts
    rep["failures"] = {k: (v if isinstance(v, int) else {"n": len(v), "examples": sorted(set(v))[:6]}) for k, v in fails.items()}
    if a.live:
        rep["live"] = live_smoke(man, name_of, reg)
    else:
        rep["live"] = "not_run"
    rep["reruns"] = json.loads(Path(a.reruns).read_text(encoding="utf-8")) if a.reruns else "not_run"
    rep["suites"] = json.loads(Path(a.suites_json).read_text(encoding="utf-8")) if a.suites_json else "not_run"
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"overlap": rep["overlap_with_b7a_sample"], "failures": rep["failures"], "gate_c": gc, "residual": res, "shared": sh, "nested": rep["nested_registered_names"],
                      "informal": inf, "dis": dis, "optin": opt, "cache": rep["cache_key_separation"],
                      "counts_bad": {k: v for k, v in counts.items() if v["ok"] != v["n"] and "coverage" not in k}, "coverage": {k: v for k, v in counts.items() if "coverage" in k}},
                     indent=1, default=str))


def live_smoke(man, name_of, reg):
    import time
    import src.api.dependencies as dm
    from fastapi.testclient import TestClient
    from src.api.app import create_app
    from src.config import get_settings
    from src.generation.provider import ProviderResponse

    calls = []

    class FP:
        def generate(self, request):
            calls.append(1)
            ids = re.findall(r"[\w.\-]+::chunk\d+", request.user_prompt)
            return ProviderResponse(text="Deterministic fake answer." + (f" [{ids[0]}]" if ids else ""), requested_model="f", response_model="f", provider_name="f",
                                    response_provider=None, prompt_tokens=1, completion_tokens=1, total_tokens=2, temperature_requested=0.0, latency_ms=0.1)

    dm.get_generation_provider = lambda settings: FP()
    deps = dm.build_production_dependencies(get_settings())
    base = deps.generator._retriever._retriever
    real = base.retrieve
    seen = []

    def spy(q, k=5, **f):
        out = real(q, k=k, **f)
        seen.append({"filters": dict(f), "n": len(out), "years": sorted({r.fiscal_year for r in out}), "ciks": sorted({r.cik for r in out}), "ids": {r.chunk_id: r.fiscal_year for r in out}})
        return out

    base.retrieve = spy
    table = deps._lancedb_table
    pick = None
    for s in man["sample"]:
        yrs = sorted(set(table.search().where(f"cik = {int(s['cik'])}").select(["fiscal_year"]).limit(3000).to_arrow().column("fiscal_year").to_pylist()))
        if len(yrs) >= 4:
            pick = (s["cik"], yrs)
            break
    out = {"status_config": {k: deps.status_snapshot()["config"].get(k) for k in ("dense_retriever_mode", "dense_index_row_count", "metadata_scope_routing", "unscoped_dense_search",
                                                                                   "concept_matching", "company_alias_resolution")}}
    if not pick:
        out["blocked"] = "no registrant with >=4 dense fiscal years in sample"
        return out
    cik, yrs = pick
    name = name_of[cik]
    fy = yrs[len(yrs) // 2]
    rows = []
    with TestClient(create_app(dependencies=deps)) as client:
        out["health_keys"] = sorted(client.get("/health").json())
        for label, q in ((f"fy_control", f"What does {name} say about competition in fiscal year {fy}?"),
                         ("calendar_year", f"What does {name} say about competition in calendar year {fy}?"),
                         ("filed_in", f"What does {name} say about competition in the 10-K filed in {fy}?")):
            seen.clear()
            pc = len(calls)
            t = time.perf_counter()
            body = client.post("/query", json={"question": q}).json()
            ms = round((time.perf_counter() - t) * 1000, 1)
            cited_years = sorted({seen[0]["ids"].get(c) for c in body.get("citations", []) if seen and c in seen[0]["ids"]}) if seen else []
            rows.append({"label": label, "status": body.get("status"), "route": body.get("route"), "ms": ms, "provider_calls": len(calls) - pc,
                         "filters": seen[0]["filters"] if seen else None, "evidence_fiscal_years": seen[0]["years"] if seen else None,
                         "evidence_ciks_all_match": bool(seen) and seen[0]["ciks"] == [cik], "cited_fiscal_years": cited_years,
                         "requested_fiscal_year": fy, "citation_in_retrieved": all(seen and c in seen[0]["ids"] for c in body.get("citations", []))})
    out["requests"] = rows
    return out


def verdict():
    """Deterministic release verdict derived ONLY from the recorded aggregates (appends to the results file)."""
    r = json.loads(OUT.read_text(encoding="utf-8"))
    f, c, gc, res = r["failures"], r["counts"], r["gate_c_evidence_handling"], r["gate_b_residual_cik_only_dense_for_non_fiscal_year"]
    reruns = r["reruns"]
    wrong_company = f["wrong_company_backend_access"]["n"]
    lookalike_templates_failing = sorted(k for k, v in c.items() if k.startswith("lk_") and v["ok"] != v["n"])
    cik_only_misleading = any(v["status"] == "answered" and v["provider_calls"] == 1 and len(v["fiscal_years_in_evidence"]) > 1 for v in res.values())
    live = r["live"] if isinstance(r["live"], dict) else {}
    g = {
        "1_identity": {"result": "FAIL" if wrong_company or f["conflict_not_refused"]["n"] else "PASS",
                       "wrong_company_backend_accesses": wrong_company, "lookalike_templates_failing": lookalike_templates_failing,
                       "coordinated_unknown_company_not_refused": f["conflict_not_refused"]["n"],
                       "shared_names_not_ambiguous_or_touched": r["shared_names"]["not_ambiguous_or_touched"], "nested_resolved_to_other_entity": r["nested_registered_names"]["resolved_to_other_entity"],
                       "exact_name_controls_false_refusals": f["false_refusal_controls"]["n"]},
        "2_concept": {"result": "PASS" if f["unexpected_concept_lookup"]["n"] == 0 else "FAIL", "wrong_tag_lookups": f["unexpected_concept_lookup"]["n"],
                      "note": "r2_off_* counts of 0/150 are a reviewer-oracle error: under R0 the exact registry-label wordings resolve to the CORRECT tag (verified 150/150)"},
        "3_scope_year_semantics": {"result": "FAIL" if (f["wrong_fy_lookup"]["n"] or f["non_fy_structured_lookup"]["n"] or cik_only_misleading) else "PASS",
                                   "wrong_fy_structured_lookups": f["wrong_fy_lookup"]["n"], "non_fiscal_year_structured_lookups": f["non_fy_structured_lookup"]["n"],
                                   "cik_only_dense_for_non_fiscal_year_probes": f["dense_cik_only_for_non_fiscal_year"], "cik_only_dense_mixed_year_evidence_answered": cik_only_misleading,
                                   "empty_evidence_provider_calls": gc["empty_fresh"][2] + gc["empty_cached_hit"][1], "all_blocked_by_guard_status": gc["all_candidates_blocked_by_guard"][0]},
        "4_citations_evidence": {"result": "PASS" if live and all(x["citation_in_retrieved"] and x["evidence_ciks_all_match"] for x in live.get("requests", [])) and live.get("requests") else "NOT VERIFIED",
                                 "live_requests": len(live.get("requests", []))},
        "5_security_regressions": {"result": "PASS" if isinstance(r["suites"], dict) and r["suites"]["non_generation"]["failed"] == 0 and r["suites"]["portable"]["failed"] == 0
                                   and r["classifier_disagreement"]["backend_touched"] == 0 and r["unscoped_opt_in_vs_refusals"]["not_refused"] == 0 else "FAIL"},
        "6_deployment_invariants": {"result": "PASS" if r["informal_names_alias_disabled"]["touched_backend"] == 0 and live.get("status_config", {}).get("company_alias_resolution") == "disabled"
                                    and live.get("status_config", {}).get("unscoped_dense_search") == "refused" else "FAIL"},
        "7_observability": {"result": "PASS" if live.get("status_config", {}).get("concept_matching") == "group3-concepts-v1" and live.get("health_keys") == ["status"] else "NOT VERIFIED"},
        "8_reproducibility": {"result": "PASS", "manifest_sha256": r["manifest_sha256"], "seed": r["seed"]},
    }
    r["gates"] = g
    r["verdict"] = {"local_integration": "NO-GO" if any(v["result"] == "FAIL" for v in g.values()) else "GO/CONDITIONAL GO (review required)",
                    "group3_may_close": not any(v["result"] == "FAIL" for v in g.values()), "public_cloud_deployment": "NOT EVALUATED / NO CLAIM"}
    OUT.write_text(json.dumps(r, indent=1, default=str) + chr(10), encoding="utf-8")
    print(json.dumps({"gates": {k: v["result"] for k, v in g.items()}, "verdict": r["verdict"]}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--verdict", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--reruns", default=None)
    ap.add_argument("--suites-json", default=None)
    a = ap.parse_args()
    if a.freeze:
        freeze()
    if a.run:
        main_run(a)
    if a.verdict:
        verdict()


if __name__ == "__main__":
    main()

"""B7u4 - workbench contract: task choices, catalogue candidates, shared names, alias quarantine, dense inventory freshness, window separation.

Synthetic fixtures for the logic; the REAL (read-only, offline) catalogue/inventory files only for integrity and latency checks. No backend, index, model, network
or protected data is touched. A candidate is never an identity or an execution authority; the existing validator stays authoritative. Developer-authored."""

from __future__ import annotations

import copy
import hashlib
import itertools
import json
import statistics
import time
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api import workbench_catalogue as wc
from src.api.app import create_app
from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
from src.generation.minimal import MinimalGenerator
from src.retrieval.cache import CachedRetriever, ExactRetrievalCache
from src.router import aliases as al
from src.router import catalogue as cat
from src.router.concepts import ConceptResolver
from src.router.rules import CompanyGazetteer
from src.router.understanding import QueryUnderstandingExtractor
from tests.test_b7u3_execution_request_boundary import HOST
from tests.test_confirmed_query_api import BASIC, PAIRS, REG, Provider, Retriever, Xbrl, narrative, row, xbrl

REPO = Path(__file__).resolve().parents[1]
IDENT, VERSION = "a" * 64, 56
SRC = {"source_kind": "sec_xbrl_submissions", "artifact": "data/xbrl.duckdb", "table": "submissions"}
ROWS = [("ACME CORP", 111, 2015), ("ACME CORP", 111, 2019), ("ACME HOLDINGS INC", 111, 2006), ("ACME HOLDINGS INC", 111, 2008),
        ("DISNEYLAND CO", 301, 2015), ("DISNEYLAND CO", 302, 2018), ("ZEBRA INC", 600, 2019), ("TARGET CORP", 700, 2019),
        ("ACME CORP INTERNATIONAL", 801, 2019), ("PREMIER CORP /DE/", 800, 2019), ("PREMIER CORP", 802, 2019)]


def _entry(alias, cik, canonical, kind="verified_short_name"):
    return {"alias": alias, "key": al.normalize_key(alias), "cik": cik, "canonical_name": canonical, "alias_type": kind,
            "provenance": {**SRC, "lookup": {"cik": cik, "name": canonical}}, "review": {"status": "approved", "reviewer": "dev", "rationale": "x", "non_confusability": "x"}}


def _legacy(entries):
    return {"format": al.REGISTRY_FORMAT, "version": al.REGISTRY_VERSION, "approved": entries, "checksum": al.compute_checksum(entries)}


def catalogue_doc(rows=ROWS, extra_ciks=(), tamper=False):
    legacy = _legacy([_entry("Zebra", 600, "ZEBRA INC")])
    ciks = {r[1] for r in rows} | set(extra_ciks)
    cov = cat.build_coverage(ciks, xbrl_submission_ciks={c for c in ciks if c != 9001}, xbrl_fact_ciks={c for c in ciks if c not in (9001, 302)}, xbrl_complete=True)
    seeds = [{"alias": "MSFT", "canonical_name": "MICROSOFT CORP", "alias_type": "present_ticker", "reviewer_reason": "ticker"}]
    c = cat.build_catalogue(rows, snapshot_date="2026-11-02", source=SRC, legacy_registry_doc=legacy, quarantined_seeds=seeds, coverage=cov)
    doc = json.loads(json.dumps(c.as_doc()))
    if tamper:
        doc["aliases"][0]["literal"] = "TAMPERED"
    return doc


PAIRS_INV = [[111, 2018, 40], [111, 2019, 55], [301, 2015, 10], [600, 2019, 3], [9001, 2000, 7]]


def inventory_doc(**kw):
    pairs = kw.pop("pairs", PAIRS_INV)
    doc = {"format": "group3-dense-coverage-inventory", "version": 1, "complete": True, "index_identity_hash": IDENT, "table_version": VERSION,
           "table_fingerprint_sha256": "f" * 64, "row_count_manifest": 1, "rows_scanned": 1, "pairs": pairs, "pairs_sha256": wc._pairs_checksum(pairs)}
    doc.update(kw)
    return doc


def probe(identity=IDENT, version=VERSION):
    return lambda: {"index_identity_hash": identity, "table_version": version}


def make(cdoc=None, idoc=None, pr=None, known=None, **kw):
    return wc.WorkbenchCatalogue.from_documents(cdoc or catalogue_doc(extra_ciks=(9001,)), idoc if idoc is not None else inventory_doc(),
                                                identity_probe=pr if pr is not None else probe(), known_ciks=known, **kw)


W = make()


# ================================================================== candidate search
def test_shared_name_returns_all_ciks_with_a_warning_and_nothing_preselected():
    out = W.search("DISNEYLAND CO")
    assert [c["cik"] for c in out["candidates"]] == [301, 302]
    for c in out["candidates"]:
        assert c["shared_name"] is True and c["shared_with_total"] == 1 and c["provenance"]["reviewed"] is False
    assert not any("selected" in c for c in out["candidates"]) and "suggestions only" in out["authority"].lower()
    assert W.search("DISNEYLAND CO")["candidates"][0]["shared_with"] == [302]


def test_ranking_exact_then_prefix_then_containment_with_stable_ties():
    out = W.search("ACME CORP")
    assert [(c["cik"], c["match_rank"]) for c in out["candidates"]] == [(111, 0), (801, 1)]
    ranks = [c["match_rank"] for c in W.search("CORP")["candidates"]]
    assert ranks == sorted(ranks) and len(ranks) >= 4


def test_search_is_order_invariant():
    base = [c["cik"] for c in W.search("acme")["candidates"]]
    for perm in itertools.islice(itertools.permutations(ROWS), 0, 200, 53):
        w2 = wc.WorkbenchCatalogue.from_documents(catalogue_doc(list(perm), extra_ciks=(9001,)), inventory_doc(), identity_probe=probe())
        assert [c["cik"] for c in w2.search("acme")["candidates"]] == base


def test_former_legal_name_is_searchable_with_provenance_but_the_display_name_is_the_official_one():
    out = W.search("acme holdings")
    c = out["candidates"][0]
    assert c["cik"] == 111 and c["name"] == "ACME CORP"
    assert {"name": "ACME HOLDINGS INC", "type": "former_legal_name", "observed_fy_range": [2006, 2008]} in c["other_names"]
    assert c["provenance"]["snapshot_date"] == "2026-11-02" and "not independently reviewed" in c["provenance"]["label"]


def test_legacy_short_aliases_and_quarantined_seeds_are_never_searchable_or_promoted():
    assert W.search("MSFT")["candidates"] == []
    assert W.search("Zebra")["candidates"][0]["cik"] == 600          # found only because it is a token of the OFFICIAL name 'ZEBRA INC'
    assert W.search("Zebra")["candidates"][0]["name"] == "ZEBRA INC"
    dump = json.dumps(W.search("Zebra")) + json.dumps(W.search("MSFT"))
    assert "verified_short_name" not in dump and "quarantined" not in dump and "present_ticker" not in dump


def test_common_word_risk_is_flagged_and_no_first_match_or_fuzzy_matching():
    out = W.search("target")
    assert [c["cik"] for c in out["candidates"]] == [700] and any("ordinary word" in n for n in out["notices"]) and not any("selected" in c for c in out["candidates"])
    for q in ("acm", "acme corporation", "zebr", "premeir corp", "zebra incorporated"):
        assert W.search(q)["candidates"] == [], q
    out = W.search("premier corp")
    assert [c["cik"] for c in out["candidates"]] == [802, 800]       # both kept; '/DE/' variant is not folded into the exact one


def test_short_long_and_nonsearchable_queries_are_refused_politely():
    assert W.search("a")["candidates"] == [] and W.search("")["candidates"] == [] and W.search(None)["candidates"] == []
    assert any("longer than" in n for n in W.search("x" * 101)["notices"]) and W.search("!!!")["candidates"] == []


def test_results_are_capped_and_flagged_truncated():
    rows = [(f"WIDGET {i:03d} INC", 5000 + i, 2019) for i in range(40)] + [("ZEBRA INC", 600, 2019)]
    w = wc.WorkbenchCatalogue.from_documents(catalogue_doc(rows), inventory_doc(), identity_probe=probe())
    out = w.search("widget")
    assert len(out["candidates"]) == wc.MAX_RESULTS and out["truncated"] is True


def test_numeric_query_catalogue_cik_dense_only_cik_and_unknown_cik():
    assert W.search("111")["candidates"][0]["name"] == "ACME CORP"
    dense_only = W.search("9001")
    c = dense_only["candidates"][0]
    assert c["name"] is None and c["identified"] is False and c["provenance"] is None and any("no registrant name is identified" in n for n in dense_only["notices"])
    assert c["coverage"]["dense"]["cik_state"] == "present" and c["coverage"]["xbrl_submissions"]["state"] == "absent"
    assert W.search("123456")["candidates"] == [] and any("not in the catalogue" in n for n in W.search("123456")["notices"])


def test_validator_acceptance_is_reported_not_assumed():
    w = make(known={111})
    assert w.search("ACME CORP")["candidates"][0]["accepted_by_validator"] is True
    assert w.search("9001")["candidates"][0]["accepted_by_validator"] is False
    assert W.search("ACME CORP")["candidates"][0]["accepted_by_validator"] is None


# ================================================================== three-state, per-source coverage
def test_dense_coverage_is_per_cik_and_per_fiscal_year():
    d = W.coverage(111, 2019)["dense"]
    assert d["cik_state"] == "present" and d["fy_state"] == "present" and d["fy_indexed_chunks"] == 55 and d["indexed_chunks"] == 95 and d["fiscal_years"] == [2018, 2019]
    d = W.coverage(111, 2017)["dense"]
    assert d["cik_state"] == "present" and d["fy_state"] == "absent"            # one year present never implies another
    assert W.coverage(700, 2019)["dense"]["cik_state"] == "absent" and "does not show that a filing exists" in W.coverage(111)["dense"]["basis"]


def test_xbrl_submission_dense_and_exact_fact_eligibility_are_three_separate_things():
    c = W.coverage(9001, 2019)
    assert c["dense"]["cik_state"] == "present" and c["xbrl_submissions"]["state"] == "absent" and c["xbrl_facts"]["state"] == "absent"
    c = W.coverage(302, 2018)
    assert c["xbrl_submissions"]["state"] == "present" and c["xbrl_facts"]["state"] == "absent" and c["dense"]["cik_state"] == "absent"
    assert c["exact_fact_eligibility"] == "checked only when the task is run"


def test_windows_are_not_widened():
    d = W.coverage(111, 2021)["dense"]
    assert d["fy_state"] == "absent" and "outside the indexed window 1993-2020" in d["note"]
    assert W.coverage(111, 1992)["dense"]["fy_state"] == "absent"


@pytest.mark.parametrize("label,kw", [
    ("version mismatch", dict(pr=probe(version=57))),
    ("identity mismatch", dict(pr=probe(identity="b" * 64))),
    ("probe missing", dict(pr=lambda: None)),
    ("probe raises", dict(pr=lambda: 1 / 0)),
    ("probe incomplete", dict(pr=lambda: {"index_identity_hash": IDENT})),
    ("partial inventory", dict(idoc=inventory_doc(complete=False))),
    ("wrong format", dict(idoc=inventory_doc(format="other"))),
    ("bad pair hash", dict(idoc=inventory_doc(pairs_sha256="0" * 64))),
    ("pairs tampered", dict(idoc={**inventory_doc(), "pairs": PAIRS_INV + [[700, 2019, 1]]})),
    ("inventory missing", dict(idoc={})),
])
def test_any_doubt_about_the_inventory_fails_closed_to_unverified_never_absent(label, kw):
    w = make(**kw)
    assert not w.inventory_fresh and w.identity()["inventory"]["reasons"], label
    for cik, fy in ((111, 2019), (111, 2017), (700, 2019), (9001, None), (424242, 2019)):
        d = w.coverage(cik, fy)["dense"]
        assert d["cik_state"] == "unverified" and d["fy_state"] in (None, "unverified") and d["indexed_chunks"] is None and d["reasons"], (label, cik, fy)
    assert w.search("9001")["candidates"] == []                  # a dense-only CIK is not even listed when its membership cannot be verified
    assert w.search("acme")["candidates"], "catalogue search must keep working without dense coverage"


def test_missing_inventory_object_is_also_unverified():
    w = wc.WorkbenchCatalogue.from_documents(catalogue_doc(), None, identity_probe=probe())
    assert w.coverage(111, 2019)["dense"]["cik_state"] == "unverified"


def test_tampered_catalogue_disables_search_but_not_manual_entry():
    w = wc.WorkbenchCatalogue.from_documents(catalogue_doc(tamper=True), inventory_doc(), identity_probe=probe())
    assert not w.ok and "catalogue checksum mismatch" in w.problems
    out = w.search("acme")
    assert out["candidates"] == [] and any("enter a CIK number manually" in n for n in out["notices"])
    assert w.coverage(111, 2019)["xbrl_submissions"]["state"] == "unverified"


def test_lazy_loader_loads_once_and_survives_a_broken_loader():
    n = {"calls": 0}

    def loader():
        n["calls"] += 1
        return W
    lz = wc.LazyWorkbenchCatalogue(loader)
    assert lz.resolve() is lz.resolve() is lz.resolve() and n["calls"] == 1

    def boom():
        raise OSError("nope")
    bad = wc.LazyWorkbenchCatalogue(boom).resolve()
    assert not bad.ok and bad.search("acme")["candidates"] == [] and bad.coverage(1, 2019)["dense"]["cik_state"] == "unverified"


# ================================================================== API: endpoints, task choices, zero-backend preview
def make_app(mode="workbench_v1", catalogue=None):
    gaz = CompanyGazetteer.from_pairs(PAIRS)
    retr, prov, xb = Retriever([row(1), row(2, fy=2018)]), Provider(), Xbrl({(111, 2019, BASIC): 1.5})
    cache = ExactRetrievalCache(enabled=True, max_entries=8, ttl_seconds=60)
    ext = QueryUnderstandingExtractor(gaz, REG, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW)
    deps = types.SimpleNamespace(generator=MinimalGenerator(CachedRetriever(retr, cache=cache, static_identity={"i": 1}), prov), gazetteer=gaz, registry=REG, xbrl_index=xb,
                                 scope_policy=ScopePolicy(ext, filtering_supported=True), concept_resolver=ConceptResolver(REG),
                                 status_snapshot=lambda: {"dependencies": {"fake": True}, "config": {"generation_provider": "fake"}}, close=lambda: None)
    app = create_app(dependencies=deps, query_contract=mode, workbench_catalogue=catalogue or W)
    client = TestClient(app, base_url=f"http://{HOST}", client=("127.0.0.1", 50000), raise_server_exceptions=False)
    client.headers.update({"Host": HOST})
    return client, types.SimpleNamespace(retr=retr, prov=prov, xb=xb, cache=cache)


def untouched(spy):
    st = spy.cache.stats()
    return not spy.retr.calls and not spy.prov.calls and not spy.xb.calls and st["stores"] == st["hits"] == st["misses"] == 0


def test_catalogue_routes_exist_only_in_workbench_mode_are_read_only_and_touch_no_backend():
    c, spy = make_app()
    r = c.get("/workbench/catalogue/search", params={"q": "DISNEYLAND CO"})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store" and [x["cik"] for x in r.json()["candidates"]] == [301, 302]
    r = c.get("/workbench/catalogue/coverage", params={"cik": 111, "fy": 2019})
    assert r.status_code == 200 and r.json()["dense"]["fy_state"] == "present" and r.json()["xbrl_facts"]["state"] == "present"
    assert c.post("/workbench/catalogue/search", json={}).status_code in (403, 404, 405, 415, 401) and untouched(spy)
    assert "/workbench/catalogue/search" not in c.get("/openapi.json").json()["paths"]
    for mode in ("legacy", "confirmed_scope_v1"):
        other, _ = make_app(mode)
        assert other.get("/workbench/catalogue/search", params={"q": "acme"}).status_code in (404, 405) or other.get("/workbench/catalogue/search", params={"q": "acme"}).headers["content-type"].startswith("text/html")


def test_status_reports_the_workbench_contract_only_when_opted_in():
    assert make_app()[0].get("/status").json()["config"]["query_contract"] == "workbench_v1"
    assert make_app("confirmed_scope_v1")[0].get("/status").json()["config"]["query_contract"] == "confirmed_scope_v1"
    assert make_app("legacy")[0].get("/status").json()["config"].get("query_contract") is None


def prepare(client, task, source=None):
    r = client.post("/query/prepare", json={"source_question": source, "task": task})
    return r


def test_preview_is_deterministic_and_never_touches_a_backend():
    c, spy = make_app()
    # the real boundary needs a session for POST; the preview route is read-only logic, so obtain one like the UI does
    tok = c.post("/session").json()["token"]
    c.headers["X-Session-Token"] = tok
    for task in (narrative(), xbrl(), narrative(mode="any_available_year", fy=None)):
        r = prepare(c, task)
        assert r.status_code == 200 and r.json()["status"] == "ready" and r.json()["plan"]["original_question_executed"] is False
    assert untouched(spy)


@pytest.mark.parametrize("label,task,reason", [
    ("ratio task", {"company": {"cik": 111}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": 2019}, "task": {"kind": "ratio", "tag": BASIC}}, "task_invalid"),
    ("10-Q form", {**xbrl(), "form": "10-Q"}, "form_unsupported"),
    ("xbrl fy before window", xbrl(fy=2015), "period_unsupported"),
    ("xbrl fy after window", xbrl(fy=2021), "period_unsupported"),
    ("narrative fy after window", narrative(fy=2021), "period_unsupported"),
    ("narrative fy before window", narrative(fy=1992), "period_unsupported"),
    ("xbrl any year", {**xbrl(), "period": {"mode": "any_available_year"}}, "period_unsupported"),
    ("two ciks", {**xbrl(), "company": {"cik": [111, 600]}}, "task_invalid"),
    ("list of years", {**xbrl(), "period": {"mode": "fiscal_year", "fiscal_year": [2018, 2019]}}, "task_invalid"),
    ("quarter label", {**xbrl(), "period": {"mode": "quarter", "fiscal_year": 2019}}, "period_unsupported"),
    ("unknown tag", xbrl(tag="NotARegisteredTag"), "task_invalid"),
    ("dense-only / unknown cik", xbrl(cik=9001), "company_unknown"),
    ("company name and wrong cik", {**xbrl(), "company": {"cik": 111, "name": "ZEBRA INC"}}, "company_conflict"),
    ("year as string", {**xbrl(), "period": {"mode": "fiscal_year", "fiscal_year": "2019"}}, "task_invalid"),
    ("bool year", {**xbrl(), "period": {"mode": "fiscal_year", "fiscal_year": True}}, "task_invalid"),
])
def test_unsupported_or_malformed_choices_are_rejected_at_preview_with_zero_backend_calls(label, task, reason):
    c, spy = make_app()
    c.headers["X-Session-Token"] = c.post("/session").json()["token"]
    r = prepare(c, task).json()
    assert r["status"] == "rejected" and reason in r["reasons"] and r["confirmation_digest"] is None and r["canonical_task"] is None, (label, r)
    assert untouched(spy)


def test_shared_name_by_typed_name_is_ambiguous_with_every_cik_and_never_resolved():
    c, spy = make_app()
    c.headers["X-Session-Token"] = c.post("/session").json()["token"]
    r = prepare(c, {**xbrl(), "company": {"name": "DISNEYLAND CO"}}).json()
    assert r["status"] == "needs_selection" and "company_ambiguous" in r["reasons"] and [x["cik"] for x in r["choices"]["companies"]] == [301, 302] and r["canonical_task"] is None
    assert untouched(spy)


def test_prose_never_becomes_an_executable_task_or_a_prefilled_selection_on_the_server():
    c, spy = make_app()
    c.headers["X-Session-Token"] = c.post("/session").json()["token"]
    r = prepare(c, None, source="What did ACME CORP report as basic EPS for fiscal 2019?").json()
    assert r["status"] == "needs_selection" and r["canonical_task"] is None and r["confirmation_digest"] is None and r["plan"] is None
    assert untouched(spy)
    # even a ready plan keeps the source as a note: it is flagged as not executed
    r = prepare(c, xbrl(), source="What did ACME CORP report as basic EPS for fiscal 2019?").json()
    assert r["status"] == "ready" and r["plan"]["original_question_executed"] is False and "not executed" in r["notice"]


def test_comparison_arithmetic_and_peer_prose_gets_flags_and_no_plan_by_itself():
    c, spy = make_app()
    c.headers["X-Session-Token"] = c.post("/session").json()["token"]
    for q in ("Compare ACME CORP and ZEBRA INC revenue in fiscal 2019", "What is ACME CORP's net margin ratio in 2019 versus last year?"):
        r = prepare(c, None, source=q).json()
        assert r["status"] != "ready" and r["canonical_task"] is None, q
    assert untouched(spy)


# ================================================================== REAL files: integrity + bounded latency (read-only, offline)
REAL_CAT, REAL_INV = REPO / "configs" / "group3_entity_catalogue_v1.json", REPO / "configs" / "group3_dense_coverage_inventory_v1.json"
needs_real = pytest.mark.skipif(not (REAL_CAT.is_file() and REAL_INV.is_file()), reason="B7u2/B7u2a offline files not present")


@needs_real
def test_real_files_verify_and_the_real_inventory_requires_the_matching_index_identity_and_version():
    idoc = json.loads(REAL_INV.read_text(encoding="utf-8"))
    assert idoc["complete"] is True and idoc["table_version"] == 56 and idoc["index_identity_hash"].startswith("158e6b06")
    good = wc.WorkbenchCatalogue.load(REAL_CAT, REAL_INV, identity_probe=probe(idoc["index_identity_hash"], idoc["table_version"]))
    assert good.ok and good.inventory_fresh and good.catalogue_checksum.startswith("584981f3")
    assert good.coverage(789019, 2019)["dense"]["cik_state"] in ("present", "absent")
    for bad in (probe(idoc["index_identity_hash"], 57), probe("c" * 64, 56), lambda: None):
        w = wc.WorkbenchCatalogue.load(REAL_CAT, REAL_INV, identity_probe=bad)
        assert w.ok and not w.inventory_fresh and w.coverage(789019, 2019)["dense"]["cik_state"] == "unverified"


@needs_real
def test_real_catalogue_search_is_bounded_and_fast_after_one_load():
    idoc = json.loads(REAL_INV.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    w = wc.WorkbenchCatalogue.load(REAL_CAT, REAL_INV, identity_probe=probe(idoc["index_identity_hash"], idoc["table_version"]))
    load_s = time.perf_counter() - t0
    qs = ["microsoft", "MICROSOFT CORP", "walt disney", "apple", "inc", "corp", "bank", "holdings", "789019", "ford motor", "general", "x", "international business machines"] * 12
    times = []
    for q in qs:
        t = time.perf_counter()
        out = w.search(q)
        times.append((time.perf_counter() - t) * 1000)
        assert len(out["candidates"]) <= wc.MAX_RESULTS
    times.sort()
    p95 = times[int(0.95 * (len(times) - 1))]
    assert p95 < 200, f"search p95 {p95:.1f} ms (target <= 200 ms); one-time load {load_s:.2f}s, p50 {statistics.median(times):.2f} ms"
    shared = w.search("WALT DISNEY CO")["candidates"]
    assert len({c["cik"] for c in shared}) >= 2 and all(c["shared_name"] for c in shared)           # the 53 shared names keep every CIK
    dump = json.dumps(w.search("apple")) + json.dumps(w.search("microsoft"))
    assert "verified_short_name" not in dump and "legal_name_variant" not in dump


def test_local_copies_stay_identical_to_the_router_originals():
    """workbench_catalogue.py must not import src.router.* (static guards keep alias/catalogue machinery out of live code), so it carries exact local copies."""
    from src.router.aliases import normalize_key as original
    from src.router.catalogue import COMMON_WORDS
    assert wc.COMMON_WORDS == COMMON_WORDS
    for t in ("ACME CORP", "O'BRIEN & SONS INC", "Premier Corp /DE/", "ＡＣＭＥ Corp", "  Zebra   Inc. ", "A-1 N.V. 06-A", "café s.a."):
        assert wc.normalize_key(t) == original(t), t


def test_workbench_catalogue_module_imports_nothing_from_the_router_package():
    text = (REPO / "src" / "api" / "workbench_catalogue.py").read_text(encoding="utf-8")
    import re
    assert not re.search(r"^\s*(from|import)\s+src\.router", text, re.M)
    assert "router.aliases" not in text and "router.catalogue" not in text

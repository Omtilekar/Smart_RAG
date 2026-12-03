"""B7u4a Phase 3/4 - isolation and authorization audit: catalogue / coverage / suggestions are DISPLAY data and never execution authority.

Layers: (1) an exact, whole-tree reference scan (with negative tests proving the scanner can fail), (2) static authority-flow checks, (3) behavioural attacks through the real app
with the request boundary ENFORCED and fakes behind it: every invalid or unauthorised request must cost zero XBRL / dense / provider / cache calls, and a legitimate reviewed
task must still work. (4) The dense-only CIK limitation wording. Developer-authored; not independent."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from src.api import workbench_catalogue as wc
from tests.test_b7u4_workbench_contract import IDENT, PAIRS_INV, VERSION, ROWS, catalogue_doc, inventory_doc, make, make_app, probe, untouched
from tests.test_confirmed_query_api import BASIC, narrative, xbrl

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"


# ================================================================== 1. exact reference scan (+ negative tests)
def scan(root: Path, needle: str) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*.py") if needle in p.read_text(encoding="utf-8")}


def test_only_app_py_names_the_inventory_file_and_nothing_in_src_references_the_enumerator_module():
    assert scan(SRC, "dense_coverage_inventory") == {"api/app.py"}
    assert scan(SRC, "dense_metadata_coverage") == set()           # the enumerator is only ever run from scripts/ and tests/, never imported by src/


def test_the_catalogue_view_receives_paths_and_never_names_the_files_or_the_router_package():
    text = (SRC / "api" / "workbench_catalogue.py").read_text(encoding="utf-8")
    assert "group3_dense_coverage_inventory" not in text and "group3_entity_catalogue" not in text
    assert not re.search(r"^\s*(from|import)\s+src\.(router|eval|retrieval|generation|sql)\b", text, re.M)
    assert not re.search(r"^\s*(from|import)\s+(src\.api\.(query_contract|service|scope)|\.query_contract|\.service|\.scope)\b", text, re.M)


def test_the_scanner_can_fail(tmp_path):
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    assert scan(tmp_path, "dense_coverage_inventory") == set()
    (tmp_path / "sneaky.py").write_text('P = "configs/group3_dense_coverage_inventory_v1.json"\n', encoding="utf-8")
    assert scan(tmp_path, "dense_coverage_inventory") == {"sneaky.py"}


# ================================================================== 2. static authority flow
def calls(path: Path, name: str) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and ((isinstance(n.func, ast.Attribute) and n.func.attr == name) or (isinstance(n.func, ast.Name) and n.func.id == name))]


def test_an_authorized_query_is_minted_in_exactly_one_place_and_authorized_in_exactly_one_route():
    minters = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py") if calls(p, "_mint_authorized")}
    assert minters == {"api/query_contract.py"}
    assert len(calls(SRC / "api" / "app.py", "authorize")) == 1
    others = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py") if p.name != "app.py" and calls(p, "authorize") and "query_contract" not in p.name}
    assert others == set()


def test_the_catalogue_routes_never_reach_the_engine_the_plan_store_or_a_backend():
    tree = ast.parse((SRC / "api" / "app.py").read_text(encoding="utf-8"))
    handlers = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.AsyncFunctionDef, ast.FunctionDef)) and n.name in ("workbench_search", "workbench_coverage")}
    assert set(handlers) == {"workbench_search", "workbench_coverage"}
    forbidden = {"get_engine", "authorize", "prepare", "execute_authorized", "boundary", "deps", "state", "generator", "xbrl_index", "scope_policy"}
    for name, fn in handlers.items():
        used = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)}
        assert not (used & forbidden), (name, used & forbidden)


def test_the_executor_takes_only_a_minted_object_and_builds_its_filters_from_it_alone():
    src = (SRC / "api" / "service.py").read_text(encoding="utf-8")
    body = src[src.index("def execute_authorized"):]
    assert "is_authorized(authorized)" in body and 'filters = {"cik": authorized.cik}' in body
    assert "catalogue" not in body.lower() and "inventory" not in body.lower() and "coverage" not in body.lower()


# ================================================================== 3. behavioural attacks through the real app (boundary enforced)
def session(client):
    client.headers["X-Session-Token"] = client.post("/session").json()["token"]


def prep(client, task, source=None):
    return client.post("/query/prepare", json={"source_question": source, "task": task})


def run_task(client, task):
    r = prep(client, task)
    j = r.json()
    assert j["status"] == "ready", j
    return client.post("/query/execute", json={"source_question": None, "task": task, "confirmation_digest": j["confirmation_digest"]}, headers={"X-Plan-Id": r.headers["x-plan-id"]})


def forged_world():
    """A catalogue/inventory that CLAIMS CIK 9001 and 700 are present, validator-accepted and fully covered. 9001 is in no gazetteer; 700 is not either (PAIRS has no 700)."""
    pairs = PAIRS_INV + [[700, 2019, 5], [700, 2018, 5]]
    w = wc.WorkbenchCatalogue.from_documents(catalogue_doc(ROWS, extra_ciks=(9001,)), inventory_doc(pairs=pairs), identity_probe=probe(), known_ciks={9001, 700, 111})
    return w


def test_a_forged_present_and_validator_accepted_claim_does_not_authorize_an_unknown_cik():
    w = forged_world()
    assert w.coverage(9001, 2000)["dense"]["fy_state"] == "present" and w.search("9001")["candidates"][0]["accepted_by_validator"] is True   # the forged claim is really displayed...
    c, spy = make_app(catalogue=w)
    session(c)
    for cik in (9001, 700):
        for task in (xbrl(cik=cik), narrative(cik=cik)):
            r = prep(c, task).json()
            assert r["status"] == "rejected" and "company_unknown" in r["reasons"] and r["confirmation_digest"] is None and r["canonical_task"] is None, (cik, r)
            e = c.post("/query/execute", json={"source_question": None, "task": task, "confirmation_digest": "0" * 64}, headers={"X-Plan-Id": "forged"}).json()
            assert e["status"] == "rejected" and e["answer"] is None and e["citations"] == []
    assert untouched(spy)


def test_extra_fields_that_try_to_smuggle_coverage_or_authority_are_rejected_before_any_backend():
    c, spy = make_app()
    session(c)
    base = narrative()
    attacks = [{**base, "coverage": {"dense": "present"}}, {**base, "catalogue": {"cik": 111}}, {**base, "authorized": True},
               {**base, "company": {"cik": 111, "present": True}}, {**base, "period": {"mode": "fiscal_year", "fiscal_year": 2019, "dense": "present"}},
               {**base, "task": {"kind": "narrative_summary", "topics": ["x"], "filter": "cik > 0"}}]
    for t in attacks:
        r = prep(c, t).json()
        assert r["status"] == "rejected" and "task_invalid" in r["reasons"] and r["confirmation_digest"] is None, t
    assert untouched(spy)


@pytest.mark.parametrize("label,task,reason", [
    ("typed legacy short alias", {**xbrl(), "company": {"name": "Zebra"}}, "company_unknown"),
    ("typed quarantined ticker", {**xbrl(), "company": {"name": "MSFT"}}, "company_unknown"),
    ("unmatched cik", xbrl(cik=99999999), "company_unknown"),
    ("sql-looking name", {**xbrl(), "company": {"name": "ACME CORP' OR cik > 0 --"}}, "company_unknown"),
    ("filter-looking cik string", {**xbrl(), "company": {"cik": "111 OR 1=1"}}, "task_invalid"),
    ("negative cik", xbrl(cik=-1), "task_invalid"),
    ("zero cik", xbrl(cik=0), "task_invalid"),
    ("cik as float", xbrl(cik=111.0), "task_invalid"),
])
def test_alias_unmatched_and_injected_identities_never_resolve_and_cost_nothing(label, task, reason):
    c, spy = make_app()
    session(c)
    r = prep(c, task).json()
    # an unknown TYPED name answers `needs_selection` (with suggestions); a malformed field answers `rejected`. Either way nothing is executable.
    assert r["status"] in ("rejected", "needs_selection") and reason in r["reasons"] and r["confirmation_digest"] is None and r["canonical_task"] is None and r["plan"] is None, (label, r)
    assert untouched(spy)


def test_an_ambiguous_shared_name_is_never_resolved_by_search_or_by_the_validator():
    c, spy = make_app()
    session(c)
    s = c.get("/workbench/catalogue/search", params={"q": "DISNEYLAND CO"}).json()
    assert [x["cik"] for x in s["candidates"]] == [301, 302]
    r = prep(c, {**xbrl(), "company": {"name": "DISNEYLAND CO"}}).json()
    assert r["status"] == "needs_selection" and "company_ambiguous" in r["reasons"] and r["canonical_task"] is None
    assert untouched(spy)


def test_changing_form_tag_year_company_or_topics_after_preview_invalidates_the_digest_with_zero_backend_calls():
    c, spy = make_app()
    session(c)
    task = xbrl()
    r = prep(c, task)
    digest, plan = r.json()["confirmation_digest"], r.headers["x-plan-id"]
    mutated = [{**task, "form": "10-Q"}, xbrl(tag="EarningsPerShareDiluted"), xbrl(fy=2018), xbrl(cik=600), {**task, "company": {"cik": 111, "name": "ZEBRA INC"}}]
    for m in mutated:
        e = c.post("/query/execute", json={"source_question": None, "task": m, "confirmation_digest": digest}, headers={"X-Plan-Id": plan}).json()
        assert e["status"] == "rejected" and e["answer"] is None, m
    assert untouched(spy)


def test_tampered_missing_and_cross_session_plan_ids_never_reach_a_backend():
    c, spy = make_app()
    session(c)
    task = narrative()
    r = prep(c, task)
    digest, plan = r.json()["confirmation_digest"], r.headers["x-plan-id"]
    body = {"source_question": None, "task": task, "confirmation_digest": digest}
    for hdr in ({"X-Plan-Id": plan[:-1] + ("A" if plan[-1] != "A" else "B")}, {"X-Plan-Id": "x" * 32}, {}):
        e = c.post("/query/execute", json=body, headers=hdr).json()
        assert e["status"] == "rejected" and e["reason_code"] in ("plan_invalid", "plan_required") and e["answer"] is None, hdr
    assert untouched(spy)
    other, spy2 = make_app()
    session(other)
    e = other.post("/query/execute", json=body, headers={"X-Plan-Id": plan}).json()          # a plan minted in ANOTHER app/session
    assert e["reason_code"] == "plan_invalid" and untouched(spy2)


def test_coverage_endpoint_parameters_cannot_inject_or_touch_a_backend():
    c, spy = make_app()
    for params in ({"cik": "1;DROP", "fy": 2019}, {"cik": 111, "fy": "abc"}, {"cik": "1 OR 1=1"}, {"fy": 2019}, {"cik": -5, "fy": 2019}):
        r = c.get("/workbench/catalogue/coverage", params=params)
        assert r.status_code in (200, 422), params
        if r.status_code == 200:
            assert r.json()["dense"]["cik_state"] in ("present", "absent", "unverified")
    q = c.get("/workbench/catalogue/search", params={"q": "x' OR 1=1 --"})
    assert q.status_code == 200 and q.json()["candidates"] == []
    assert untouched(spy)


def test_coverage_is_display_only_neither_blocks_nor_grants_execution():
    """The inventory says CIK 111 FY2019 is `absent` (and a stale one says `unverified`); the validated task still runs, because only the validator + plan authorize.
    Conversely `present` for an unknown CIK (above) grants nothing."""
    absent = wc.WorkbenchCatalogue.from_documents(catalogue_doc(extra_ciks=(9001,)), inventory_doc(pairs=[[301, 2015, 10]]), identity_probe=probe())
    stale = wc.WorkbenchCatalogue.from_documents(catalogue_doc(extra_ciks=(9001,)), inventory_doc(), identity_probe=probe(version=57))
    for w, expect in ((absent, "absent"), (stale, "unverified")):
        assert w.coverage(111, 2019)["dense"]["fy_state"] == expect
        c, spy = make_app(catalogue=w)
        session(c)
        e = run_task(c, narrative()).json()
        assert e["status"] == "answered" and e["accepted_task"]["company"]["cik"] == 111 and [f for _q, f in spy.retr.calls] == [{"cik": 111, "fiscal_year": 2019}]


def test_a_legitimate_reviewed_task_works_and_hostile_topic_text_stays_literal_data():
    c, spy = make_app()
    session(c)
    e = run_task(c, narrative(topics=("employees' OR 1=1; DROP TABLE chunks --",))).json()
    assert e["status"] in ("answered", "rejected")
    assert [f for _q, f in spy.retr.calls] == [{"cik": 111, "fiscal_year": 2019}], "topic text never becomes a filter"
    c2, spy2 = make_app()
    session(c2)
    e2 = run_task(c2, xbrl()).json()
    assert e2["status"] == "answered" and e2["route"] == "structured_xbrl" and spy2.xb.calls == [(111, 2019, BASIC)] and not spy2.retr.calls


# ================================================================== 4. dense-only CIK: limitation wording and behaviour
def test_dense_only_cik_is_labelled_indexed_metadata_only_not_verified_not_executable_and_names_nothing():
    w = make(known={111})
    out = w.search("9001")
    n = " ".join(out["notices"])
    for phrase in ("indexed metadata only", "registrant identity not verified by this catalogue", "not currently executable", "no registrant name is identified"):
        assert phrase in n, phrase
    c = out["candidates"][0]
    assert c["name"] is None and c["identified"] is False and c["accepted_by_validator"] is False and c["provenance"] is None
    assert "filing exists" not in n


def test_the_ui_copy_for_a_nameless_cik_says_the_same_and_never_claims_a_filing_or_an_answer():
    js = (SRC / "api" / "static" / "app.js").read_text(encoding="utf-8")
    seg = js[js.index('className: "wb-nameless"'):]
    seg = seg[:seg.index("}));")]
    for phrase in ("indexed metadata only", "not verified by this catalogue", "not currently executable", "task validator has no registrant record", "do not show that a filing exists"):
        assert phrase in seg, phrase
    assert "can run" not in seg and "cannot be chosen" not in seg


def test_a_dense_only_cik_is_rejected_by_the_unchanged_validator_with_zero_backend_calls():
    w = make(known={111})
    c, spy = make_app(catalogue=w)
    session(c)
    assert w.search("9001")["candidates"][0]["coverage"]["dense"]["cik_state"] == "present"
    r = prep(c, xbrl(cik=9001)).json()
    assert r["status"] == "rejected" and r["reasons"] == ["company_unknown"] and r["confirmation_digest"] is None
    assert untouched(spy)

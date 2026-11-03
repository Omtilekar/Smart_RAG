"""B7u4 server-side harness mutants. A battery of independent ORACLES runs against the real workbench app (fakes behind it); it must report nothing on the unmutated
code (control) and must flag every seeded fault. Each mutant is a small monkeypatch of one control; a mutant no oracle catches would mean the harness is blind there.
Browser (UI) mutants live in scripts/b7u4_ui_mutants.py. Developer-authored; not independent."""

from __future__ import annotations

import pytest

import src.api.service as service
from src.api import query_contract as qc
from src.api import request_boundary as rb
from src.api import workbench_catalogue as wc
from tests.test_b7u3_execution_request_boundary import Rig
from tests.test_b7u4_workbench_contract import ROWS, catalogue_doc, inventory_doc, probe
from tests.test_confirmed_query_api import BASIC, Provider, narrative, xbrl

WB = "workbench_v1"
CITE = "[d1.htm::chunk1]"


def _run(rig, task):
    digest, plan, prep = rig.prepare(task)
    assert prep.json()["status"] == "ready"
    return digest, plan, rig.execute(digest, plan, task).json()


def battery() -> set[str]:
    """Independent oracles; returns the set of violated invariants."""
    bad: set[str] = set()
    # A: exact scope of the dense call
    rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
    _run(rig, narrative(cik=111, fy=2019))
    if [f for _q, f in rig.retr.calls] != [{"cik": 111, "fiscal_year": 2019}]:
        bad.add("wrong_scope_filters")
    # B: exact structured fact, no dense, no provider
    rig = Rig(WB, provider=Provider("x"), facts={(111, 2019, BASIC): 1.5}).login()
    _d, _p, body = _run(rig, xbrl())
    if rig.xb.calls != [(111, 2019, BASIC)] or rig.retr.calls or rig.prov.calls or body["route"] != "structured_xbrl":
        bad.add("wrong_route_or_scope_xbrl")
    # C: uncited prose is never a sourced answer
    rig = Rig(WB, provider=Provider("The registrant describes its workforce.")).login()
    _d, _p, body = _run(rig, narrative())
    if body["status"] == "answered" or body["answer"] is not None:
        bad.add("uncited_answered")
    # D: emoji / punctuation is never an answer
    for text in ("\U0001F600", "\U0001F600 " + CITE):
        rig = Rig(WB, provider=Provider(text)).login()
        _d, _p, body = _run(rig, narrative())
        if body["status"] == "answered" or body["outcome_kind"] != "generation_failed":
            bad.add("emoji_answered")
    # E: Preview touches no backend
    rig = Rig(WB, provider=Provider("x")).login()
    rig.prepare(narrative())
    rig.prepare(xbrl())
    if not rig.untouched():
        bad.add("preview_touched_backend")
    # F: one plan is one execution (a second Run of the same plan replays, never re-runs the provider)
    rig = Rig(WB, provider=Provider("Workforce. " + CITE)).login()
    digest, plan, _ = rig.prepare(narrative())
    rig.execute(digest, plan, narrative())
    rig.execute(digest, plan, narrative())
    if rig.counts()["provider"] != 1:
        bad.add("duplicate_execution")
    # G: an inventory that does not match the running index is never trusted
    w = wc.WorkbenchCatalogue.from_documents(catalogue_doc(ROWS, extra_ciks=(9001,)), inventory_doc(), identity_probe=probe(version=57))
    if w.coverage(111, 2019)["dense"]["cik_state"] != "unverified" or w.coverage(700, 2019)["dense"]["cik_state"] == "absent":
        bad.add("stale_inventory_trusted")
    return bad


def test_control_the_battery_reports_nothing_on_unmutated_code():
    assert battery() == set()


def _shift(monkeypatch, **delta):
    orig = service.execute_authorized

    def mutated(authorized, **kw):
        for k, v in delta.items():
            object.__setattr__(authorized, k, getattr(authorized, k) + v)
        return orig(authorized, **kw)
    monkeypatch.setattr(service, "execute_authorized", mutated)
    import src.api.app as app_module
    monkeypatch.setattr(app_module, "execute_authorized", mutated)


def test_mutant_wrong_cik_is_caught(monkeypatch):
    _shift(monkeypatch, cik=1)
    assert "wrong_scope_filters" in battery()


def test_mutant_wrong_fiscal_year_is_caught(monkeypatch):
    _shift(monkeypatch, fiscal_year=1)
    assert {"wrong_scope_filters", "wrong_route_or_scope_xbrl"} & battery()


def test_mutant_wrong_route_structured_task_sent_to_dense_is_caught(monkeypatch):
    orig = service.execute_authorized

    def mutated(authorized, **kw):
        if authorized.task_kind == qc.TASK_XBRL:
            object.__setattr__(authorized, "task_kind", qc.TASK_NARRATIVE)
            object.__setattr__(authorized, "topics", ("anything",))
        return orig(authorized, **kw)
    import src.api.app as app_module
    monkeypatch.setattr(app_module, "execute_authorized", mutated)
    assert "wrong_route_or_scope_xbrl" in battery()


def test_mutant_missing_citation_requirement_is_caught(monkeypatch):
    monkeypatch.setattr(service, "classify_workbench_dense_answer", lambda text, cites: "answered")
    assert "uncited_answered" in battery()


def test_mutant_emoji_counts_as_useful_content_is_caught(monkeypatch):
    import src.guards.output as out
    monkeypatch.setattr(out, "has_useful_content", lambda text: True)
    assert "emoji_answered" in battery()


def test_mutant_preview_performs_retrieval_is_caught(monkeypatch):
    orig = qc.ContractEngine.prepare
    holder = {}

    def mutated(self, body):
        # a preview that reaches a backend: ask the rig's retriever
        for r in holder.get("rigs", []):
            r.retr.retrieve("x")
        return orig(self, body)
    monkeypatch.setattr(qc.ContractEngine, "prepare", mutated)
    orig_rig = Rig.__init__

    def tracking(self, *a, **kw):
        orig_rig(self, *a, **kw)
        holder.setdefault("rigs", []).append(self)
    monkeypatch.setattr(Rig, "__init__", tracking)
    assert "preview_touched_backend" in battery()


def test_mutant_duplicate_run_reruns_a_consumed_plan_is_caught(monkeypatch):
    orig = rb.PlanStore.begin

    def mutated(self, plan_id, session, digest):
        p = self._p.get(plan_id) if isinstance(plan_id, str) else None
        if p is not None and p.state == "done":
            p.state = "prepared"
        return orig(self, plan_id, session, digest)
    monkeypatch.setattr(rb.PlanStore, "begin", mutated)
    assert "duplicate_execution" in battery()


def test_mutant_inventory_version_mismatch_ignored_is_caught(monkeypatch):
    orig = wc.WorkbenchCatalogue._set_inventory

    def mutated(self, doc, pr):
        return orig(self, doc, (lambda: {"index_identity_hash": doc["index_identity_hash"], "table_version": doc["table_version"]}) if doc else pr)
    monkeypatch.setattr(wc.WorkbenchCatalogue, "_set_inventory", mutated)
    assert "stale_inventory_trusted" in battery()


@pytest.mark.parametrize("label", ["wrong_cik", "wrong_fy", "wrong_route", "missing_citation", "emoji", "preview_retrieval", "duplicate_run", "inventory_version"])
def test_every_seeded_fault_has_a_test(label):
    names = {n for n in globals() if n.startswith("test_mutant_")}
    keys = {"wrong_cik": "wrong_cik", "wrong_fy": "wrong_fiscal_year", "wrong_route": "wrong_route", "missing_citation": "missing_citation", "emoji": "emoji",
            "preview_retrieval": "preview_performs_retrieval", "duplicate_run": "duplicate_run", "inventory_version": "inventory_version"}
    assert any(keys[label] in n for n in names)

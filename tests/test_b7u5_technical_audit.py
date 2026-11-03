"""B7u5 - audit integrity checks (cheap, offline). These do NOT re-run the audit; they verify that the FROZEN candidate identity still matches the working tree and that the evidence files the
audit produced are well-formed and satisfy the hard gates written in the manifest. Developer-authored; not independent."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "configs" / "group3_b7u5_audit_manifest.json"
TECH = REPO / "results" / "group3_b7u5_technical_validation.json"
MUT = REPO / "results" / "group3_b7u5_mutants.json"
TRACES = REPO / "results" / "group3_b7u5_browser_traces.jsonl"
LEDGER = REPO / "results" / "group3_b7u5_corrections_ledger.jsonl"


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def digest(files: dict) -> str:
    return hashlib.sha256("\n".join(f"{k}\t{v}" for k, v in sorted(files.items())).encode()).hexdigest()


def test_the_manifest_declares_itself_frozen_and_not_independent():
    m = manifest()
    assert m["protocol_version"] == "b7u5-audit-protocol-1" and "FROZEN" in m["status"] and m["independence"].startswith("NONE")
    assert m["human_track"]["status"].startswith("PREPARATION ONLY")
    assert "0/3" in m["preserved_policy"]["protected_test_budget"] and m["preserved_policy"]["session_issue_limit_per_min"] == 20


def test_the_frozen_candidate_digest_is_self_consistent():
    c = manifest()["candidate"]
    assert digest(c["files"]) == c["combined_sha256"] and c["file_count"] == len(c["files"]) == 62


def test_the_working_tree_still_matches_the_frozen_candidate():
    """If this fails the candidate changed after the manifest was frozen: scored evidence no longer describes it, and a new manifest/protocol version is required."""
    drift = [f for f, h in manifest()["candidate"]["files"].items() if hashlib.sha256((REPO / f).read_bytes()).hexdigest() != h]
    assert drift == [], drift


def test_the_matrix_and_mutant_lists_are_complete_and_unambiguous():
    m = manifest()
    assert len(m["technical_audit"]["mutants"]) == 10 and len(set(m["technical_audit"]["mutants"])) == 10
    ids = m["browser_audit"]["scenario_ids"]
    assert {"X1", "X2", "X3", "X4", "M1", "V1", "N1", "N2", "S1"} <= set(ids["workbench_v1"]) and ids["legacy"] == ["G0"] and ids["workbench_v1_stale_inventory"] == ["C3"]
    assert m["browser_audit"]["viewports"]["narrow"][0] == 390


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.mark.skipif(not TECH.exists(), reason="technical validation not produced yet")
def test_technical_validation_meets_its_hard_gates():
    d = json.loads(TECH.read_text(encoding="utf-8"))
    s = d["summary"]
    assert d["independence"].startswith("NONE")
    assert s["unauthorized_backend_calls"] == 0 and s["matrix_failed"] == [] and s["entrypoint_failed"] == [] and s["output_failed"] == [] and s["catalogue_failed"] == [], s
    rows = d["transport_and_authority_matrix"]
    assert {r["mode"] for r in rows} == {"legacy", "confirmed_scope_v1", "workbench_v1"}
    assert all(not any(r["backend_delta"].values()) for r in rows if r.get("expected_zero")), "a row marked expected-zero touched a backend"
    for r in d["real_index_and_app"]:
        assert r["pass"] in (True, None), r


@pytest.mark.skipif(not MUT.exists(), reason="mutants not produced yet")
def test_every_seeded_mutant_is_flagged_by_its_own_oracle_and_the_control_is_clean():
    d = json.loads(MUT.read_text(encoding="utf-8"))
    assert d["control_clean"] is True and d["all_caught"] is True
    assert [m["mutant"] for m in d["mutants"]] == manifest()["technical_audit"]["mutants"]
    assert all(m["caught"] for m in d["mutants"])


@pytest.mark.skipif(not TRACES.exists(), reason="browser traces not produced yet")
def test_browser_traces_are_valid_jsonl_with_measured_viewports_and_no_unmeasured_pass():
    for r in jsonl(TRACES):
        assert r["verdict"] in ("PASS", "FAIL", "ERROR", "NOT RUN")
        if r["verdict"] == "PASS":
            want, got = r["requested_viewport"][0], r["viewport_measured"]["innerWidth"]
            assert got == want, (r["id"], want, got)         # a PASS at a width that was not actually measured is not allowed


@pytest.mark.skipif(not LEDGER.exists(), reason="ledger not produced yet")
def test_corrections_ledger_is_valid_jsonl():
    rows = jsonl(LEDGER)
    assert rows and all({"seq", "kind", "title", "detail"} <= set(r) for r in rows)

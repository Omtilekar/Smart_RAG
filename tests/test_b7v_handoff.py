"""B7v - validates ONLY the new closure outputs (BOM, disposition, gate matrix, preflight record, documents). It touches no production path and rewrites nothing. Negative tests prove the
verifier can fail. Developer-authored; not independent."""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from scripts.verify_group5_5_1g_candidate import historical_b7v_snapshot

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_b7v", REPO / "scripts" / "verify_group3_b7v_handoff.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)

present = all((REPO / p).exists() for p in (V.BOM, V.DISP, V.GATES))
needs = pytest.mark.skipif(not present, reason="B7v outputs not generated yet")


@pytest.fixture(scope="module")
def historical_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("historical_b7v")
    errors = historical_b7v_snapshot(root)
    if errors and all(e.startswith(("unversioned historical evidence unavailable:", "unversioned exact worktree bytes unavailable:")) for e in errors):
        pytest.skip("B7v historical worktree bytes were excluded from Git; complete local attestation unavailable")
    assert errors == [], errors
    return root


@needs
def test_all_b7v_handoff_checks_pass(historical_root):
    res = V.run_all(historical_root)
    assert not any(res.values()), res


@needs
def test_preflight_is_valid_jsonl_with_one_object_per_line(historical_root):
    rows = V.jsonl(V.PREFLIGHT, historical_root)
    assert rows and rows[0]["record"] == "preflight" and rows[0]["staged"] == [] and rows[0]["branch"] == "main"


@needs
def test_the_frozen_b7u5_candidate_still_matches_and_the_bom_agrees(historical_root):
    assert V.check_candidate_matches_frozen_manifest(historical_root) == []
    d = V.load(V.BOM, historical_root)
    assert d["reconciliation"]["b7u5_candidate_unchanged"] is True and d["reconciliation"]["b7u5_file_count"] == 62
    assert d["effective_defaults"]["create_app.query_contract_default"] == "legacy" and d["effective_defaults"]["DEFAULT_REQUEST_BOUNDARY"] == "enforce"
    assert d["effective_defaults"]["BoundaryConfig"]["session_issue_per_min"] == 20 and d["effective_defaults"]["BoundaryConfig"]["max_body_bytes"] == 65536
    assert d["effective_defaults"]["local_server"]["default_host"] == "127.0.0.1"


@needs
def test_verdicts_follow_the_stated_logic():
    g = V.load(V.GATES)
    assert g["top_level_verdicts"] == {"local_engineering_closure": "CONDITIONAL GO", "independent_technical_and_human_product_evaluation": "NOT ESTABLISHED", "lan_public_network_release": "NO GO"}
    assert g["signed_off_by"] == []


@needs
def test_the_verifier_can_fail_on_a_tampered_bom_digest(tmp_path):
    for rel in (V.BOM,):
        (tmp_path / Path(rel).parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, tmp_path / rel)
    d = json.loads((tmp_path / V.BOM).read_text(encoding="utf-8"))
    d["bom_combined_sha256"] = "0" * 64
    (tmp_path / V.BOM).write_text(json.dumps(d), encoding="utf-8")
    assert any("digest" in e for e in V.check_bom(tmp_path))


def test_the_jsonl_reader_rejects_concatenated_objects_on_one_line(tmp_path):
    p = tmp_path / "x.jsonl"
    p.write_text('{"a": 1}{"b": 2}\n', encoding="utf-8")
    with pytest.raises(Exception):
        V.jsonl("x.jsonl", tmp_path)


def test_gate_check_rejects_a_network_go_and_a_signature(tmp_path):
    (tmp_path / "results").mkdir()
    bad = {"top_level_verdicts": {"lan_public_network_release": "GO", "independent_technical_and_human_product_evaluation": "ESTABLISHED"}, "signed_off_by": ["someone"], "gates": [{"id": "x", "verdict": "GO"}]}
    (tmp_path / V.GATES).write_text(json.dumps(bad), encoding="utf-8")
    errs = V.check_gates(tmp_path)
    assert len(errs) >= 4

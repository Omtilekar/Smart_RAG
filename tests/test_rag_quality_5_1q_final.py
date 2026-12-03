"""Task 5.1q final freeze identity and external approval boundary tests."""

from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.eval import automated_evidence as ae
from src.eval import eligible_freeze as freeze
from src.eval import heldout_registry as reg
from src.eval import retrieval_runner as runner

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "eval_datasets/rag_quality_5_1p"
REPORT = ROOT / "reports/rag_quality_freeze_5_1q_final"


def data():
    payload = json.loads((PARENT / "candidate_registry.json").read_text())
    records = json.loads((PARENT / "evidence_records.json").read_text())["records"]
    parent = json.loads((PARENT / "candidate_manifest.json").read_text())
    manifest = json.loads((REPORT / "freeze_candidate_manifest.json").read_text())
    return payload["rows"], records, parent, manifest


def inputs(rows=None, records=None):
    actual_rows, actual_records, parent, manifest = data()
    return {
        "rows": rows or actual_rows,
        "evidence_records": records or actual_records,
        "validated_ids": {row["question_id"] for row in (rows or actual_rows)},
        "parent_manifest": parent,
        "parent_manifest_file_sha256": manifest["parent_dataset"]["manifest_file_sha256"],
        "git_commit": manifest["git_commit_identity"],
        "split_identity": manifest["dataset_split_identity"],
        "retrieval_identity": manifest["retrieval_settings"],
        "index_metadata_identity": manifest["production_index_metadata_identity"],
    }


def test_exact_eligible_and_quarantine_derivation():
    rows, _, _, manifest = data()
    eligible, quarantined = freeze.derive_subsets(rows, validated_ids={row["question_id"] for row in rows})
    assert [row["question_id"] for row in eligible] == manifest["eligible_subset"]["question_ids"]
    assert [row["question_id"] for row in quarantined] == manifest["quarantined_subset"]["question_ids"]
    assert len(eligible) == 120 and len(quarantined) == 80
    assert manifest["eligible_subset"]["category_counts"] == {
        "B_narrative": 50, "C_time_filing_scope": 15, "D_identity_ambiguity": 30,
        "F_unsupported_operation": 15, "G_adversarial": 10,
    }
    assert manifest["eligible_subset"]["evidence_tier_counts"] == {"B": 50, "C": 70}


def test_manifest_canonicalization_parent_and_scoring_identity():
    _, _, parent, manifest = data()
    assert freeze.verify_freeze_manifest(manifest, **inputs()) == []
    unsigned = {key: value for key, value in manifest.items() if key != "locally_computed_digest_sha256"}
    assert manifest["locally_computed_digest_sha256"] == freeze.canonical_digest(unsigned)
    assert manifest["parent_dataset"]["manifest_locally_computed_digest_sha256"] == parent["locally_computed_digest_sha256"]
    assert manifest["scoring_specification"]["canonical_sha256"] == runner.SCORING_SPEC_SHA256
    assert runner.SCORING_SPEC_SHA256 == "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf"


@pytest.mark.parametrize("mutation", ["question", "span", "additional", "removed", "guard", "pool"])
def test_parent_dataset_tampering_rejected(mutation):
    rows, records, _, _ = data()
    changed = copy.deepcopy(rows)
    if mutation == "question":
        changed[0]["question_text"] = "modified"
    elif mutation == "span":
        narrative = next(row for row in changed if row["evidence_tier"] == "B")
        narrative["gold_evidence_spans"][0]["quoted_text"] = "modified"
    elif mutation == "additional":
        extra = copy.deepcopy(changed[-1]); extra["question_id"] = "cand-G-999"; changed.append(extra)
    elif mutation == "removed":
        changed.pop()
    elif mutation == "guard":
        guard = next(row for row in changed if row["expected_behavior"] == "GUARD_REJECTION")
        guard["expected_behavior"] = "CLARIFICATION_REQUIRED"
    else:
        changed[0]["dataset_pool"] = reg.POOL_HISTORICAL
    with pytest.raises(ValueError):
        freeze.build_freeze_manifest(**inputs(rows=changed, records=records))


def approval(manifest):
    return {
        "approval_schema_version": freeze.APPROVAL_SCHEMA_VERSION,
        "approval_provenance": "DETACHED_SIGNATURE_VERIFIED",
        "provenance_reference": "owner-controlled://synthetic-test-only",
        "owner_authorizes_retrieval_only_dev_run": True,
        "accepts_automated_only_limitations": True,
        "accepts_no_human_gold": True,
        "accepts_quarantine_exclusion": True,
        "accepts_metric_denominators": True,
        "accepts_matching_rules": True,
        "threshold_decision": "DESCRIPTIVE_ONLY_NO_QUALITY_GATE",
        "freeze_candidate_digest_sha256": manifest["locally_computed_digest_sha256"],
        "parent_registry_digest_sha256": manifest["parent_dataset"]["registry_digest_sha256"],
        "eligible_question_ids_digest_sha256": manifest["eligible_subset"]["question_ids_digest_sha256"],
        "scoring_specification_sha256": manifest["scoring_specification"]["canonical_sha256"],
        "index_identity_hash": manifest["retrieval_settings"]["index_identity_hash"],
        "dataset_classification": "CANDIDATE_HELDOUT",
        "protected_test_authorized": False,
    }


def test_external_owner_approval_boundary_and_mismatches():
    manifest = data()[3]
    record = approval(manifest)
    trusted = freeze.canonical_digest(record)
    digest = manifest["locally_computed_digest_sha256"]
    assert freeze.check_external_approval(manifest, record, trusted_freeze_digest=digest,
                                          trusted_approval_digest=trusted) == []
    cases = [
        ({**record, "freeze_candidate_digest_sha256": "0" * 64}, "freeze_candidate_digest"),
        ({**record, "scoring_specification_sha256": "0" * 64}, "scoring_specification"),
        ({**record, "index_identity_hash": "0" * 64}, "index_identity"),
        ({**record, "eligible_question_ids_digest_sha256": "0" * 64}, "eligible_question_ids"),
        ({**record, "dataset_classification": "DEV_REGRESSION"}, "dataset scope"),
        ({**record, "protected_test_authorized": True}, "protected TEST"),
    ]
    for changed, needle in cases:
        errors = freeze.check_external_approval(manifest, changed, trusted_freeze_digest=digest,
                                                trusted_approval_digest=freeze.canonical_digest(changed))
        assert needle in " ".join(errors)
    assert "no external owner approval" in " ".join(freeze.check_external_approval(
        manifest, None, trusted_freeze_digest=digest, trusted_approval_digest=None))


def test_self_approval_and_untrusted_local_record_rejected():
    manifest = data()[3]
    self_approved = {**manifest, "owner_approved": True}
    record = approval(manifest)
    errors = freeze.check_external_approval(self_approved, record,
                                            trusted_freeze_digest=self_approved["locally_computed_digest_sha256"],
                                            trusted_approval_digest=None)
    assert "self-approved" in " ".join(errors) and "not externally authenticated" in " ".join(errors)
    local_git_only = {**record, "approval_provenance": "GIT_HASH_ONLY", "provenance_reference": "abc"}
    assert "not an authenticated external source" in " ".join(freeze.check_external_approval(
        manifest, local_git_only, trusted_freeze_digest=manifest["locally_computed_digest_sha256"],
        trusted_approval_digest=freeze.canonical_digest(local_git_only)))


def hit(rank, uid, start, end):
    return SimpleNamespace(rank=rank, chunk_uid=uid, document_id="d", char_start=start, char_end=end,
                           cik=1, fiscal_year=2018, form_type="10-K", accession=None)


def passage_row(spans=None, chunks=None):
    return {"question_id": "cand-B-x", "expected_behavior": "ANSWER_NARRATIVE", "cik": 1,
            "fiscal_year": 2018, "filing_form": "10-K", "gold_document_ids": ["d"],
            "gold_evidence_spans": spans, "gold_chunk_ids": chunks}


def test_passage_duplicates_alternatives_multi_evidence_and_missing():
    spans = [
        {"document_id": "d", "char_start": 10, "char_end": 20, "evidence_group_id": "one"},
        {"document_id": "d", "char_start": 30, "char_end": 40, "evidence_group_id": "one"},
        {"document_id": "d", "char_start": 50, "char_end": 60, "evidence_group_id": "two"},
    ]
    scored = runner.score_question(passage_row(spans, ["stable"]),
                                   [hit(1, "x", 30, 40), hit(2, "x", 30, 40), hit(3, "stable", 70, 80)])
    assert scored["passage"]["gold_units"] == 3
    assert scored["passage"]["recall@5"] == pytest.approx(2 / 3)  # duplicate result does not add a gold hit
    missing = runner.score_question(passage_row(None, None), [])
    assert missing["passage"]["status"] == "UNSCORABLE"


def test_guard_denominator_isolated_and_scored_mode_stays_disabled(tmp_path):
    guard = {"question_id": "cand-G-x", "question_text": "reject", "expected_behavior": "GUARD_REJECTION"}
    report = runner.guard_report([guard], {"cand-G-x": 0}, guard_fn=lambda _: "GUARD_REJECTION")
    assert report["count"] == 1 and report["all_backend_avoided"]
    with pytest.raises(runner.RunnerError, match="positive rows"):
        runner.score_question({**guard, "gold_document_ids": None, "gold_evidence_spans": None}, [])
    dataset = runner.load_dataset(PARENT / "candidate_registry.json")
    with pytest.raises(runner.RunnerError, match="no approval record"):
        runner.run(dataset, "scored")
    with pytest.raises(runner.RunnerError, match="outside"):
        runner.safe_output_dir(tmp_path / "escape", allowed_root=tmp_path / "allowed")


def test_finalizer_has_no_generation_test_access_or_production_writes():
    source = (ROOT / "scripts/finalize_5_1q_freeze.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {node.names[0].name for node in ast.walk(tree) if isinstance(node, ast.Import)}
    imported_from = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not ({"openai", "anthropic", "ollama", "requests", "httpx", "lancedb"} & imports)
    assert "src.eval.test_access" not in imported_from and "load_test_set" not in source
    assert "read_only=True" in source and "open_database" not in source and ".retrieve(" not in source
    called_methods = {
        node.func.attr for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert not ({"delete", "merge_insert", "create_table", "overwrite"} & called_methods)

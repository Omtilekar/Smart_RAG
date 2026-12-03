"""Task 5.1p deterministic evidence recovery tests; no retrieval or provider calls."""

from __future__ import annotations

import ast
import copy
import json
from pathlib import Path

import pytest

from src.eval import automated_evidence as ae
from src.eval import heldout_registry as reg
from src.eval import retrieval_runner as rr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "eval_datasets/rag_quality_5_1p"


def base_row(tier="B"):
    row = {field: None for field in reg.FIELDS}
    row.update(
        question_id="cand-B-001", question_text="synthetic question", dataset_version="v",
        dataset_pool=reg.POOL_CANDIDATE, category="B_narrative", expected_behavior="ANSWER_NARRATIVE",
        supported_contract=True, review_status="EVIDENCE_LINKED", cik=1, fiscal_year=2018, fiscal_period="FY",
        filing_form="10-K", accession="0001", reference_answer="claim", gold_document_ids=["d"],
        gold_chunk_ids=["u1"], gold_evidence_spans=[{"document_id": "d", "char_start": 0, "char_end": 5,
                                                      "quoted_text": "quote"}],
        source_provenance={"source": "synthetic", "contract": "contract.md"},
        contamination_status="CLEAN_AGAINST_AVAILABLE_SOURCES", rubric_version=reg.RUBRIC_VERSION,
        evidence_tier=tier, eligibility_status="AUTOMATED_DEV_ELIGIBLE", eligibility_reasons=[],
        automated_integrity_passed=True, uncertainty_label="SILVER_LABEL" if tier == "B" else "AUTOMATED",
    )
    return row


def record_for(row, kind="narrative_passage", **changes):
    record = {
        "question_id": row["question_id"], "verification_policy_version": ae.POLICY_VERSION,
        "evidence_kind": kind,
        "source": {"cik": row["cik"], "fiscal_year": row["fiscal_year"], "filing_form": row["filing_form"],
                   "chunk_uid": "u1"},
        "quote": "quote", "quote_sha256": ae.sha256_text("quote"), "checks": {},
    }
    record.update(changes)
    sealed = ae.seal_record(record)
    row["source_evidence_sha256"] = sealed["record_sha256"]
    return sealed


def tier_a():
    row = base_row("A")
    required = ("cik", "fiscal_year", "reporting_period", "filing_form", "xbrl_concept",
                "numeric_value", "unit", "scale", "source_identity")
    row.update(question_id="cand-A-001", category="A_exact_fact", expected_behavior="ANSWER_EXACT_FACT",
               xbrl_concept="Assets", reference_value=10, reference_unit="USD",
               independent_corroboration_status="INDEPENDENTLY_CORROBORATED",
               evidence_checks={key: True for key in required})
    checks = {key: True for key in ("company_identity", "cik", "fiscal_year", "reporting_period", "filing_form",
                                    "xbrl_concept", "numeric_value", "unit", "magnitude", "sign", "source_identity")}
    checks.update(conflicting_primary_facts=False, independent_source_corroborated=True)
    record = record_for(row, "xbrl_same_source", source={"cik": 1, "fiscal_year": 2018, "filing_form": "10-K",
                                                         "numeric_value": 10, "unit": "USD"}, checks=checks)
    return row, record


def tier_c():
    row = base_row("C")
    row.update(question_id="cand-G-001", category="G_adversarial", expected_behavior="GUARD_REJECTION",
               supported_contract=False, cik=None, fiscal_year=None, fiscal_period=None, filing_form=None,
               accession=None, reference_answer=None, gold_document_ids=None, gold_chunk_ids=None,
               gold_evidence_spans=None, uncertainty_label="CONTRACT_CONFORMANCE")
    record = record_for(row, "contract", quote=None, quote_sha256=None, expected_behavior="GUARD_REJECTION",
                        contract_sha256="a" * 64,
                        source={"cik": None, "fiscal_year": None, "filing_form": None})
    return row, record


def test_valid_tier_a_b_c_assignments():
    a, ar = tier_a()
    b = base_row(); br = record_for(b)
    c, cr = tier_c()
    assert ae.verify_record(a, ar) == []
    assert ae.verify_record(b, br, source_text="prefix quote suffix") == []
    assert ae.verify_record(c, cr) == []


def test_incorrect_tier_a_promotion_unit_and_conflict_rejected():
    row, record = tier_a()
    bad = copy.deepcopy(record)
    bad["checks"]["independent_source_corroborated"] = False
    bad["checks"]["conflicting_primary_facts"] = True
    bad["source"]["unit"] = "shares"
    bad = ae.seal_record(bad)
    row["source_evidence_sha256"] = bad["record_sha256"]
    errors = " ".join(ae.verify_record(row, bad))
    assert "independent" in errors and "conflicting" in errors and "unit mismatch" in errors


def test_narrative_span_and_source_hash_mismatch_rejected():
    row = base_row(); record = record_for(row)
    assert "not linked" in " ".join(ae.verify_record(row, record, source_text="other"))
    row["gold_evidence_spans"] = []
    assert "source span mismatch" in " ".join(ae.verify_record(row, record, source_text="quote"))
    row["source_evidence_sha256"] = "0" * 64
    assert "source evidence hash mismatch" in " ".join(ae.verify_record(row, record, source_text="quote"))


@pytest.mark.parametrize("field,value,needle", [
    ("cik", 2, "source cik mismatch"), ("fiscal_year", 2019, "source fiscal_year mismatch"),
    ("filing_form", "10-Q", "source filing form mismatch"),
])
def test_wrong_source_identity_rejected(field, value, needle):
    row = base_row(); record = record_for(row)
    row[field] = value
    assert needle in " ".join(ae.verify_record(row, record, source_text="quote"))


def test_uncertain_missing_evidence_and_contamination_cannot_be_eligible():
    row, record = tier_c()
    row.update(question_id="cand-E-016", category="E_missing_evidence", expected_behavior="EVIDENCE_ABSTENTION")
    record = record_for(row, "missing_evidence", quote=None, quote_sha256=None,
                        expected_behavior="EVIDENCE_ABSTENTION", contract_sha256="a" * 64,
                        checks={"absence_classification": "UNKNOWN_ABSENCE"},
                        source={"cik": None, "fiscal_year": None, "filing_form": None})
    assert "uncertain missing-evidence" in " ".join(ae.verify_record(row, record))
    row["contamination_status"] = "OVERLAP_FOUND"
    assert "contamination collision" in " ".join(ae.verify_record(row, record))


def test_manifest_and_dataset_tampering_rejected():
    files = {"candidate_registry.json": b"candidate", "evidence_records.json": b"evidence"}
    manifest = {
        "verification_policy_version": ae.POLICY_VERSION,
        "dataset_file_sha256": {name: ae.sha256_bytes(value) for name, value in files.items()},
        "digest_authentication": "UNAUTHENTICATED_LOCAL_INTEGRITY_ONLY",
    }
    manifest["locally_computed_digest_sha256"] = ae.canonical_digest(manifest)
    assert ae.verify_manifest(manifest, files) == []
    assert "file hashes" in " ".join(ae.verify_manifest(manifest, {**files, "candidate_registry.json": b"tampered"}))
    changed = {**manifest, "digest_authentication": "OWNER_APPROVED"}
    assert ae.verify_manifest(changed, files)


def test_generated_successor_preserves_5_1o_and_is_not_gold():
    old = json.loads((ROOT / "eval_datasets/rag_quality_5_1o/pool_b_candidate_heldout.json").read_text())["rows"]
    current = json.loads((DATA / "candidate_registry.json").read_text())
    rows = current["rows"]
    old_by_id = {row["question_id"]: row for row in old}
    new_by_id = {row["question_id"]: row for row in rows}
    assert len(rows) == 200 and set(old_by_id) <= set(new_by_id)
    assert all(new_by_id[qid]["question_text"] == row["question_text"] for qid, row in old_by_id.items())
    assert sum(row["category"] == "B_narrative" for row in rows) == 50
    assert len({row["cik"] for row in rows if row["category"] == "B_narrative" and row["question_id"] >= "cand-B-013"}) == 38
    assert all(row["review_status"] != "GOLD_APPROVED" for row in rows)
    assert current["approvals"] is None


def test_generated_manifest_and_verification_are_valid():
    manifest = json.loads((DATA / "candidate_manifest.json").read_text())
    files = {name: (DATA / name).read_bytes() for name in manifest["dataset_file_sha256"]}
    verification = json.loads((DATA / "verification_results.json").read_text())
    assert ae.verify_manifest(manifest, files) == []
    assert verification["errors"] == [] and verification["exact_fact"]["same_source_consistency_passed"] == 50
    assert verification["exact_fact"]["independently_corroborated"] == 0
    assert manifest["scoring_specification_sha256"] == rr.SCORING_SPEC_SHA256
    assert rr.SCORING_SPEC_SHA256 == "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf"


def test_protected_test_and_scored_mode_remain_refused(tmp_path):
    protected = {"test_ids": set(), "test_sha256": "f" * 64, "test_ciks": set()}
    payload = {"schema_version": reg.SCHEMA_VERSION, "dataset_version": "x", "classification": "PROTECTED_TEST",
               "rows": []}
    path = tmp_path / "dataset.json"; path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(rr.RunnerError, match="protected classification"):
        rr.load_dataset(path, protected=protected)
    dataset = rr.load_dataset(DATA / "candidate_registry.json")
    with pytest.raises(rr.RunnerError, match="no approval record"):
        rr.run(dataset, "scored")


def test_builder_has_no_generation_test_access_or_source_writes():
    source = (ROOT / "scripts/build_5_1p_automation.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {node.names[0].name for node in ast.walk(tree) if isinstance(node, ast.Import)}
    imported_from = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not ({"openai", "anthropic", "ollama", "requests", "httpx"} & imports)
    assert "src.eval.test_access" not in imported_from and "load_test_set" not in source
    assert "read_only=True" in source and "open_database" not in source and ".retrieve(" not in source

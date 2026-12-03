"""Deterministic Task 5.1p evidence and manifest verification."""

from __future__ import annotations

import hashlib
from typing import Any, Mapping, Sequence

from src.eval import heldout_registry as reg
from src.eval import retrieval_runner as runner

POLICY_VERSION = "automated_evidence_5_1p_v1"
EXACT_SOURCE_LINKED = "SOURCE_LINKED_EXACT_NOT_TIER_A"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def canonical_digest(value: Any) -> str:
    return sha256_bytes(reg.canonical_json(value))


def seal_record(record: Mapping[str, Any]) -> dict:
    out = {k: v for k, v in record.items() if k != "record_sha256"}
    out["record_sha256"] = canonical_digest(out)
    return out


def verify_record(row: Mapping[str, Any], record: Mapping[str, Any], *, source_text: str | None = None) -> list[str]:
    """Verify candidate metadata against an independently supplied source payload."""
    errors: list[str] = []
    qid = row.get("question_id", "<missing>")

    def bad(message: str) -> None:
        errors.append(f"{qid}: {message}")

    unsigned = {k: v for k, v in record.items() if k != "record_sha256"}
    if record.get("record_sha256") != canonical_digest(unsigned):
        bad("evidence record digest mismatch")
    if row.get("source_evidence_sha256") != record.get("record_sha256"):
        bad("row source evidence hash mismatch")
    if record.get("question_id") != qid:
        bad("evidence record question_id mismatch")
    if record.get("verification_policy_version") != POLICY_VERSION:
        bad("verification policy version mismatch")

    source = record.get("source") or {}
    for field in ("cik", "fiscal_year"):
        if source.get(field) != row.get(field):
            bad(f"source {field} mismatch")
    if source.get("filing_form") != row.get("filing_form"):
        bad("source filing form mismatch")

    kind = record.get("evidence_kind")
    checks = record.get("checks") or {}
    if kind == "narrative_passage":
        if row.get("evidence_tier") != "B":
            bad("narrative passage must be Tier B")
        quote = record.get("quote") or ""
        if not quote or record.get("quote_sha256") != sha256_text(quote):
            bad("narrative quote hash mismatch")
        if source_text is None or quote not in source_text:
            bad("narrative quote is not linked to supplied source text")
        if source.get("chunk_uid") not in (row.get("gold_chunk_ids") or []):
            bad("stable narrative chunk ID mismatch")
        if not any(span.get("quoted_text") == quote for span in row.get("gold_evidence_spans") or []):
            bad("narrative source span mismatch")
    elif kind == "xbrl_same_source":
        required = ("company_identity", "cik", "fiscal_year", "reporting_period", "filing_form",
                    "xbrl_concept", "numeric_value", "unit", "magnitude", "sign", "source_identity")
        if any(checks.get(key) is not True for key in required):
            bad("exact-fact source consistency checks are incomplete")
        if checks.get("conflicting_primary_facts"):
            bad("conflicting primary XBRL facts")
        if row.get("reference_unit") != source.get("unit"):
            bad("financial unit mismatch")
        if row.get("reference_value") != source.get("numeric_value"):
            bad("financial value mismatch")
        if row.get("evidence_tier") == "A" and not checks.get("independent_source_corroborated"):
            bad("Tier A promotion lacks independent source corroboration")
        if row.get("evidence_tier") not in ("A", EXACT_SOURCE_LINKED):
            bad("exact fact has an invalid evidence classification")
    elif kind in ("contract", "missing_evidence"):
        if row.get("evidence_tier") != "C":
            bad("contract-derived evidence must be Tier C")
        if record.get("expected_behavior") != row.get("expected_behavior"):
            bad("contract expected behavior mismatch")
        if not record.get("contract_sha256"):
            bad("contract source hash missing")
        if kind == "missing_evidence" and checks.get("absence_classification") == "UNKNOWN_ABSENCE" and row.get(
                "eligibility_status") == "AUTOMATED_DEV_ELIGIBLE":
            bad("uncertain missing-evidence row cannot be eligible")
    else:
        bad(f"unknown evidence kind {kind!r}")

    if row.get("contamination_status") == "OVERLAP_FOUND" and row.get("eligibility_status") == "AUTOMATED_DEV_ELIGIBLE":
        bad("known contamination collision cannot be eligible")
    if row.get("eligibility_status") == "AUTOMATED_DEV_ELIGIBLE":
        for reason in runner.eligibility_reasons(row):
            bad(reason)
    if errors and row.get("eligibility_status") == "AUTOMATED_DEV_ELIGIBLE":
        bad("invalid automated eligibility promotion")
    return errors


def verify_dataset(rows: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]],
                   source_text_by_id: Mapping[str, str]) -> list[str]:
    errors = reg.validate_registry(rows, claim_full=True)
    by_id = {record.get("question_id"): record for record in records}
    if len(by_id) != len(records):
        errors.append("duplicate evidence-record question_id")
    if set(by_id) != {row.get("question_id") for row in rows}:
        errors.append("evidence-record and dataset question IDs differ")
    for row in rows:
        record = by_id.get(row.get("question_id"))
        if record:
            errors.extend(verify_record(row, record, source_text=source_text_by_id.get(row["question_id"])))
    return errors


def verify_manifest(manifest: Mapping[str, Any], file_bytes: Mapping[str, bytes]) -> list[str]:
    errors: list[str] = []
    if manifest.get("verification_policy_version") != POLICY_VERSION:
        errors.append("manifest verification policy version mismatch")
    expected = manifest.get("dataset_file_sha256") or {}
    actual = {name: sha256_bytes(payload) for name, payload in file_bytes.items()}
    if expected != actual:
        errors.append("manifest dataset file hashes mismatch")
    unsigned = {k: v for k, v in manifest.items() if k != "locally_computed_digest_sha256"}
    if manifest.get("locally_computed_digest_sha256") != canonical_digest(unsigned):
        errors.append("manifest local digest mismatch")
    if manifest.get("digest_authentication") != "UNAUTHENTICATED_LOCAL_INTEGRITY_ONLY":
        errors.append("manifest must not claim external authentication")
    return errors

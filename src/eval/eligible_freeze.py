"""Deterministic eligible-subset freeze identity and external approval checks."""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

from src.eval import automated_evidence as ae
from src.eval import heldout_registry as reg
from src.eval import retrieval_runner as runner

MANIFEST_SCHEMA_VERSION = "eligible_subset_freeze_5_1q_v1"
APPROVAL_SCHEMA_VERSION = "eligible_subset_owner_approval_v1"
EXPECTED_ELIGIBLE = 120
EXPECTED_QUARANTINED = 80
TRUSTED_PROVENANCE = {"DETACHED_SIGNATURE_VERIFIED", "AUTHENTICATED_GIT_OBJECT_VERIFIED"}


def canonical_digest(value: Any) -> str:
    return ae.canonical_digest(value)


def question_content_hash(row: Mapping[str, Any]) -> str:
    return canonical_digest({
        "question_id": row["question_id"],
        "question_text": row["question_text"],
        "category": row["category"],
        "expected_behavior": row["expected_behavior"],
        "dataset_pool": row["dataset_pool"],
    })


def quarantine_entry(row: Mapping[str, Any]) -> dict:
    return {
        "question_id": row["question_id"],
        "category": row["category"],
        "evidence_tier": row.get("evidence_tier"),
        "uncertainty_label": row.get("uncertainty_label"),
        "reasons": sorted(row.get("eligibility_reasons") or []),
        "source_evidence_sha256": row.get("source_evidence_sha256"),
    }


def derive_subsets(rows: Sequence[Mapping[str, Any]], *, validated_ids: set[str]) -> tuple[list[dict], list[dict]]:
    errors = reg.validate_registry(rows, claim_full=True)
    if errors:
        raise ValueError(f"parent registry invalid: {errors[0]}")
    eligible, quarantined = [], []
    for row in rows:
        qid = row["question_id"]
        if qid not in validated_ids:
            raise ValueError(f"{qid}: source evidence was not independently revalidated")
        if row["dataset_pool"] != reg.POOL_CANDIDATE:
            raise ValueError(f"{qid}: unauthorized dataset pool")
        if row["review_status"] == "GOLD_APPROVED":
            raise ValueError(f"{qid}: automated subset must not impersonate human gold")
        status = row.get("eligibility_status")
        if status == "AUTOMATED_DEV_ELIGIBLE":
            reasons = runner.eligibility_reasons(row)
            if reasons:
                raise ValueError(f"{qid}: invalid eligible state: {reasons[0]}")
            if "UNKNOWN" in str(row.get("uncertainty_label", "")).upper():
                raise ValueError(f"{qid}: unresolved critical uncertainty")
            eligible.append(dict(row))
        elif status == "QUARANTINED":
            if not row.get("eligibility_reasons"):
                raise ValueError(f"{qid}: quarantine reason missing")
            quarantined.append(dict(row))
        else:
            raise ValueError(f"{qid}: unknown eligibility state {status!r}")
    eligible.sort(key=lambda row: row["question_id"])
    quarantined.sort(key=lambda row: row["question_id"])
    if len(eligible) != EXPECTED_ELIGIBLE or len(quarantined) != EXPECTED_QUARANTINED:
        raise ValueError(f"derived subset count mismatch: eligible={len(eligible)}, quarantined={len(quarantined)}")
    return eligible, quarantined


def build_freeze_manifest(*, rows: Sequence[Mapping[str, Any]], evidence_records: Sequence[Mapping[str, Any]],
                          validated_ids: set[str], parent_manifest: Mapping[str, Any],
                          parent_manifest_file_sha256: str, git_commit: str,
                          split_identity: Mapping[str, Any], retrieval_identity: Mapping[str, Any],
                          index_metadata_identity: Mapping[str, Any]) -> dict:
    actual_parent_digest = reg.registry_digest(rows)
    if actual_parent_digest != parent_manifest.get("dataset_registry_digest_sha256"):
        raise ValueError("parent registry digest mismatch")
    eligible, quarantined = derive_subsets(rows, validated_ids=validated_ids)
    records = {record["question_id"]: record for record in evidence_records}
    if set(records) != {row["question_id"] for row in rows}:
        raise ValueError("parent evidence-record ID set mismatch")

    eligible_ids = [row["question_id"] for row in eligible]
    quarantine = [quarantine_entry(row) for row in quarantined]
    category_counts = dict(sorted(Counter(row["category"] for row in eligible).items()))
    tier_counts = dict(sorted(Counter(row["evidence_tier"] for row in eligible).items()))
    behavior_counts = dict(sorted(Counter(row["expected_behavior"] for row in eligible).items()))
    manifest = {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "freeze_status": "LOCAL_CANDIDATE_UNAUTHENTICATED_OWNER_APPROVAL_REQUIRED",
        "dataset_description": "A limited automated silver/contract evaluation sample.",
        "parent_dataset": {
            "dataset_version": parent_manifest["dataset_version"],
            "manifest_version": parent_manifest["manifest_version"],
            "manifest_locally_computed_digest_sha256": parent_manifest["locally_computed_digest_sha256"],
            "manifest_file_sha256": parent_manifest_file_sha256,
            "registry_digest_sha256": actual_parent_digest,
            "row_count": len(rows),
        },
        "eligible_subset": {
            "count": len(eligible),
            "question_ids": eligible_ids,
            "question_ids_digest_sha256": canonical_digest(eligible_ids),
            "question_content_sha256": {row["question_id"]: question_content_hash(row) for row in eligible},
            "source_evidence_sha256": {row["question_id"]: row["source_evidence_sha256"] for row in eligible},
            "evidence_tier_by_id": {row["question_id"]: row["evidence_tier"] for row in eligible},
            "category_counts": category_counts,
            "evidence_tier_counts": tier_counts,
            "expected_behavior_counts": behavior_counts,
            "source_identity_summary": {
                "narrative_chunk_bound_rows": sum(row["evidence_tier"] == "B" for row in eligible),
                "contract_bound_rows": sum(row["evidence_tier"] == "C" for row in eligible),
                "source_evidence_set_digest_sha256": canonical_digest(
                    {row["question_id"]: records[row["question_id"]]["record_sha256"] for row in eligible}),
            },
        },
        "quarantined_subset": {
            "count": len(quarantined),
            "question_ids": [row["question_id"] for row in quarantined],
            "audit_digest_sha256": canonical_digest(quarantine),
        },
        "eligibility_policy": {
            "version": ae.POLICY_VERSION,
            "derivation": "registry state plus independently revalidated evidence records; never a hardcoded ID allowlist",
        },
        "dataset_split_identity": dict(split_identity),
        "scoring_specification": {
            "version": runner.SCORING_SPEC["version"],
            "canonical_sha256": runner.SCORING_SPEC_SHA256,
            "approval_status": "PENDING",
        },
        "retrieval_settings": dict(retrieval_identity),
        "production_index_metadata_identity": dict(index_metadata_identity),
        "git_commit_identity": git_commit,
        "threshold_status": "PROPOSED_VALUES_PENDING_OWNER_APPROVAL; Recall@5 and latency unset",
        "coverage_limitations": [
            "narrative questions concentrate on employee-count topics",
            "December fiscal-year-end sampling bias",
            "missing indexed chunks and source passage selection bias",
            "production chunks lack accession and section metadata",
            "CIK/year filtering saturates filing-level ranking diagnostics",
            "zero independently corroborated exact-fact references",
            "protected TEST text overlap remains unknown",
        ],
        "approval_boundary": {
            "schema_version": APPROVAL_SCHEMA_VERSION,
            "status": "NO_EXTERNAL_APPROVAL_SUPPLIED",
            "local_manifest_or_digest_is_not_authority": True,
        },
        "recompute_commands": [
            ".venv\\Scripts\\python.exe scripts\\finalize_5_1q_freeze.py",
            ".venv\\Scripts\\python.exe scripts\\finalize_5_1q_freeze.py --verify-only reports\\rag_quality_freeze_5_1q_final\\freeze_candidate_manifest.json",
        ],
    }
    manifest["locally_computed_digest_sha256"] = canonical_digest(manifest)
    return manifest


def verify_freeze_manifest(manifest: Mapping[str, Any], **build_inputs: Any) -> list[str]:
    try:
        expected = build_freeze_manifest(**build_inputs)
    except (KeyError, TypeError, ValueError) as exc:
        return [str(exc)]
    return [] if dict(manifest) == expected else ["freeze manifest differs from deterministic recomputation"]


def check_external_approval(manifest: Mapping[str, Any], approval: Mapping[str, Any] | None, *,
                            trusted_freeze_digest: str | None,
                            trusted_approval_digest: str | None) -> list[str]:
    errors: list[str] = []
    local_digest = manifest.get("locally_computed_digest_sha256")
    if any(key in manifest for key in ("owner_approved", "approved", "approval_token")):
        errors.append("self-approved candidate manifest is forbidden")
    if trusted_freeze_digest is None or trusted_freeze_digest != local_digest:
        errors.append("freeze digest is not supplied by an external trust boundary")
    if not approval:
        return errors + ["no external owner approval record"]
    if approval.get("approval_schema_version") != APPROVAL_SCHEMA_VERSION:
        errors.append("approval schema version mismatch")
    if trusted_approval_digest is None or canonical_digest(approval) != trusted_approval_digest:
        errors.append("owner approval record is not externally authenticated")
    if approval.get("approval_provenance") not in TRUSTED_PROVENANCE or not approval.get("provenance_reference"):
        errors.append("approval provenance is not an authenticated external source")
    if approval.get("owner_authorizes_retrieval_only_dev_run") is not True:
        errors.append("owner did not authorize the retrieval-only DEV run")
    for field in ("accepts_automated_only_limitations", "accepts_no_human_gold",
                  "accepts_quarantine_exclusion", "accepts_metric_denominators", "accepts_matching_rules"):
        if approval.get(field) is not True:
            errors.append(f"owner decision missing: {field}")
    if approval.get("threshold_decision") not in ("ACCEPT_PROPOSED", "DESCRIPTIVE_ONLY_NO_QUALITY_GATE"):
        errors.append("owner threshold decision missing or invalid")
    expected = {
        "freeze_candidate_digest_sha256": local_digest,
        "parent_registry_digest_sha256": manifest.get("parent_dataset", {}).get("registry_digest_sha256"),
        "eligible_question_ids_digest_sha256": manifest.get("eligible_subset", {}).get("question_ids_digest_sha256"),
        "scoring_specification_sha256": manifest.get("scoring_specification", {}).get("canonical_sha256"),
        "index_identity_hash": manifest.get("retrieval_settings", {}).get("index_identity_hash"),
    }
    for field, value in expected.items():
        if approval.get(field) != value:
            errors.append(f"approval {field} mismatch")
    if approval.get("dataset_classification") != "CANDIDATE_HELDOUT" or approval.get("protected_test_authorized") is not False:
        errors.append("approval dataset scope is invalid or references protected TEST")
    return errors

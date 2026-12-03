"""Finalize and independently recompute the Task 5.1q eligible-subset identity.

Reads immutable dataset, evidence, contract, index metadata, split metadata,
chunk Parquet, and XBRL (read-only). Never retrieves, generates, opens TEST,
or writes outside the new report directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

from scripts.build_5_1p_automation import (  # noqa: E402
    CHUNK_ROOT, CONTRACT_PATH, XBRL_PATH, contract_record, exact_record,
)
from src.eval import automated_evidence as ae  # noqa: E402
from src.eval import eligible_freeze as freeze  # noqa: E402
from src.eval import heldout_registry as reg  # noqa: E402
from src.eval import retrieval_runner as runner  # noqa: E402

PARENT = ROOT / "eval_datasets/rag_quality_5_1p"
OUTPUT = ROOT / "reports/rag_quality_freeze_5_1q_final"
EXPECTED_PARENT_DIGEST = "e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376"
EXPECTED_SCORING_DIGEST = "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_text(path: Path, text: str) -> None:
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def actual_narrative_sources(records: list[dict]) -> dict[str, dict]:
    narrative = [record for record in records if record["evidence_kind"] == "narrative_passage"]
    manifest = pq.read_table(CHUNK_ROOT / "document_manifest.parquet").to_pylist()
    shard_by_doc = {row["document_id"]: row["shard_id"] for row in manifest if row["status"] == "CHUNKED"}
    wanted_by_shard: dict[str, set[str]] = defaultdict(set)
    for record in narrative:
        source = record["source"]
        shard = shard_by_doc.get(source["document_id"])
        if not shard:
            raise ValueError(f"{record['question_id']}: source document missing from chunk manifest")
        wanted_by_shard[shard].add(source["chunk_uid"])
    actual: dict[str, dict] = {}
    columns = ["chunk_uid", "chunk_local_id", "document_id", "cik", "form_type", "fiscal_year", "section_title", "text"]
    for shard, chunk_ids in wanted_by_shard.items():
        path = CHUNK_ROOT / "shards" / f"{shard}.parquet"
        for row in pq.read_table(path, columns=columns, filters=[("chunk_uid", "in", sorted(chunk_ids))]).to_pylist():
            actual[row["chunk_uid"]] = row
    return actual


def revalidate_parent() -> tuple[list[dict], list[dict], dict, set[str]]:
    manifest_path = PARENT / "candidate_manifest.json"
    parent_manifest = load_json(manifest_path)
    if parent_manifest.get("locally_computed_digest_sha256") != EXPECTED_PARENT_DIGEST:
        raise ValueError("reported Task 5.1p manifest digest mismatch")
    file_bytes = {name: (PARENT / name).read_bytes() for name in parent_manifest["dataset_file_sha256"]}
    manifest_errors = ae.verify_manifest(parent_manifest, file_bytes)
    if manifest_errors:
        raise ValueError(manifest_errors[0])
    payload = load_json(PARENT / "candidate_registry.json")
    rows = payload["rows"]
    records = load_json(PARENT / "evidence_records.json")["records"]
    verification = load_json(PARENT / "verification_results.json")
    if payload.get("classification") != "CANDIDATE_HELDOUT" or payload.get("approvals") is not None:
        raise ValueError("parent classification or approvals field is invalid")
    if verification.get("errors") or verification.get("scoring_specification_sha256") != EXPECTED_SCORING_DIGEST:
        raise ValueError("parent automated verification or scoring identity mismatch")
    if reg.registry_digest(rows) != parent_manifest.get("dataset_registry_digest_sha256"):
        raise ValueError("parent registry does not match its manifest")
    if any(row.get("review_status") == "GOLD_APPROVED" for row in rows):
        raise ValueError("parent dataset contains a human-gold claim")

    by_id = {record["question_id"]: record for record in records}
    if len(by_id) != len(records) or set(by_id) != {row["question_id"] for row in rows}:
        raise ValueError("parent evidence-record identity mismatch")
    chunks = actual_narrative_sources(records)
    source_texts: dict[str, str] = {}
    errors: list[str] = []
    validated: set[str] = set()
    document_stems = {Path(value).stem for value in
                      pq.read_table(CHUNK_ROOT / "document_manifest.parquet", columns=["document_id"])["document_id"].to_pylist()}
    con = duckdb.connect(str(XBRL_PATH), read_only=True)
    try:
        contract_sha256 = ae.sha256_bytes(CONTRACT_PATH.read_bytes())
        for row in rows:
            qid, record = row["question_id"], by_id[row["question_id"]]
            if record["evidence_kind"] == "narrative_passage":
                source = record["source"]
                actual = chunks.get(source["chunk_uid"])
                if not actual:
                    errors.append(f"{qid}: source chunk missing")
                    continue
                comparable = {
                    "chunk_uid": actual["chunk_uid"], "chunk_local_id": actual["chunk_local_id"],
                    "document_id": actual["document_id"], "cik": actual["cik"], "filing_form": actual["form_type"],
                    "fiscal_year": actual["fiscal_year"], "section_title": actual["section_title"],
                    "chunk_text_sha256": ae.sha256_text(actual["text"]),
                }
                if any(source.get(key) != value for key, value in comparable.items()):
                    errors.append(f"{qid}: immutable chunk metadata/hash mismatch")
                    continue
                source_texts[qid] = actual["text"]
                row_errors = ae.verify_record(row, record, source_text=actual["text"])
            else:
                reconstructed = (exact_record(con, row) if record["evidence_kind"] == "xbrl_same_source" else
                                 contract_record(row, contract_sha256, document_stems, con))
                sealed = ae.seal_record(reconstructed)
                if sealed != record:
                    errors.append(f"{qid}: evidence differs from read-only source recomputation")
                    continue
                row_errors = ae.verify_record(row, record)
            if row_errors:
                errors.extend(row_errors)
            else:
                validated.add(qid)
    finally:
        con.close()
    errors.extend(ae.verify_dataset(rows, records, source_texts))
    if errors:
        raise ValueError(errors[0])
    if len(validated) != 200:
        raise ValueError(f"only {len(validated)} of 200 evidence records independently revalidated")
    return rows, records, parent_manifest, validated


def build_inputs() -> tuple[dict, list[dict], list[dict]]:
    if runner.SCORING_SPEC_SHA256 != EXPECTED_SCORING_DIGEST:
        raise ValueError("Task 5.1q scoring specification identity changed")
    rows, records, parent_manifest, validated = revalidate_parent()
    split_path = ROOT / "results/phase_2_4_split_manifest.json"
    split = load_json(split_path)
    config_path = ROOT / "configs/phase_4_4_full_corpus_vector_index.json"
    summary_path = ROOT / "results/phase_4_4_full_corpus_vector_index_summary.json"
    config, summary = load_json(config_path), load_json(summary_path)
    if config["index_identity_hash"] != summary["index_identity_hash"]:
        raise ValueError("production index config/summary identity mismatch")
    inputs = {
        "rows": rows,
        "evidence_records": records,
        "validated_ids": validated,
        "parent_manifest": parent_manifest,
        "parent_manifest_file_sha256": sha256_file(PARENT / "candidate_manifest.json"),
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "split_identity": {
            "classification": "CANDIDATE_HELDOUT",
            "dataset_pool": reg.POOL_CANDIDATE,
            "eligible_subset_name": "AUTOMATED_DEV_ELIGIBLE",
            "protected_split_manifest_sha256": sha256_file(split_path),
            "protected_test_sha256_from_manifest_only": split["header"]["test_sha256"],
            "protected_test_content_opened": False,
        },
        "retrieval_identity": runner.retrieval_identity(ROOT),
        "index_metadata_identity": {
            "index_identity_hash": config["index_identity_hash"],
            "config_file_sha256": sha256_file(config_path),
            "summary_file_sha256": sha256_file(summary_path),
            "vector_count": summary["vector_count"],
            "access_mode": "configuration and summary read-only; production index not opened",
            "unavailable_metadata": ["accession", "period_end", "filed_date", "section_title"],
        },
    }
    return inputs, rows, records


def eligible_markdown(manifest: dict) -> str:
    subset = manifest["eligible_subset"]
    groups: dict[str, list[str]] = defaultdict(list)
    for qid in subset["question_ids"]:
        groups[qid.split("-")[1]].append(qid)
    names = {"B": "Narrative evidence", "C": "Time and filing scope", "D": "Identity ambiguity",
             "F": "Unsupported operations", "G": "Adversarial"}
    blocks = [
        "# Eligible automated DEV subset",
        "",
        f"Exact derived set: **{subset['count']} rows**. Question-ID digest: `{subset['question_ids_digest_sha256']}`.",
        "",
        f"Category counts: `{json.dumps(subset['category_counts'], sort_keys=True)}`.",
        f"Evidence tiers: `{json.dumps(subset['evidence_tier_counts'], sort_keys=True)}`.",
        f"Expected behaviors: `{json.dumps(subset['expected_behavior_counts'], sort_keys=True)}`.",
        "",
        "Every ID below was derived from verified registry state and independently revalidated source evidence; no allowlist was hardcoded.",
    ]
    for letter in ("B", "C", "D", "F", "G"):
        ids = groups.get(letter, [])
        blocks += ["", f"## {names[letter]} ({len(ids)})", "", ", ".join(f"`{qid}`" for qid in ids)]
    blocks += ["", "All Tier B rows remain automated silver labels. All Tier C rows are contract conformance, not SEC factual ground truth."]
    return "\n".join(blocks)


def quarantine_markdown(rows: list[dict], manifest: dict) -> str:
    quarantined = [row for row in rows if row["eligibility_status"] == "QUARANTINED"]
    reason_sets = Counter(tuple(sorted(row["eligibility_reasons"])) for row in quarantined)
    blocks = [
        "# Quarantine audit",
        "",
        f"Exact excluded set: **{len(quarantined)} rows**. Audit digest: `{manifest['quarantined_subset']['audit_digest_sha256']}`.",
        "",
        "Reasons may overlap. Combination counts:",
    ]
    for reasons, count in sorted(reason_sets.items()):
        blocks.append(f"- {count}: {'; '.join(reasons)}")
    blocks += ["", "Every quarantined row remains in the 200-row parent inventory and is excluded from all eligible denominators.", ""]
    for row in quarantined:
        provenance = json.dumps(row.get("source_provenance"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if row["category"] == "A_exact_fact":
            remediation = "obtain independent filing-document corroboration"
        elif "UNKNOWN" in row.get("uncertainty_label", ""):
            remediation = "resolve filing-text absence with an independent deterministic source"
        else:
            remediation = "replace or explicitly accept the known historical template collision"
        blocks += [
            f"## `{row['question_id']}`",
            f"- Category/tier: `{row['category']}` / `{row.get('evidence_tier')}`",
            f"- Reasons: {'; '.join(row['eligibility_reasons'])}",
            f"- Uncertainty: `{row.get('uncertainty_label')}`",
            f"- Source provenance: `{provenance}`",
            f"- Remediation: {remediation}",
            "- Future diagnostics: permitted only as separately labelled non-scored diagnostics; never in the eligible denominator.",
            "",
        ]
    return "\n".join(blocks)


def main() -> int:
    parser = argparse.ArgumentParser(description="Finalize or independently verify the 120-row eligible freeze candidate.")
    parser.add_argument("--verify-only", type=Path)
    args = parser.parse_args()
    inputs, rows, _ = build_inputs()
    manifest = freeze.build_freeze_manifest(**inputs)
    if args.verify_only:
        supplied = load_json(args.verify_only)
        errors = freeze.verify_freeze_manifest(supplied, **inputs)
        if errors:
            raise SystemExit(f"REFUSED: {errors[0]}")
        print(json.dumps({"verified": True, "freeze_candidate_digest": manifest["locally_computed_digest_sha256"]}, indent=2))
        return 0
    if OUTPUT.exists():
        raise SystemExit(f"REFUSED: output already exists: {OUTPUT}")
    OUTPUT.mkdir(parents=True)
    write_text(OUTPUT / "freeze_candidate_manifest.json", json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False))
    write_text(OUTPUT / "eligible_subset.md", eligible_markdown(manifest))
    write_text(OUTPUT / "quarantine_audit.md", quarantine_markdown(rows, manifest))
    print(json.dumps({
        "eligible": manifest["eligible_subset"]["count"],
        "quarantined": manifest["quarantined_subset"]["count"],
        "freeze_candidate_digest": manifest["locally_computed_digest_sha256"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

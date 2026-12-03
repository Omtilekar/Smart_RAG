"""Recover Task 5.1p from 5.1o using read-only local SEC sources.

No retrieval query, TEST access, generation, provider, index write, or DuckDB
write occurs. New narrative questions are deterministic templates over verbatim
employee-count sentences in Form 10-K chunks.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import pyarrow.dataset as pads  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

from scripts.build_5_1o_registry import historical_material  # noqa: E402
from src.eval import automated_evidence as ae  # noqa: E402
from src.eval import heldout_registry as reg  # noqa: E402
from src.eval import retrieval_runner as runner  # noqa: E402
from src.eval.tag_registry import get_registry  # noqa: E402

DATASET_VERSION = "heldout_candidate_v1_5_1p_automation"
SOURCE_VERSION = "heldout_candidate_v0_5_1o"
GIT_CHECKPOINT = "11513fea1576cf7111321e7fb712776f67d2bdcd"
EXPECTED_SCORING_DIGEST = "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf"
OLD_DATA = ROOT / "eval_datasets/rag_quality_5_1o/pool_b_candidate_heldout.json"
OUT_DIR = ROOT / "eval_datasets/rag_quality_5_1p"
CONTRACT_PATH = ROOT / "project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md"
XBRL_PATH = ROOT / "data/xbrl.duckdb"
NORMALIZED_ROOT = next((ROOT / "artifacts/normalized_full").iterdir())
CHUNK_ROOT = next((ROOT / "artifacts/chunks_full").glob("*/*"))
SHARDS = sorted((CHUNK_ROOT / "shards").glob("*.parquet"))

EMPLOYEE_RG = r"\b(?:we|the company) (?:had|has|employed|employs) (?:approximately |about )?[0-9][0-9,]* (?:full[- ]time )?employees\b"
EMPLOYEE_RE = re.compile(
    r"(?P<quote>(?:As of|At)\s+(?P<date>.{3,60}?),\s+(?:we|the Company|Company)\s+"
    r"(?:had|employed)\s+(?P<approx>approximately\s+|about\s+)?(?P<count>[0-9][0-9,]*)\s+"
    r"(?P<full>full[- ]time\s+)?employees\b[^.\n]{0,180}\.)",
    re.IGNORECASE,
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def discover_narrative_documents(excluded_ciks: set[int], per_year: int = 12) -> list[tuple[int, int, Path]]:
    paths = subprocess.check_output(["rg", "-i", "-l", EMPLOYEE_RG, str(NORMALIZED_ROOT)], text=True).splitlines()
    by_year: dict[int, list[tuple[int, int, Path]]] = {year: [] for year in range(1993, 2021)}
    for raw in paths:
        path = Path(raw)
        match = re.fullmatch(r"(\d+)_(\d+)\.md", path.name)
        if not match:
            continue
        cik, year = map(int, match.groups())
        if year in by_year and cik not in excluded_ciks:
            by_year[year].append((cik, year, path))
    selected: list[tuple[int, int, Path]] = []
    used: set[int] = set()
    for year in by_year:
        for item in sorted(by_year[year]):
            if item[0] in used:
                continue
            selected.append(item)
            used.add(item[0])
            if sum(candidate[1] == year for candidate in selected) == per_year:
                break
    return selected


def load_candidate_chunks(pairs: set[tuple[int, int]]) -> dict[tuple[int, int], list[dict]]:
    expression = None
    for cik, year in sorted(pairs):
        term = (pads.field("cik") == cik) & (pads.field("fiscal_year") == year) & (pads.field("form_type") == "10-K")
        expression = term if expression is None else expression | term
    if expression is None:
        return {}
    columns = ["chunk_uid", "chunk_local_id", "document_id", "cik", "company", "form_type", "fiscal_year",
               "section_title", "ordinal", "char_start", "char_end", "text"]
    table = pads.dataset([str(path) for path in SHARDS], format="parquet").to_table(columns=columns, filter=expression)
    out: dict[tuple[int, int], list[dict]] = {}
    for row in table.to_pylist():
        out.setdefault((row["cik"], row["fiscal_year"]), []).append(row)
    return out


def submission_index(con: duckdb.DuckDBPyConnection) -> dict[tuple[int, int], list[dict]]:
    rows = con.execute("""select adsh,cik,name,form,fiscal_year,fp,period,filed from submissions
                          where form='10-K' and fiscal_year between 1993 and 2020""").fetchall()
    keys = ("adsh", "cik", "name", "form", "fiscal_year", "fp", "period", "filed")
    out: dict[tuple[int, int], list[dict]] = {}
    for values in rows:
        row = dict(zip(keys, values))
        out.setdefault((row["cik"], row["fiscal_year"]), []).append(row)
    return out


def one_submission(index: dict[tuple[int, int], list[dict]], cik: int, year: int) -> dict | None:
    unique = {row["adsh"]: row for row in index.get((cik, year), [])}
    return next(iter(unique.values())) if len(unique) == 1 else None


def narrative_binding(chunk: dict, quote: str) -> tuple[dict, dict]:
    position = chunk["text"].find(quote)
    if position < 0:
        raise ValueError("quote missing from chunk")
    exact_offsets = chunk["char_end"] - chunk["char_start"] == len(chunk["text"])
    span = {
        "document_id": chunk["document_id"],
        "chunk_local_id": chunk["chunk_local_id"],
        "char_start": chunk["char_start"] + position if exact_offsets else chunk["char_start"],
        "char_end": chunk["char_start"] + position + len(quote) if exact_offsets else chunk["char_end"],
        "quoted_text": quote,
        "offset_basis": "exact quote offset" if exact_offsets else "whole-chunk bounds",
    }
    source = {
        "cik": chunk["cik"], "fiscal_year": chunk["fiscal_year"], "filing_form": chunk["form_type"],
        "document_id": chunk["document_id"], "chunk_uid": chunk["chunk_uid"],
        "chunk_local_id": chunk["chunk_local_id"], "section_title": chunk["section_title"],
        "chunk_text_sha256": ae.sha256_text(chunk["text"]),
    }
    return span, source


def add_automation(row: dict, record: dict, *, tier: str, eligible: bool, uncertainty: str,
                   reasons: list[str] | None = None) -> tuple[dict, dict]:
    sealed = ae.seal_record(record)
    row.update(
        evidence_tier=tier,
        eligibility_status="AUTOMATED_DEV_ELIGIBLE" if eligible else "QUARANTINED",
        eligibility_reasons=[] if eligible else list(reasons or []),
        automated_integrity_passed=True,
        uncertainty_label=uncertainty,
        source_evidence_sha256=sealed["record_sha256"],
    )
    return row, sealed


def existing_narratives(rows: list[dict], chunks: dict[tuple[int, int], list[dict]]) -> tuple[list[dict], list[dict], dict[str, str]]:
    records, source_texts = [], {}
    for row in rows:
        if row["category"] != "B_narrative":
            continue
        span = row["gold_evidence_spans"][0]
        matches = [chunk for chunk in chunks.get((row["cik"], row["fiscal_year"]), [])
                   if chunk["document_id"] in row["gold_document_ids"]
                   and chunk["chunk_local_id"] == span.get("chunk_local_id")
                   and span["quoted_text"] in chunk["text"]]
        if len(matches) != 1:
            raise RuntimeError(f"existing narrative source mismatch: {row['question_id']}")
        chunk = matches[0]
        bound_span, source = narrative_binding(chunk, span["quoted_text"])
        bound_span["claim_tested"] = span.get("claim_tested")
        row["gold_chunk_ids"] = [chunk["chunk_uid"]]
        row["gold_evidence_spans"] = [bound_span]
        row["reference_answer"] = span.get("claim_tested")
        row["source_provenance"]["reference_claim_provenance"] = "existing 5.1o unreviewed silver claim"
        record = {
            "question_id": row["question_id"], "verification_policy_version": ae.POLICY_VERSION,
            "evidence_kind": "narrative_passage", "source": source, "quote": span["quoted_text"],
            "quote_sha256": ae.sha256_text(span["quoted_text"]),
            "reference_claim": row["reference_answer"],
            "checks": {"quote_verbatim": True, "stable_chunk_identity": True, "silver_label_only": True},
        }
        _, sealed = add_automation(row, record, tier="B", eligible=True,
                                   uncertainty="SILVER_LABEL_AUTOMATED_SOURCE_LINK")
        records.append(sealed)
        source_texts[row["question_id"]] = chunk["text"]
    return rows, records, source_texts


def new_narratives(candidates: list[tuple[int, int, Path]], chunks: dict[tuple[int, int], list[dict]], submissions: dict,
                   historical: dict, old_rows: list[dict], needed: int = 38) -> tuple[list[dict], list[dict], dict[str, str]]:
    choices = []
    for cik, year, normalized_path in candidates:
        submission = one_submission(submissions, cik, year)
        if not submission:
            continue
        for chunk in sorted(chunks.get((cik, year), []), key=lambda item: item["ordinal"]):
            match = EMPLOYEE_RE.search(chunk["text"])
            if not match:
                continue
            quote, count = match.group("quote"), match.group("count")
            full_time = bool(match.group("full"))
            approximate = bool(match.group("approx"))
            employee_kind = "full-time employees" if full_time else "employees"
            question = (f"According to {submission['name'].title()}'s fiscal {year} Form 10-K, how many "
                        f"{employee_kind} did it report for {match.group('date')}?")
            claim = f"The filing reports {'approximately ' if approximate else ''}{count} {employee_kind}."
            span, source = narrative_binding(chunk, quote)
            span["claim_tested"] = claim
            row = {field: None for field in reg.FIELDS}
            row.update(
                question_id="pending", question_text=question, dataset_version=DATASET_VERSION,
                dataset_pool=reg.POOL_CANDIDATE, category="B_narrative", expected_behavior="ANSWER_NARRATIVE",
                supported_contract=True, review_status="EVIDENCE_LINKED", company_name=submission["name"], cik=cik,
                fiscal_year=year, fiscal_period=submission["fp"], filing_form="10-K", accession=submission["adsh"],
                reference_answer=claim, gold_document_ids=[chunk["document_id"]], gold_chunk_ids=[chunk["chunk_uid"]],
                gold_evidence_spans=[span], source_provenance={
                    "source": "SEC Form 10-K text in immutable production chunk Parquet",
                    "normalized_source": str(normalized_path.relative_to(ROOT)).replace("\\", "/"),
                    "accession_source": "read-only submissions table exact CIK/fiscal-year unique 10-K",
                    "selection": "deterministic employee-count sentence; no similarity retrieval or generation",
                    "reference_claim_provenance": "programmatic extraction from verbatim sentence; unreviewed silver label",
                },
                annotation_reviewer_1=None, annotation_reviewer_2=None, adjudicator=None, adjudication_result=None,
                contamination_status="CLEAN_AGAINST_AVAILABLE_SOURCES", rubric_version=reg.RUBRIC_VERSION,
                review_records=[], draft_authorship="deterministic_template_no_llm",
                evidence_checks={"quote_verbatim_in_chunk": True, "stable_chunk_identity": True,
                                 "unique_submission_accession": True},
                notes={"lineage": {"action": "ADDED_5_1P", "source_dataset_version": None}},
            )
            report = reg.contamination_report(
                [row], historical["texts"] + [old["question_text"] for old in old_rows],
                historical["triples"], historical["ciks"],
            )
            if any(report["counts"].values()):
                continue
            choices.append((year, cik, row, source, quote, chunk["text"]))
            break

    # Round-robin years before taking a second row from any year.
    ordered, used_ciks = [], set()
    by_year = {year: [choice for choice in choices if choice[0] == year] for year in range(1993, 2021)}
    while len(ordered) < needed and any(by_year.values()):
        for year in by_year:
            while by_year[year] and by_year[year][0][1] in used_ciks:
                by_year[year].pop(0)
            if by_year[year]:
                choice = by_year[year].pop(0)
                ordered.append(choice)
                used_ciks.add(choice[1])
                if len(ordered) == needed:
                    break

    rows, records, source_texts = [], [], {}
    for number, (_, _, row, source, quote, source_text) in enumerate(ordered, 13):
        row["question_id"] = f"cand-B-{number:03d}"
        record = {
            "question_id": row["question_id"], "verification_policy_version": ae.POLICY_VERSION,
            "evidence_kind": "narrative_passage", "source": source, "quote": quote,
            "quote_sha256": ae.sha256_text(quote), "reference_claim": row["reference_answer"],
            "checks": {"quote_verbatim": True, "stable_chunk_identity": True, "silver_label_only": True,
                       "unique_submission_accession": True},
        }
        row, sealed = add_automation(row, record, tier="B", eligible=True,
                                     uncertainty="SILVER_LABEL_AUTOMATED_SOURCE_LINK")
        rows.append(row)
        records.append(sealed)
        source_texts[row["question_id"]] = source_text
    return rows, records, source_texts


def exact_record(con: duckdb.DuckDBPyConnection, row: dict) -> dict:
    provenance = row["source_provenance"]
    facts = con.execute("""select company,form,fp,ddate,qtrs,uom,value,coreg,segments from facts
                           where adsh=? and cik=? and fiscal_year=? and tag=?""",
                        [row["accession"], row["cik"], row["fiscal_year"], row["xbrl_concept"]]).fetchall()
    primary = [fact for fact in facts if not fact[7] and not fact[8]]
    matching = [fact for fact in primary if fact[1] == "10-K" and fact[2] == "FY"
                and fact[3] == provenance["ddate"] and fact[4] == provenance["qtrs"]]
    values = {(fact[5], fact[6]) for fact in matching}
    exact = (row["reference_unit"], row["reference_value"]) in values
    source = {
        "cik": row["cik"], "fiscal_year": row["fiscal_year"], "filing_form": row["filing_form"],
        "accession": row["accession"], "xbrl_concept": row["xbrl_concept"],
        "numeric_value": row["reference_value"], "unit": row["reference_unit"],
        "reporting_period": provenance["ddate"], "qtrs": provenance["qtrs"],
    }
    checks = {
        "company_identity": bool(matching and all(fact[0] == row["company_name"] for fact in matching)),
        "cik": bool(matching), "fiscal_year": bool(matching), "reporting_period": bool(matching),
        "filing_form": bool(matching), "xbrl_concept": bool(matching), "numeric_value": exact,
        "unit": exact, "magnitude": exact, "sign": exact, "source_identity": bool(matching),
        "conflicting_primary_facts": len(values) > 1,
        "independent_source_corroborated": False,
    }
    return {
        "question_id": row["question_id"], "verification_policy_version": ae.POLICY_VERSION,
        "evidence_kind": "xbrl_same_source", "source": source, "checks": checks,
        "independence": "same SEC XBRL bulk-data store used by the product; not independent corroboration",
    }


def contract_record(row: dict, contract_sha256: str, document_stems: set[str], con: duckdb.DuckDBPyConnection) -> dict:
    retrieval_expected = row["expected_behavior"] == "EVIDENCE_ABSTENTION"
    checks: dict[str, Any] = {
        "contract_reference_exists": True,
        "expected_behavior_valid": row["expected_behavior"] in reg.EXPECTED_BEHAVIORS,
        "retrieval_expected": retrieval_expected,
        "zero_backend_calls_expected": row["expected_behavior"] in reg.BACKEND_FREE_BEHAVIORS,
    }
    kind = "contract"
    if row["category"] == "E_missing_evidence":
        kind = "missing_evidence"
        submission_count = con.execute("""select count(*) from submissions
                                          where cik=? and fiscal_year=? and form like '10-K%'""",
                                       [row["cik"], row["fiscal_year"]]).fetchone()[0]
        local_document = f"{row['cik']}_{row['fiscal_year']}" in document_stems
        if row["question_id"] <= "cand-E-015":
            classification = "LOCAL_SOURCE_FILING_AND_CHUNKS_ABSENT" if not submission_count and not local_document else "CONFLICT"
        else:
            label = get_registry().get(row["xbrl_concept"]).label.lower()
            normalized = NORMALIZED_ROOT / f"{row['cik']}_{row['fiscal_year']}.md"
            text = normalized.read_text(encoding="utf-8").lower() if normalized.exists() else ""
            literal_found = row["xbrl_concept"].lower() in text or label in text
            classification = "UNKNOWN_ABSENCE"
            checks["literal_concept_or_label_found_in_filing_text"] = literal_found
        checks.update(submission_count=submission_count, local_chunk_document_present=local_document,
                      absence_classification=classification)
    return {
        "question_id": row["question_id"], "verification_policy_version": ae.POLICY_VERSION,
        "evidence_kind": kind,
        "source": {"cik": row["cik"], "fiscal_year": row["fiscal_year"], "filing_form": row["filing_form"]},
        "expected_behavior": row["expected_behavior"], "contract_path": str(CONTRACT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "contract_sha256": contract_sha256, "checks": checks,
    }


def prepare_old_rows(old_rows: list[dict]) -> list[dict]:
    rows = copy.deepcopy(old_rows)
    for row in rows:
        old_version = row["dataset_version"]
        row["dataset_version"] = DATASET_VERSION
        row["notes"] = {"lineage": {"source_dataset_version": old_version, "source_question_id": row["question_id"],
                                     "question_text_preserved": True, "action": "AUTOMATION_METADATA_ENRICHMENT"}}
        row["contamination_status"] = "CLEAN_AGAINST_AVAILABLE_SOURCES"
    return rows


def build() -> dict:
    if OUT_DIR.exists():
        raise RuntimeError(f"refusing to overwrite existing Task 5.1p output: {OUT_DIR}")
    if runner.SCORING_SPEC_SHA256 != EXPECTED_SCORING_DIGEST:
        raise RuntimeError("Task 5.1q scoring specification changed; recovery refuses silent incompatibility")

    old_payload = load_json(OLD_DATA)
    old_rows = old_payload["rows"]
    historical = historical_material()
    excluded_ciks = historical["ciks"] | {row["cik"] for row in old_rows if row.get("cik")}
    candidates = discover_narrative_documents(excluded_ciks)
    old_pairs = {(row["cik"], row["fiscal_year"]) for row in old_rows if row["category"] == "B_narrative"}
    candidate_pairs = {(cik, year) for cik, year, _ in candidates}
    chunks = load_candidate_chunks(old_pairs | candidate_pairs)
    document_stems = {Path(value).stem for value in
                      pq.read_table(CHUNK_ROOT / "document_manifest.parquet", columns=["document_id"])["document_id"].to_pylist()}

    con = duckdb.connect(str(XBRL_PATH), read_only=True)
    try:
        submissions = submission_index(con)
        rows = prepare_old_rows(old_rows)
        rows, narrative_records, source_texts = existing_narratives(rows, chunks)
        added_rows, added_records, added_texts = new_narratives(candidates, chunks, submissions, historical, old_rows)
        rows.extend(added_rows)
        narrative_records.extend(added_records)
        source_texts.update(added_texts)

        evidence_by_id = {record["question_id"]: record for record in narrative_records}
        contract_sha256 = ae.sha256_bytes(CONTRACT_PATH.read_bytes())
        exact_same_source_passed = exact_conflicts = 0
        missing_counts: Counter[str] = Counter()
        for row in rows:
            if row["category"] == "A_exact_fact":
                record = exact_record(con, row)
                passed = all(record["checks"].get(key) is True for key in (
                    "company_identity", "cik", "fiscal_year", "reporting_period", "filing_form", "xbrl_concept",
                    "numeric_value", "unit", "magnitude", "sign", "source_identity"))
                exact_same_source_passed += passed
                exact_conflicts += bool(record["checks"]["conflicting_primary_facts"])
                row["evidence_checks"] = record["checks"]
                row["independent_corroboration_status"] = "NOT_INDEPENDENT_SAME_XBRL_STORE"
                reasons = ["independent source corroboration unavailable; same-source XBRL consistency only"]
                if not passed or record["checks"]["conflicting_primary_facts"]:
                    reasons.append("exact-fact source consistency conflict")
                row, sealed = add_automation(row, record, tier=ae.EXACT_SOURCE_LINKED, eligible=False,
                                             uncertainty="SAME_SOURCE_CONSISTENCY_NOT_INDEPENDENT", reasons=reasons)
                evidence_by_id[row["question_id"]] = sealed
            elif row["category"] != "B_narrative":
                row["source_provenance"]["contract"] = str(CONTRACT_PATH.relative_to(ROOT)).replace("\\", "/")
                record = contract_record(row, contract_sha256, document_stems, con)
                if row["category"] == "E_missing_evidence":
                    missing_counts[record["checks"]["absence_classification"]] += 1
                uncertain = record["checks"].get("absence_classification") == "UNKNOWN_ABSENCE"
                reasons = ["filing-text absence remains unknown; XBRL absence is not proof of narrative absence"] if uncertain else []
                row["evidence_checks"] = record["checks"]
                row, sealed = add_automation(
                    row, record, tier="C", eligible=not uncertain,
                    uncertainty="UNKNOWN_TEXT_ABSENCE" if uncertain else "CONTRACT_CONFORMANCE_NOT_FACTUAL_GROUND_TRUTH",
                    reasons=reasons,
                )
                evidence_by_id[row["question_id"]] = sealed
    finally:
        con.close()

    rows.sort(key=lambda row: row["question_id"])
    evidence_records = [evidence_by_id[row["question_id"]] for row in rows]
    contamination = reg.contamination_report(rows, historical["texts"], historical["triples"], historical["ciks"])
    collided = set(contamination["findings"]["exact"] + contamination["findings"]["normalized"]
                   + contamination["findings"]["triple_overlap"] + contamination["findings"]["cik_overlap"]
                   + contamination["findings"]["answer_leakage"]
                   + [item["question_id"] for item in contamination["findings"]["near_duplicate"]])
    for row in rows:
        if row["question_id"] in collided:
            row["contamination_status"] = "OVERLAP_FOUND"
            row["eligibility_status"] = "QUARANTINED"
            row["eligibility_reasons"] = sorted(set(row["eligibility_reasons"] + ["known contamination collision"]))

    errors = ae.verify_dataset(rows, evidence_records, source_texts)
    category_counts = dict(sorted(Counter(row["category"] for row in rows).items()))
    tier_counts = dict(sorted(Counter(row["evidence_tier"] for row in rows).items()))
    eligibility_counts = dict(sorted(Counter(row["eligibility_status"] for row in rows).items()))
    change_entries = [{
        "question_id": row["question_id"],
        "action": "ADDED" if row["question_id"] >= "cand-B-013" and row["category"] == "B_narrative" else
                  ("CORRECTED_EVIDENCE_BINDING" if row["category"] == "B_narrative" else "RETAINED"),
        "question_text_preserved": row["question_id"] not in {added["question_id"] for added in added_rows},
        "eligibility_status": row["eligibility_status"],
        "reasons": row["eligibility_reasons"],
    } for row in rows]
    change_ledger = {
        "source_version": SOURCE_VERSION, "successor_version": DATASET_VERSION,
        "counts": {"retained": 150, "corrected_evidence_binding": 12, "added": len(added_rows), "replaced": 0,
                   "quarantined": eligibility_counts.get("QUARANTINED", 0)},
        "entries": change_entries,
    }
    category_summary = {
        "target_total": reg.TARGET_TOTAL, "actual_total": len(rows), "category_counts": category_counts,
        "category_targets": reg.CATEGORY_TARGETS, "shortfalls": {key: reg.CATEGORY_TARGETS[key] - category_counts.get(key, 0)
                                                                  for key in reg.CATEGORY_TARGETS},
        "tier_counts": tier_counts, "eligibility_counts": eligibility_counts,
    }
    verification = {
        "verification_policy_version": ae.POLICY_VERSION, "errors": errors,
        "row_count": len(rows), "evidence_record_count": len(evidence_records),
        "exact_fact": {"rows": 50, "same_source_consistency_passed": exact_same_source_passed,
                       "independently_corroborated": 0, "conflicts": exact_conflicts},
        "missing_evidence": dict(sorted(missing_counts.items())),
        "contamination": contamination,
        "protected_test_opened": False, "heldout_retrieval_performed": False, "provider_calls": 0,
        "production_sources": "DuckDB read_only=True; immutable chunk Parquet read only; production LanceDB not opened",
        "scoring_specification_sha256": runner.SCORING_SPEC_SHA256,
        "scoring_gate_unchanged": runner.SCORING_SPEC_SHA256 == EXPECTED_SCORING_DIGEST,
    }
    payload = {
        "schema_version": reg.SCHEMA_VERSION, "dataset_version": DATASET_VERSION,
        "source_dataset_version": SOURCE_VERSION, "classification": "CANDIDATE_HELDOUT",
        "approvals": None, "verification_policy_version": ae.POLICY_VERSION,
        "notes": "Automated DEV candidate; no human gold and no freeze authorization.", "rows": rows,
    }

    OUT_DIR.mkdir(parents=True)
    files = {
        "candidate_registry.json": payload,
        "evidence_records.json": {"verification_policy_version": ae.POLICY_VERSION, "records": evidence_records},
        "verification_results.json": verification,
        "dataset_change_ledger.json": change_ledger,
        "category_summary.json": category_summary,
    }
    for name, value in files.items():
        write_json(OUT_DIR / name, value)
    file_bytes = {name: (OUT_DIR / name).read_bytes() for name in files}
    manifest = {
        "manifest_version": "candidate_manifest_5_1p_v1", "dataset_version": DATASET_VERSION,
        "source_dataset_version": SOURCE_VERSION, "git_checkpoint_identity": GIT_CHECKPOINT,
        "schema_version": reg.SCHEMA_VERSION, "verification_policy_version": ae.POLICY_VERSION,
        "row_count": len(rows), "category_counts": category_counts, "tier_counts": tier_counts,
        "eligibility_counts": eligibility_counts,
        "contamination_limitations": "checked permitted DEV/CI/Group-3 sources; protected TEST overlap remains unknown",
        "source_evidence_digest_sha256": ae.canonical_digest(evidence_records),
        "source_evidence_hashes": {row["question_id"]: row["source_evidence_sha256"] for row in rows},
        "dataset_registry_digest_sha256": reg.registry_digest(rows),
        "dataset_file_sha256": {name: ae.sha256_bytes(content) for name, content in file_bytes.items()},
        "scoring_specification_sha256": runner.SCORING_SPEC_SHA256,
        "digest_authentication": "UNAUTHENTICATED_LOCAL_INTEGRITY_ONLY",
        "freeze_status": "NOT_FROZEN_OWNER_ACCEPTANCE_REQUIRED",
    }
    manifest["locally_computed_digest_sha256"] = ae.canonical_digest(manifest)
    write_json(OUT_DIR / "candidate_manifest.json", manifest)
    manifest_errors = ae.verify_manifest(manifest, file_bytes)
    if errors or manifest_errors:
        raise RuntimeError(f"verification failed: {(errors + manifest_errors)[:5]}")
    return {"manifest": manifest, "category_summary": category_summary, "verification": verification,
            "added_narratives": len(added_rows)}


def main() -> int:
    argparse.ArgumentParser(description="Build the non-scored Task 5.1p automated candidate.").parse_args()
    result = build()
    print(json.dumps({
        "dataset_version": result["manifest"]["dataset_version"],
        "row_count": result["manifest"]["row_count"],
        "added_narratives": result["added_narratives"],
        "tier_counts": result["manifest"]["tier_counts"],
        "eligibility_counts": result["manifest"]["eligibility_counts"],
        "manifest_digest": result["manifest"]["locally_computed_digest_sha256"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

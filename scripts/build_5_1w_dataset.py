"""Task 5.1w - build the REVISED DEV dataset (heldout_candidate_v2_5_1w) from the frozen 5.1p registry.

The frozen 5.1p registry, the 5.1q freeze and every 5.1v output are only READ (hash-verified).
Every change is applied from the explicit CHANGES table below and written to label_change_ledger.json
with old/new values, the reason and the verification performed:
  * each quoted span must occur verbatim at its offsets in the normalized filing body;
  * each span must lie inside exactly one chunk of the production index slice (from the read-only probe
    inventory, reports/rag_quality_retrieval_ablation_5_1w/slice_inventory.json), whose chunk_uid is attached.
Deterministic; refuses to overwrite an existing output directory.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chunk.fixed_window import parse_normalized_document
from src.eval.heldout_registry import registry_digest
from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS

PARENT = ROOT / "eval_datasets/rag_quality_5_1p/candidate_registry.json"
PARENT_SHA256 = "df5f10d16f300f063c04a22b372ca3660b9f622d0cd0127ebfbb52f4d0dd9454"
PARENT_REGISTRY_DIGEST = "791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe"
INVENTORY = ROOT / "reports/rag_quality_retrieval_ablation_5_1w/slice_inventory.json"
NORM = ROOT / "artifacts/normalized_full/754d9c898772c3326bfac21d7c508b37fd3dec6cb57320d081e024b0d653197f"
OUT = ROOT / "eval_datasets/rag_quality_5_1w"
DATASET_VERSION = "heldout_candidate_v2_5_1w_label_revision"
SOURCE = "project_plan/GROUP5_5_1V_DEV_BASELINE_FAILURE_DIAGNOSIS.md"

# (quote, occurrence index if the quote is not unique, label) - located by exact search in the filing body.
CHANGES = {
    "cand-B-023": {
        "kind": "REPLACE_WRONG_SPAN",
        "reason": "The question asks for the total headcount; the frozen span is an MD&A sentence about 23 research-and-development "
                  "employees (a subset). Item 1 'Employees' states the total: 31 full-time and two part-time persons.",
        "spans": [("As at December 31, 2019, we employed 31 full-time persons and two part-time persons in research and drug "
                   "development and administration activities.", 0, "item_1_employees")],
        "reference_answer": "The filing reports 31 full-time persons and two part-time persons (33 in total) at December 31, 2019.",
    },
    "cand-B-043": {
        "kind": "ADD_EQUIVALENT_EVIDENCE",
        "reason": "The headcount sentence appears three times (Item 1 overview, Item 7, notes); only the Item 7 copy was labeled, and its "
                  "quote was truncated at the decimal of '45.2 million'. All three copies become alternatives of one evidence group; "
                  "the Item 7 span is narrowed to the complete headcount clause.",
        "spans": [("As of December 31, 2017, we had approximately 51,300 employees", 0, "item_7_original_clause"),
                  ("As of December 31, 2017, we have approximately 51,300 employees", 0, "item_1_overview"),
                  ("As of December 31, 2017, Pilgrim’s had approximately 51,300 employees", 0, "notes")],
    },
    "cand-B-017": {
        "kind": "ADD_EQUIVALENT_EVIDENCE",
        "reason": "The same approximately-7,000 headcount is also stated twice in Item 1 (overview and 'Employees'); only the notes copy "
                  "was labeled.",
        "spans": [("As of March 30, 2019, the Company had approximately 7,000 employees.", 0, "notes_original"),
                  ("We have more than 65 years of homebuilding experience, approximately 7,000 employees and 36 manufacturing facilities",
                   0, "item_1_overview"),
                  ("We have approximately 7,000 employees.", 0, "item_1_employees")],
    },
    "cand-B-004": {
        "kind": "ADD_EQUIVALENT_EVIDENCE",
        "reason": "The labeled sentence occurs twice in MD&A (consolidated discussion and the IAN segment discussion); the second copy "
                  "was unlabeled.",
        "spans": [("net revenue during the first nine months ended September 30, 2019 from Acxiom, which we acquired on October 1, 2018", 0,
                   "md&a_consolidated_original"),
                  ("net revenue during the first nine months ended September 30, 2019 from Acxiom, which we acquired on October 1, 2018", 1,
                   "md&a_ian_segment")],
    },
}
UNRESOLVED = {
    "cand-F-014": "Labeled GUARD_REJECTION under rule 'unsupported tag'. The product contract (GROUP5_HYBRID_PRODUCT_CONTRACT.md s1) makes a "
                  "bounded narrative task (one CIK, explicit FY) executable, and the question can be read as narrative; it does not say "
                  "whether a numeric question for a non-enabled tag must be refused or may run as narrative retrieval. Owner decision.",
    "cand-F-015": "Same as cand-F-014 (rule 'unsupported tag'; a bank's R&D spend may also be a false premise for answer-stage abstention).",
}
PROPOSED_NOT_APPLIED = {
    "cand-B-041": "Item 1 overview also states 'The Company has approximately 3,990 employees' (no as-of date). Not in the diagnosis's "
                  "requested set; recorded for owner review. It was not retrieved in 5.1v, so it does not affect any recorded score.",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def body(document_id: str) -> str:
    text = (NORM / document_id.replace(".htm", ".md")).read_text(encoding="utf-8")
    return parse_normalized_document(text, FULL_CORPUS_FRONTMATTER_KEYS)[1]


def locate(text: str, quote: str, occurrence: int) -> int:
    starts, i = [], text.find(quote)
    while i != -1:
        starts.append(i)
        i = text.find(quote, i + 1)
    if len(starts) <= occurrence:
        raise SystemExit(f"quote not found (occurrence {occurrence}): {quote[:60]!r}")
    return starts[occurrence]


def containing_chunk(inventory: list, document_id: str, s: int, e: int) -> dict:
    """The one chunk containing the span; for a span that crosses a chunk boundary, the chunk holding the strict
    majority of it (the same chunk the >=50% span-overlap rule already credits), marked `boundary_crossing`."""
    hits = [c for c in inventory if c["document_id"] == document_id and c["char_start"] <= s and e <= c["char_end"]]
    if len(hits) == 1:
        return {**hits[0], "boundary_crossing": False}
    if hits:
        raise SystemExit(f"span {document_id}[{s}:{e}] lies in {len(hits)} chunks")
    overl = [(min(c["char_end"], e) - max(c["char_start"], s), c) for c in inventory if c["document_id"] == document_id]
    overl = sorted((o for o in overl if o[0] > 0), key=lambda o: -o[0])
    if not overl or overl[0][0] * 2 <= (e - s):
        raise SystemExit(f"span {document_id}[{s}:{e}] has no chunk holding a majority of it")
    return {**overl[0][1], "boundary_crossing": True, "crossing_overlap_chars": overl[0][0], "span_chars": e - s}


def main() -> int:
    if OUT.exists():
        raise SystemExit(f"{OUT} already exists; refusing to overwrite a versioned dataset")
    if sha256(PARENT) != PARENT_SHA256:
        raise SystemExit("frozen 5.1p registry hash mismatch")
    parent = json.loads(PARENT.read_text(encoding="utf-8"))
    if registry_digest(parent["rows"]) != PARENT_REGISTRY_DIGEST:
        raise SystemExit("frozen 5.1p registry digest mismatch")
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    rows = copy.deepcopy(parent["rows"])
    ledger = []
    for row in rows:
        qid = row["question_id"]
        if row["expected_behavior"] != "ANSWER_NARRATIVE" or row["eligibility_status"] != "AUTOMATED_DEV_ELIGIBLE":
            continue
        inv = inventory[f"{row['cik']}_{row['fiscal_year']}"]
        doc = row["gold_document_ids"][0]
        text = body(doc)
        old = {"gold_evidence_spans": copy.deepcopy(row["gold_evidence_spans"]), "gold_chunk_ids": list(row["gold_chunk_ids"]),
               "reference_answer": row.get("reference_answer")}
        change = CHANGES.get(qid)
        if change is None:
            # schema enrichment only: attach the containing chunk to the unchanged span and name its evidence group
            for span in row["gold_evidence_spans"]:
                if text[span["char_start"]:span["char_end"]] != span["quoted_text"]:
                    raise SystemExit(f"{qid}: frozen quote not verbatim at its offsets")
                chunk = containing_chunk(inv, span["document_id"], span["char_start"], span["char_end"])
                if chunk["chunk_uid"] not in row["gold_chunk_ids"]:
                    raise SystemExit(f"{qid}: frozen gold chunk does not contain the frozen span")
                span["chunk_uid"], span["evidence_group_id"] = chunk["chunk_uid"], "g1"
            ledger.append({"question_id": qid, "kind": "SCHEMA_ENRICHMENT_NO_LABEL_CHANGE",
                           "detail": "attached chunk_uid and evidence_group_id 'g1' to the unchanged span (needed by v2 rules)"})
            continue
        claim = row["gold_evidence_spans"][0]["claim_tested"]
        new_spans, verification = [], []
        for quote, occ, label in change["spans"]:
            s = locate(text, quote, occ)
            e = s + len(quote)
            chunk = containing_chunk(inv, doc, s, e)
            new_spans.append({"char_start": s, "char_end": e, "chunk_local_id": chunk["chunk_local_id"], "chunk_uid": chunk["chunk_uid"],
                              "claim_tested": claim, "document_id": doc, "evidence_group_id": "g1", "evidence_label": label,
                              "offset_basis": "exact quote offset", "quoted_text": quote})
            verification.append({"label": label, "quote_verbatim_at_offsets": text[s:e] == quote, "char_start": s, "char_end": e,
                                 "chunk_uid": chunk["chunk_uid"], "chunk_offsets": [chunk["char_start"], chunk["char_end"]],
                                 "section_id": chunk["section_id"], "boundary_crossing": chunk["boundary_crossing"],
                                 **({"crossing_overlap_chars": chunk["crossing_overlap_chars"]} if chunk["boundary_crossing"] else {})})
        if qid == "cand-B-023":
            for sp in new_spans:
                sp["claim_tested"] = change["reference_answer"]
            row["reference_answer"] = change["reference_answer"]
        row["gold_evidence_spans"] = new_spans
        row["gold_chunk_ids"] = sorted({sp["chunk_uid"] for sp in new_spans})
        row["review_status"] = "EVIDENCE_LINKED_REVISED_5_1W"
        row.setdefault("notes", {})["label_revision_5_1w"] = {"kind": change["kind"], "reason": change["reason"], "source": SOURCE}
        ledger.append({"question_id": qid, "kind": change["kind"], "reason": change["reason"], "source": SOURCE,
                       "old": old, "new": {"gold_evidence_spans": new_spans, "gold_chunk_ids": row["gold_chunk_ids"],
                                           "reference_answer": row.get("reference_answer")},
                       "verification": verification})
    for row in rows:
        qid = row["question_id"]
        if qid in UNRESOLVED:
            row["label_status"] = "UNRESOLVED_OWNER_DECISION"
            row.setdefault("notes", {})["label_revision_5_1w"] = {"kind": "MARK_UNRESOLVED", "reason": UNRESOLVED[qid], "source": SOURCE}
            ledger.append({"question_id": qid, "kind": "MARK_UNRESOLVED_OWNER_DECISION", "reason": UNRESOLVED[qid], "source": SOURCE,
                           "old": {"expected_behavior": row["expected_behavior"]},
                           "new": {"expected_behavior": row["expected_behavior"], "label_status": "UNRESOLVED_OWNER_DECISION",
                                   "scoring": "excluded from every v2 denominator and reported separately"}})
    for qid, reason in PROPOSED_NOT_APPLIED.items():
        ledger.append({"question_id": qid, "kind": "PROPOSED_NOT_APPLIED", "reason": reason, "source": "5.1w systematic duplicate check"})
    dataset = dict(parent)
    dataset["rows"] = rows
    dataset["dataset_version"] = DATASET_VERSION
    dataset["source_dataset_version"] = parent.get("dataset_version")
    dataset["notes"] = {"parent": "eval_datasets/rag_quality_5_1p/candidate_registry.json", "parent_sha256": PARENT_SHA256,
                        "parent_registry_digest": PARENT_REGISTRY_DIGEST, "label_changes": "label_change_ledger.json",
                        "scoring": "scoring_rules_5_1w_v2.md", "status": "DEV silver labels; same authoring lineage; not independently reviewed"}
    OUT.mkdir(parents=False)
    reg_path = OUT / "candidate_registry.json"
    reg_path.write_text(json.dumps(dataset, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    led_path = OUT / "label_change_ledger.json"
    led_path.write_text(json.dumps({"dataset_version": DATASET_VERSION, "entries": ledger}, indent=1, sort_keys=True, ensure_ascii=False),
                        encoding="utf-8")
    counts: dict[str, int] = {}
    for e in ledger:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    manifest = {"dataset_version": DATASET_VERSION, "parent_sha256": PARENT_SHA256, "parent_registry_digest": PARENT_REGISTRY_DIGEST,
                "registry_sha256": sha256(reg_path), "registry_digest": registry_digest(rows), "ledger_sha256": sha256(led_path),
                "slice_inventory_sha256": sha256(INVENTORY), "rows": len(rows), "ledger_counts": counts}
    (OUT / "dataset_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

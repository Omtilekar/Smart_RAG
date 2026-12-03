"""Task 5.1x - build heldout_candidate_v3_5_1x from the hash-pinned 5.1w revised registry (which is only READ).

Changes (each recorded in label_change_ledger.json with the verification performed):
  * cand-B-041: the 5.1w PROPOSED_NOT_APPLIED alternative is reviewed against the source and ACCEPTED as an equivalent
    (undated) statement in evidence group g1;
  * cand-F-014 / cand-F-015: stay UNRESOLVED_OWNER_DECISION, with the 5.1x analysis attached (plain-language value questions,
    not explicit structured requests; F-015's frozen 'unsupported tag' rule contradicts the enabled registry tag).
Refuses to overwrite an existing output directory.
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

PARENT = ROOT / "eval_datasets/rag_quality_5_1w/candidate_registry.json"
PARENT_SHA256 = "ba3d28dd5f0e35203403645f3610ae1633c54e429b2a4a66adca6502e8e2610b"
INVENTORY = ROOT / "reports/rag_quality_retrieval_ablation_5_1w/slice_inventory.json"
NORM = ROOT / "artifacts/normalized_full/754d9c898772c3326bfac21d7c508b37fd3dec6cb57320d081e024b0d653197f"
OUT = ROOT / "eval_datasets/rag_quality_5_1x"
VERSION = "heldout_candidate_v3_5_1x_label_revision"
B041_QUOTE = ("The Company has approximately 3,990 employees and operates a total of 27 plants in North America, South America, "
              "Europe, and Australia.")
F_ANALYSIS = {
    "cand-F-014": {"structured_or_narrative": "plain-language value question; not an explicit structured (XBRL tag) request",
                   "registry": "no goodwill-impairment tag exists in the frozen registry (neither enabled nor disabled)",
                   "current_behavior": "bounded narrative retrieval at (CIK 1173514, FY2018); no XBRL lookup"},
    "cand-F-015": {"structured_or_narrative": "plain-language value question; not an explicit structured (XBRL tag) request",
                   "registry": "ResearchAndDevelopmentExpense IS an enabled registry tag (label 'Research and development expense'); "
                               "the frozen rule 'unsupported tag' therefore contradicts the registry. The question wording does "
                               "not match the label, so no structured route is taken.",
                   "current_behavior": "bounded narrative retrieval at (CIK 1609065, FY2017); no XBRL lookup"},
}
DECISION_NEEDED = ("Owner decision: for a plain-language request for a single reported value whose metric is not (or not "
                   "recognisably) an enabled XBRL tag, should the legacy route (a) refuse it as an unsupported structured fact, "
                   "(b) run the bounded narrative search it runs today, or (c) ask the user to confirm a narrative or tag task in "
                   "the workbench? GROUP5_HYBRID_PRODUCT_CONTRACT.md s1 permits bounded narrative tasks and exact facts for "
                   "enabled tags but does not decide this case.")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; refusing to overwrite a versioned dataset")
    if sha(PARENT) != PARENT_SHA256:
        raise SystemExit("5.1w registry hash mismatch")
    parent = json.loads(PARENT.read_text(encoding="utf-8"))
    rows = copy.deepcopy(parent["rows"])
    by = {r["question_id"]: r for r in rows}
    ledger = []

    row = by["cand-B-041"]
    doc = row["gold_document_ids"][0]
    body = parse_normalized_document((NORM / doc.replace(".htm", ".md")).read_text(encoding="utf-8"), FULL_CORPUS_FRONTMATTER_KEYS)[1]
    if body.count(B041_QUOTE) != 1:
        raise SystemExit("B-041 quote must occur exactly once")
    s = body.find(B041_QUOTE)
    e = s + len(B041_QUOTE)
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))[f"{row['cik']}_{row['fiscal_year']}"]
    hits = [c for c in inv if c["document_id"] == doc and c["char_start"] <= s and e <= c["char_end"]]
    if len(hits) != 1:
        raise SystemExit("B-041 alternative must lie in exactly one indexed chunk")
    old = copy.deepcopy(row["gold_evidence_spans"])
    claim = row["gold_evidence_spans"][0]["claim_tested"]
    row["gold_evidence_spans"].append({"char_start": s, "char_end": e, "chunk_local_id": hits[0]["chunk_local_id"],
                                       "chunk_uid": hits[0]["chunk_uid"], "claim_tested": claim, "document_id": doc,
                                       "evidence_group_id": "g1", "evidence_label": "item_1_overview_undated",
                                       "offset_basis": "exact quote offset", "quoted_text": B041_QUOTE})
    row["gold_chunk_ids"] = sorted({sp["chunk_uid"] for sp in row["gold_evidence_spans"]})
    row.setdefault("notes", {})["label_revision_5_1x"] = {"kind": "ADD_EQUIVALENT_EVIDENCE", "source": "5.1w PROPOSED_NOT_APPLIED"}
    ledger.append({"question_id": "cand-B-041", "kind": "ADD_EQUIVALENT_EVIDENCE", "decision": "ACCEPTED",
                   "rationale": "Same FY2020 10-K, same figure (approximately 3,990 employees). The row's claim_tested ('The filing reports "
                                "approximately 3,990 employees.') does not include a date, and the sentence satisfies it verbatim. It is "
                                "undated (the dated Item 1 'Employees' statement remains the original alternative), so it is labelled "
                                "item_1_overview_undated.",
                   "old": {"gold_evidence_spans": old}, "new": {"gold_evidence_spans": row["gold_evidence_spans"], "gold_chunk_ids": row["gold_chunk_ids"]},
                   "verification": {"quote_occurrences_in_body": 1, "quote_verbatim_at_offsets": body[s:e] == B041_QUOTE, "char_start": s,
                                    "char_end": e, "chunk_uid": hits[0]["chunk_uid"], "chunk_offsets": [hits[0]["char_start"], hits[0]["char_end"]]}})
    for qid, analysis in F_ANALYSIS.items():
        r = by[qid]
        if r.get("label_status") != "UNRESOLVED_OWNER_DECISION":
            raise SystemExit(f"{qid} expected to be unresolved in 5.1w")
        r.setdefault("notes", {})["label_revision_5_1x"] = {"kind": "REMAINS_UNRESOLVED", "analysis": analysis, "decision_needed": DECISION_NEEDED}
        ledger.append({"question_id": qid, "kind": "REMAINS_UNRESOLVED_OWNER_DECISION", "analysis": analysis, "decision_needed": DECISION_NEEDED,
                       "scoring": "excluded from every pass/fail denominator; outcome and backend calls reported separately"})
    out = dict(parent)
    out["rows"] = rows
    out["dataset_version"] = VERSION
    out["source_dataset_version"] = parent["dataset_version"]
    out["notes"] = {**parent.get("notes", {}), "parent_5_1w_sha256": PARENT_SHA256, "label_changes_5_1x": "label_change_ledger.json"}
    OUT.mkdir()
    (OUT / "candidate_registry.json").write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    (OUT / "label_change_ledger.json").write_text(json.dumps({"dataset_version": VERSION, "entries": ledger}, indent=1, sort_keys=True,
                                                             ensure_ascii=False), encoding="utf-8")
    manifest = {"dataset_version": VERSION, "parent_sha256": PARENT_SHA256, "registry_sha256": sha(OUT / "candidate_registry.json"),
                "registry_digest": registry_digest(rows), "ledger_sha256": sha(OUT / "label_change_ledger.json"),
                "scoring_rules": "eval_datasets/rag_quality_5_1w/scoring_rules_5_1w_v2.md (unchanged) + scoring_rules_5_1x_e2e.md"}
    (OUT / "dataset_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

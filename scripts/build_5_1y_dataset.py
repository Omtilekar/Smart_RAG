"""Task 5.1y - build heldout_candidate_v4_5_1y_accession from the hash-pinned 5.1x registry (which is only READ).

ACCESSION-ONLY. The one change class (each recorded in label_change_ledger.json with old/new values, reason, evidence, attribution):
  * cand-B-017 / -028 / -030 / -037 / -049: registry `accession` provenance correction. 5.1p chose the accession by FSDS
    `fy == corpus label`; for these non-December filers that is the NEXT year's filing. Each correction is applied only if it is
    re-verified here, read-only, from FSDS sub.txt (data/raw/xbrl/*.zip) and the normalized gold document text; the row gets a
    `notes.label_revision_5_1y` note (no code hashes in rows: the registry digest stays label/provenance-only).
NOT changed:
  * cand-F-014 / cand-F-015 stay byte-identical to the parent (GUARD_REJECTION, label_status UNRESOLVED_OWNER_DECISION). The
    5.1y "Design A" task-choice relabelling was WITHDRAWN (its detector over- and under-fired and it changed the default legacy
    route against B7u1 s7.6 / Group 5 I10); the ledger records a `not_relabelled_owner_decision` entry for each.
Scoring is unchanged: contract_scoring_5_1w_v2 (eval_datasets/rag_quality_5_1w/scoring_rules_5_1w_v2.md, src/eval/scoring_5_1w.py).
Code provenance (builder / registry module SHA-256) lives only in dataset_manifest.json. Refuses to overwrite an existing output
directory. Same developer/model lineage as the code and labels: nothing here is independent review or generalisation evidence.
"""
from __future__ import annotations

import collections
import copy
import csv
import datetime as dt
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eval.heldout_registry import registry_digest, validate_registry

PARENT_REL = "eval_datasets/rag_quality_5_1x/candidate_registry.json"
PARENT = ROOT / PARENT_REL
PARENT_SHA256 = "e64cb1742c3924372884510279c5dc96498a2a06edb915cde6917e19681479d8"
NORM = ROOT / "artifacts/normalized_full/754d9c898772c3326bfac21d7c508b37fd3dec6cb57320d081e024b0d653197f"
FSDS = ROOT / "data/raw/xbrl"
OUT_REL = "eval_datasets/rag_quality_5_1y"
OUT = ROOT / OUT_REL
VERSION = "heldout_candidate_v4_5_1y_accession"
SCORING_RULES_VERSION = "contract_scoring_5_1w_v2"
SCORING_RULES_REL = "eval_datasets/rag_quality_5_1w/scoring_rules_5_1w_v2.md"
LEDGER_REL = f"{OUT_REL}/label_change_ledger.json"
LEDGER_5_1X_REL = "eval_datasets/rag_quality_5_1x/label_change_ledger.json"
DECISION_REF = "project_plan/GROUP5_5_1Y_WORKBENCH_RELIABILITY_AND_INDEPENDENT_EVALUATION.md s2"
ATTRIBUTION = "same-lineage automated (developer/model-authored build step; no human review)"
PROVENANCE_CODE = ("scripts/build_5_1y_dataset.py", "src/eval/heldout_registry.py")
F_ROWS = ("cand-F-014", "cand-F-015")
F_NOT_RELABELLED_REASON = (
    "Not relabelled. The 5.1y 'Design A' (a legacy single-value detector answering with a task-choice clarification, an advisory "
    "workbench flag and contract scoring v3) was WITHDRAWN: an adversarial review found the detector both over-fires (narrative "
    "questions newly refused) and under-fires (value phrasings still sent to dense), its guidance pointed legacy users to a workbench "
    "that is off in legacy mode, and it changed the default legacy route against B7u1 s7.6 / Group 5 I10 (legacy unchanged). With the "
    "shipped code the legacy route still makes one filtered dense call and no XBRL lookup for this question (the silent value->narrative "
    "conversion s2 forbids), so the row stays GUARD_REJECTION / UNRESOLVED_OWNER_DECISION, excluded from v2 contract denominators.")
F015_RULE_OBSERVATION = ("Observation only (no change): the frozen source_provenance.rule 'unsupported tag' is factually wrong for this row - "
                         "ResearchAndDevelopmentExpense is an ENABLED registry tag. The question's paraphrase ('spend on research and "
                         "development') is not mapped by the exact-label R2 matcher, so no structured lookup is made.")
B_ROWS = ("cand-B-017", "cand-B-028", "cand-B-030", "cand-B-037", "cand-B-049")
B049_OBSERVATION = ("Observation only (no change): the question says 'fiscal 2018' (the corpus label = filing year) but Shoe Carnival calls the year "
                    "ended February 3, 2018 its fiscal 2017 (FSDS fy 2017).")
_YEAR_ENDED = re.compile(r"(?:fiscal )?years? ended ([A-Z][a-z]+ \d{1,2}, \d{4})")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def registry_facts() -> dict:
    """Read-only facts from the frozen tag registry (configs/eval_tags.yaml), recorded as ledger evidence for the F rows."""
    from src.eval.tag_registry import compute_registry_hash, get_registry
    reg = get_registry()
    tags = sorted((t, s.label, bool(s.enabled)) for t, s in reg.tags.items())
    return {"compute_registry_hash": compute_registry_hash(reg), "tag_count": len(tags), "enabled_tags": [t for t, _, e in tags if e],
            "tags_matching_goodwill_or_impair": [t for t, lab, _ in tags if re.search(r"goodwill|impair", f"{t} {lab}", re.IGNORECASE)]}


# ----------------------------------------------------------------- B-row accession provenance (FSDS + document text)

def fsds_10k(ciks: set[int]) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = collections.defaultdict(list)
    for z in sorted(FSDS.glob("*.zip")):
        with zipfile.ZipFile(z) as zf, zf.open("sub.txt") as f:
            for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t"):
                if r["form"] == "10-K" and int(r["cik"]) in ciks:
                    out[int(r["cik"])].append({"adsh": r["adsh"], "period": r["period"], "fy": r["fy"], "fye": r["fye"], "filed": r["filed"], "zip": z.name})
    return out


def _ymd(s: str) -> dt.date:
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def verify_accession(row: dict, filings: list[dict]) -> dict:
    """Re-derive the text-linked filing. Accept only if: exactly one 10-K for the CIK was FILED in the document's label year; the
    document's dominant 'year ended <date>' is within 7 days of that filing's FSDS period (52/53-week rounding) and is not the
    registry filing's period; the registry filing was filed the following year with FSDS fy == label (the defect mechanism)."""
    doc = row["gold_document_ids"][0]
    label_year = int(doc.split("_")[1].split(".")[0])
    body = (NORM / doc.replace(".htm", ".md")).read_text(encoding="utf-8")
    ended = collections.Counter(dt.datetime.strptime(d, "%B %d, %Y").date() for d in _YEAR_ENDED.findall(body)
                                if re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}", d) and _valid_date(d))
    dominant, dominant_n = ended.most_common(1)[0] if ended else (None, 0)
    same_year = [f for f in filings if f["filed"][:4] == str(label_year)]
    registry = [f for f in filings if f["adsh"] == row["accession"]]
    res = {"document_id": doc, "label_year": label_year, "fsds_10k_filed_in_label_year": same_year, "registry_filing": registry,
           "dominant_year_ended_date": dominant.isoformat() if dominant else None, "dominant_year_ended_mentions": dominant_n}
    problems = []
    if len(same_year) != 1:
        problems.append("not exactly one 10-K filed in the label year")
    if len(registry) != 1:
        problems.append("registry accession not found exactly once in FSDS 10-K submissions")
    if not problems:
        cand, reg = same_year[0], registry[0]

        def near(period):
            return sum(n for d, n in ended.items() if abs((d - _ymd(period)).days) <= 7)
        res["candidate_period_year_ended_mentions"] = near(cand["period"])
        res["registry_period_year_ended_mentions"] = near(reg["period"])
        if dominant is None or abs((dominant - _ymd(cand["period"])).days) > 7:
            problems.append("dominant year-ended date does not match the candidate filing period")
        if res["registry_period_year_ended_mentions"] * 5 >= res["candidate_period_year_ended_mentions"]:
            problems.append("registry period is not clearly secondary in the text")
        if not (reg["filed"][:4] == str(label_year + 1) and reg["fy"] == str(label_year)):
            problems.append("registry filing does not show the fy==label / next-year mechanism")
        if cand["adsh"] == row["accession"]:
            problems.append("registry accession already equals the text-linked filing")
        res["text_linked_accession"] = cand["adsh"]
    res["verified"] = not problems
    res["problems"] = problems
    return res


def _valid_date(s: str) -> bool:
    try:
        dt.datetime.strptime(s, "%B %d, %Y")
        return True
    except ValueError:
        return False




def main() -> int:
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; refusing to overwrite a versioned dataset")
    if sha(PARENT) != PARENT_SHA256:
        raise SystemExit("5.1x registry hash mismatch")
    parent = json.loads(PARENT.read_text(encoding="utf-8"))
    rows = copy.deepcopy(parent["rows"])
    by = {r["question_id"]: r for r in rows}
    ledger = []

    # ---- F-014 / F-015: unchanged (owner decision open); ledgered so the absence of a relabel is explicit
    facts = registry_facts()
    if "ResearchAndDevelopmentExpense" not in facts["enabled_tags"] or facts["tags_matching_goodwill_or_impair"]:
        raise SystemExit("registry facts changed (R&D must be enabled; no goodwill/impairment tag may exist)")
    for qid in F_ROWS:
        r = by[qid]
        if (r.get("label_status"), r["expected_behavior"]) != ("UNRESOLVED_OWNER_DECISION", "GUARD_REJECTION"):
            raise SystemExit(f"{qid} expected to be unresolved GUARD_REJECTION in 5.1x")
        entry = {"question_id": qid, "kind": "not_relabelled_owner_decision", "decision_ref": DECISION_REF, "attribution": ATTRIBUTION,
                 "values": {"expected_behavior": r["expected_behavior"], "label_status": r["label_status"]},
                 "reason": F_NOT_RELABELLED_REASON,
                 "evidence": {"registry_hash": facts["compute_registry_hash"], "enabled_tag_count": len(facts["enabled_tags"]),
                              "research_and_development_tag_enabled": True, "goodwill_or_impairment_tags": facts["tags_matching_goodwill_or_impair"],
                              "legacy_characterization": "tests/test_5_1y_task_semantics.py (strict xfail) and scripts/measure_5_1y_contract.py"},
                 "row_byte_identical_to_parent": True}
        if qid == "cand-F-015":
            entry["observation"] = F015_RULE_OBSERVATION
        ledger.append(entry)

    # ---- B rows: accession provenance, applied only when re-verified read-only from FSDS + the gold document text
    fsds = fsds_10k({by[q]["cik"] for q in B_ROWS})
    for qid in B_ROWS:
        r = by[qid]
        v = verify_accession(r, fsds[r["cik"]])
        if not v["verified"]:
            ledger.append({"question_id": qid, "kind": "ACCESSION_PROVENANCE_NOT_CHANGED", "attribution": ATTRIBUTION,
                           "reason": "verification failed; the registry accession is left as it was", "evidence": v})
            continue
        old = r["accession"]
        r["accession"] = v["text_linked_accession"]
        note = {"kind": "ACCESSION_PROVENANCE_CORRECTION", "old_accession": old, "new_accession": r["accession"],
                "accession_source_5_1y": "FSDS 10-K filed in the corpus label year whose period matches the document's own 'year ended' date",
                "ledger": LEDGER_REL, "attribution": ATTRIBUTION}
        if qid == "cand-B-049":
            note["observation"] = B049_OBSERVATION
        r.setdefault("notes", {})["label_revision_5_1y"] = note
        ledger.append({"question_id": qid, "kind": "ACCESSION_PROVENANCE_CORRECTION", "attribution": ATTRIBUTION,
                       "old": {"accession": old}, "new": {"accession": r["accession"]},
                       "reason": ("5.1p chose the accession by FSDS fy == corpus label; for this non-December filer that is the NEXT year's "
                                  "filing. The gold document text is the earlier filing (filed in the label year). Retrieval scoring uses gold "
                                  "document / chunk ids and is unaffected; source_provenance.accession_source stays frozen (it describes the "
                                  "original, defective selection)."),
                       "observation": B049_OBSERVATION if qid == "cand-B-049" else None, "evidence": v,
                       "unchanged": ["source_provenance", "fiscal_year", "fiscal_period", "question_text", "gold_*", "source_evidence_sha256",
                                     "expected_behavior", "label_status"]})

    parent_by = {p["question_id"]: p for p in parent["rows"]}
    changed = [q for q in sorted(by) if by[q] != parent_by[q]]
    if not set(changed) <= set(B_ROWS) or any(by[q] != parent_by[q] for q in F_ROWS):
        raise SystemExit(f"unexpected changed rows: {changed}")
    errs_parent, errs_v4 = validate_registry(parent["rows"]), validate_registry(rows)
    if set(errs_v4) - set(errs_parent):
        raise SystemExit(f"new registry validation errors: {sorted(set(errs_v4) - set(errs_parent))}")

    out = dict(parent)
    out["rows"] = rows
    out["dataset_version"] = VERSION
    out["source_dataset_version"] = parent["dataset_version"]
    out["notes"] = {**parent.get("notes", {}), "parent_5_1x": PARENT_REL, "parent_5_1x_sha256": PARENT_SHA256,
                    "label_changes": LEDGER_REL, "label_changes_5_1x": LEDGER_5_1X_REL,
                    "scoring": f"{SCORING_RULES_REL} ({SCORING_RULES_VERSION}; unchanged)"}
    OUT.mkdir()
    (OUT / "candidate_registry.json").write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    (OUT / "label_change_ledger.json").write_text(json.dumps({"dataset_version": VERSION, "attribution": ATTRIBUTION, "entries": ledger},
                                                             indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    manifest = {"dataset_version": VERSION, "parent": PARENT_REL, "parent_sha256": PARENT_SHA256, "parent_dataset_version": parent["dataset_version"],
                "registry_sha256": sha(OUT / "candidate_registry.json"), "registry_digest": registry_digest(rows),
                "parent_registry_digest": registry_digest(parent["rows"]), "ledger": LEDGER_REL, "ledger_sha256": sha(OUT / "label_change_ledger.json"),
                "scoring_rules": f"{SCORING_RULES_REL} ({SCORING_RULES_VERSION}, src/eval/scoring_5_1w.py; unchanged)",
                "build_code_sha256": {rel: sha(ROOT / rel) for rel in PROVENANCE_CODE},
                "changed_rows": changed,
                "not_relabelled_owner_decision": list(F_ROWS),
                "unchanged_after_verification": [e["question_id"] for e in ledger if e["kind"] == "ACCESSION_PROVENANCE_NOT_CHANGED"],
                "validate_registry": {"parent_errors": len(errs_parent), "v4_errors": len(errs_v4), "new_errors": sorted(set(errs_v4) - set(errs_parent))},
                "status": "DEV silver labels; same authoring lineage; not independently reviewed; accession-only provenance revision of the 5.1x registry"}
    (OUT / "dataset_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

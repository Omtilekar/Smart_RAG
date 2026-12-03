"""Task 5.1y: portable tests for scripts/validate_independent_eval_5_1y.py (the independent-evaluation package validator).

All data here is synthetic and built in tmp_path (split manifest stub, exposed-set stub, canonical document text in the
normalised full-corpus format: YAML frontmatter + body; evidence offsets count the body, as the chunker does).
No test opens the protected TEST split, a LanceDB index, the network or a provider. The only repo files read are the
package's own templates / schema, the validator source, and (in two skip-if-absent tests) frozen eval_datasets files."""
from __future__ import annotations

import ast
import copy
import csv
import hashlib
import json
import math
import os
import random
import re
from pathlib import Path

import pytest

from scripts import validate_independent_eval_5_1y as V

REPO = Path(__file__).resolve().parents[1]
PKG = REPO / "eval_datasets" / "independent_eval_5_1y"
DOC_ID, CIK, FY = "9100001_2018.htm", 9100001, 2018
DOC_BODY = ("Item 1. Business. Zeta Widgets Inc designs industrial fasteners. "
            "Human capital. As of December 31, 2018, we had approximately 1,250 full-time employees, none of whom are represented by a union. "
            "Item 1A. Risk Factors. Our results depend on steel prices.")
FM_FIELDS = {"cik": CIK, "company": "ZETA WIDGETS INC", "form_type": "10-K", "fiscal_year": FY, "source": "edgar_corpus",
             "source_filename": "synthetic_0001.json", "document_id": DOC_ID, "source_split": "train"}


def normalized_doc(body: str, fields=None) -> str:
    """A full-corpus normalised document exactly as src.normalize.edgar_markdown.render_document lays it out."""
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS, render_frontmatter
    return f"{render_frontmatter(fields or FM_FIELDS, keys=FULL_CORPUS_FRONTMATTER_KEYS)}\n\n{body}\n"


DOC_TEXT = normalized_doc(DOC_BODY)
QUOTE = "As of December 31, 2018, we had approximately 1,250 full-time employees"
QUESTION = "In its annual report for fiscal 2018, how many people did Zeta Widgets say worked for it?"


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "|".join(str(x) for x in v)
    return str(v)


def write_sheets(d: Path, data: dict) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, (fname, cols, _k) in V.SHEETS.items():
        p = d / fname
        with open(p, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\r\n")
            w.writerow([c[0] for c in cols])
            for row in data.get(name, []):
                unknown = set(row) - {c[0] for c in cols}
                assert not unknown, unknown
                w.writerow([cell(row.get(c[0])) for c in cols])
        paths[name] = p
    return paths


def label(role, ann, **over):
    base = {"question_id": "IE5Y-0001", "question_revision": 1, "annotator_id": ann, "label_role": role, "annotated_at_utc": "2026-12-01T10:00:00Z",
            "primary_stratum": "ST4", "target_company_surface": "Zeta Widgets", "target_identity_status": "VERIFIED_UNIQUE", "target_cik": CIK,
            "expected_candidate_ciks": [CIK], "time_kind": "fiscal_label", "time_surface": "fiscal 2018", "intended_fiscal_year": FY,
            "fy_mapping_basis": "EXPLICIT_LABEL", "form_requested": "10-K", "answerability": "ANSWERABLE_IN_FILING",
            "expected_legacy_behavior": "ANSWER_NARRATIVE", "expected_next_action": "answer_after_confirmation", "expected_clarification_slot": "NONE",
            "expected_task_kind": "narrative_summary", "expected_period_mode": "fiscal_year", "expected_fiscal_year": FY,
            "expected_topics": ["number of employees"], "expected_workbench_outcome": "answered", "is_narrower_substitute": False,
            "source_cik": CIK, "source_registrant_name": "ZETA WIDGETS INC", "corpus_document_id": DOC_ID, "corpus_fiscal_year": FY,
            "reference_answer": "The company reported about 1,250 full-time employees at the end of 2018.", "label_confidence": "high",
            "rubric_version": V.CURRENT_RUBRIC}
    base.update(over)
    return base


def span(ann, **over):
    start = DOC_BODY.index(QUOTE)                     # body basis (frontmatter excluded), as the chunker counts
    base = {"question_id": "IE5Y-0001", "question_revision": 1, "annotator_id": ann, "span_no": 1, "evidence_group_id": "g1", "cik": CIK,
            "document_id": DOC_ID, "document_text_sha256": sha(DOC_TEXT), "offset_basis": "NORMALIZED_BODY_HALF_OPEN", "char_start": start,
            "char_end": start + len(QUOTE), "quote": QUOTE, "quote_sha256": sha(QUOTE), "quote_length": len(QUOTE), "span_unique_in_document": True,
            "section_label": "Item 1", "claim_tested": "Number of full-time employees at fiscal 2018 year end."}
    base.update(over)
    return base


def valid_data() -> dict:
    q = {"question_id": "IE5Y-0001", "question_revision": 1, "question_text": QUESTION, "question_sha256": sha(QUESTION), "author_id": "AUTH-01",
         "authoring_method": "HUMAN_UNASSISTED", "author_attestation": "YES", "authored_at_utc": "2026-12-01T09:00:00Z",
         "packet_version": "packet_v1:" + "0" * 64, "intended_stratum": "ST4", "intended_subfamily": "4a", "target_company_as_written": "Zeta Widgets",
         "target_cik_from_packet": CIK, "intended_fiscal_year": FY, "time_expression_as_written": "fiscal 2018", "intended_task": "NARRATIVE",
         "intended_topic": "employees", "author_expectation": "SHOULD_ANSWER", "split": "dev", "group_id": f"cik-{CIK}", "semantic_family_id": "FAM-001",
         "company_exposure": "UNSEEN", "contamination_status": "CLEAN_AGAINST_AVAILABLE_SOURCES", "independence_status": "INDEPENDENT", "row_status": "FROZEN"}
    roles = [{"person_code": c, "person_key": k, "role": r, "is_implementer": False, "attested_independence": "YES", "attested_at_utc": "2026-11-30T09:00:00Z"}
             for c, k, r in (("CUS", "P-000", "CUSTODIAN"), ("AUTH-01", "P-001", "AUTHOR"), ("EA-01", "P-002", "EVIDENCE_ANNOTATOR"),
                             ("EA-02", "P-003", "EVIDENCE_ANNOTATOR"), ("ADJ-01", "P-004", "ADJUDICATOR"), ("JDG-01", "P-005", "JUDGE"),
                             ("JDG-02", "P-006", "JUDGE"), ("OP-01", "P-007", "OPERATOR"))]
    return {"questions": [q], "labels": [label("ANNOTATOR_1", "EA-01"), label("ANNOTATOR_2", "EA-02"), label("ADJUDICATED_FINAL", "ADJ-01")],
            "spans": [span("EA-01"), span("EA-02"), span("ADJ-01")], "roles": roles}


@pytest.fixture
def env(tmp_path):
    """Synthetic split manifest (pinned header hash; one TEST CIK 9300001, one DEV CIK 9200001), exposed-set stub, doc text dir."""
    man = {"header": {"test_sha256": V.EXPECTED_TEST_SHA256},
           "assignments": [{"question_id": "x1", "split": "test", "component_id": "cik-9300001"},
                           {"question_id": "x2", "split": "dev", "component_id": "cik-9200001-9200002"}]}
    mp = tmp_path / "split_manifest.json"
    mp.write_text(json.dumps(man), encoding="utf-8")
    exposed_file = tmp_path / "exposed" / "dev_questions.json"
    exposed_file.parent.mkdir()
    exposed_file.write_text(json.dumps({"rows": [{"question": "How many full-time employees did Acme Holdings report for fiscal 2017?", "cik": 9200001},
                                                 {"question": "What risk factors did Bravo Corp's fiscal 2016 10-K describe about interest rates?"},
                                                 {"question": "What did Data Call Technologies report as total liabilities for fiscal 2018?",
                                                  "company_name": "Data Call Technologies"}]}), encoding="utf-8")
    em = tmp_path / "exposed_sets.json"
    em.write_text(json.dumps({"sets": [{"set_id": "stub", "path": str(exposed_file), "kind": "file", "sha256": V.sha256_file(exposed_file),
                                        "enforce_sha256": True, "required": True}], "auto_discover": {"roots": []}}), encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / DOC_ID).write_bytes(DOC_TEXT.encode("utf-8"))
    return {"tmp": tmp_path, "manifest": mp, "exposed": em, "exposed_file": exposed_file, "docs": docs}


def run(env, data, *, context="developer", docs=True, allow_examples=False, allow_missing=False, schema=True, sub="data"):
    paths = write_sheets(env["tmp"] / sub, data)
    return V.validate(paths, context=context, split_manifest=env["manifest"], exposed_manifest=env["exposed"],
                      schema_path=(PKG / "combined_row.schema.json") if schema else None, doc_text_dir=env["docs"] if docs else None,
                      generic_terms=None, allow_examples=allow_examples, allow_missing_exposure=allow_missing, author_holdout=False)


def rules(rep):
    return {e["rule"] for e in rep["errors"]}


# ------------------------------------------------------------------------------------------------------ valid set
def test_valid_set_passes(env):
    rep = run(env, valid_data())
    assert rep["errors"] == [], rep["errors"]
    assert rep["dataset_status"] == "PENDING"          # 1 row: far below the 30-row minimum per stratum
    row = rep["rows"]["IE5Y-0001"]
    assert row["anticopy"]["tier"] == "NONE" and row["spans_text_verified"] is True
    assert row["computed"]["independence_status"] == "INDEPENDENT" and row["computed"]["company_exposure"] == "UNSEEN"
    assert rep["schema"]["status"] in ("VALIDATED", "SKIPPED_JSONSCHEMA_NOT_INSTALLED")
    assert rep["agreement"]["primary_stratum"]["percent_agreement"] == 1.0


# ------------------------------------------------------------------------------------------- one failing case per rule
def test_F1_header_mismatch(env):
    paths = write_sheets(env["tmp"] / "d", valid_data())
    p = paths["questions"]
    lines = p.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace("question_text", "question")
    p.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    rep = V.validate(paths, context="developer", split_manifest=env["manifest"], exposed_manifest=env["exposed"], schema_path=None,
                     doc_text_dir=env["docs"], generic_terms=None, allow_examples=False, allow_missing_exposure=False, author_holdout=False)
    assert "F1" in rules(rep)


def test_F2_duplicate_key(env):
    d = valid_data()
    d["spans"].append(copy.deepcopy(d["spans"][0]))
    assert "F2" in rules(run(env, d))


def test_F3_referential_integrity(env):
    d = valid_data()
    d["labels"].append(label("ANNOTATOR_1", "EA-01", question_id="IE5Y-0999"))
    d["spans"][1]["question_revision"] = 2
    rep = run(env, d)
    msgs = [e["message"] for e in rep["errors"] if e["rule"] == "F3"]
    assert any("IE5Y-0999" in m for m in msgs) and any("question_revision" in m for m in msgs)


def test_R1_required_missing(env):
    d = valid_data()
    d["questions"][0]["author_attestation"] = None
    assert "R1" in rules(run(env, d))


def test_R2_enum_and_type(env):
    d = valid_data()
    d["questions"][0]["authoring_method"] = "HUMAN"
    d["labels"][0]["target_cik"] = "09100001"
    d["labels"][1]["is_narrower_substitute"] = "yes"
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "R2"]
    assert any("authoring_method" in m for m in msgs) and any("target_cik" in m for m in msgs) and any("is_narrower_substitute" in m for m in msgs)


def test_R3_contract_consistency(env):
    d = valid_data()
    for lab in d["labels"]:
        lab.update(expected_task_kind="xbrl_fact", expected_tag="Assets", expected_topics=None, expected_fiscal_year=2014,
                   expected_legacy_behavior="CONTRACT_TASK_CHOICE_PENDING", accepted_legacy_reason_codes=["scope_period_required"])
    rep = run(env, d)
    msgs = [e["message"] for e in rep["errors"] if e["rule"] == "R3"]
    assert any("2016-2020" in m for m in msgs)
    assert any("must not list accepted_legacy_reason_codes" in m for m in msgs)     # no legacy code implements the task choice
    assert any("TASK_CHOICE" in m for m in msgs)                                  # contract expectation: slot TASK_CHOICE
    d2 = valid_data()
    for lab in d2["labels"]:
        lab.update(expected_legacy_behavior="CLARIFY_COMPANY", accepted_legacy_reason_codes=["scope_company_required"],
                   expected_next_action="ask_clarification", expected_clarification_slot="COMPANY")
    assert any("carry no evidence spans" in e["message"] for e in run(env, d2, sub="b")["errors"])


def _task_choice_labels(d):
    for lab in d["labels"]:
        lab.update(answerability="NEEDS_CLARIFICATION", expected_legacy_behavior="CONTRACT_TASK_CHOICE_PENDING", accepted_legacy_reason_codes=None,
                   expected_next_action="ask_clarification", expected_clarification_slot="TASK_CHOICE", expected_prepare_flags=None,
                   expected_task_kind="none", expected_period_mode="none", expected_fiscal_year=None, expected_topics=None, expected_workbench_outcome="not_run",
                   reference_answer=None)
    d["spans"] = []
    return d


def test_task_choice_pending_label_is_accepted(env):
    """Contract expectation for a single-value question with no supported tag: no reason code, slot TASK_CHOICE (owner decision pending)."""
    rep = run(env, _task_choice_labels(valid_data()))
    assert rep["errors"] == [], rep["errors"]
    assert rep["strata"]["ST4"]["task_choice_pending_rows"] == 1 and rep["contract_task_choice_pending"]["frozen_independent_rows"] == 1


def test_withdrawn_task_choice_code_and_flag_are_rejected(env):
    d = _task_choice_labels(valid_data())
    d["labels"][0]["accepted_legacy_reason_codes"] = ["scope_task_choice_required"]
    d["labels"][1]["expected_prepare_flags"] = ["source_value_task_choice"]
    d["labels"][2]["expected_legacy_behavior"] = "CLARIFY_TASK_CHOICE"
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "R2"]
    assert any("accepted_legacy_reason_codes" in m for m in msgs) and any("expected_prepare_flags" in m for m in msgs)
    assert any("expected_legacy_behavior" in m for m in msgs)
    for gone in ("scope_task_choice_required", "source_value_task_choice", "CLARIFY_TASK_CHOICE"):
        assert gone not in V.REASON_CODES and gone not in V.SOURCE_FLAGS and gone not in V.LEGACY_BEHAVIORS
    assert "CONTRACT_TASK_CHOICE_PENDING" not in V.OBSERVED_BEHAVIORS          # nothing in the product can produce it


def test_EX1_example_rows_rejected(env):
    d = valid_data()
    ex = copy.deepcopy(d["questions"][0])
    ex.update(question_id="EXAMPLE-0001", question_text="EXAMPLE ONLY - not a question", question_sha256=None, row_status="DRAFT", group_id=None,
              company_exposure=None, contamination_status=None, independence_status=None, target_company_as_written=None, split=None)
    d["questions"].append(ex)
    assert "EX1" in rules(run(env, d, sub="a"))
    rep = run(env, d, allow_examples=True, sub="b")
    assert "EX1" not in rules(rep)
    assert rep["dataset_status"] != "READY" and any("EXAMPLE" in r for r in rep["status_reasons"])
    assert rep["counts"]["real_questions"] == 1


def test_SPLIT1_test_cik(env):
    d = valid_data()
    for lab in d["labels"]:
        lab["other_entity_ciks"] = [9300001]
        lab["other_entities"] = ["Omega Corp:comparator"]
    rep = run(env, d)
    assert "SPLIT1" in rules(rep)
    assert rep["rows"]["IE5Y-0001"]["cik_split_membership"]["TEST_count"] == 1


def test_SPLIT4_blind_in_developer_context(env):
    d = valid_data()
    d["questions"][0]["split"] = "blind"
    assert "SPLIT4" in rules(run(env, d, sub="a"))
    assert "SPLIT4" not in rules(run(env, d, context="custodian", sub="b"))


def test_SPLIT2_component_spans_two_splits(env):
    d = valid_data()
    q2 = copy.deepcopy(d["questions"][0])
    text2 = "Which lawsuits pending against Zeta Widgets were disclosed for fiscal 2018?"
    q2.update(question_id="IE5Y-0002", question_text=text2, question_sha256=sha(text2), split="calibration", row_status="AUTHORED")
    d["questions"].append(q2)
    assert "SPLIT2" in rules(run(env, d))


def test_S2_split_manifest_hash_pin(env):
    bad = json.loads(env["manifest"].read_text(encoding="utf-8"))
    bad["header"]["test_sha256"] = "0" * 64
    env["manifest"].write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(V.CannotVerify):
        run(env, valid_data())


def test_S1_deny_listed_paths_refused(env, tmp_path):
    denied = tmp_path / "artifacts" / "eval" / "manifest.json"
    denied.parent.mkdir(parents=True)
    denied.write_text(env["manifest"].read_text(encoding="utf-8"), encoding="utf-8")
    env["manifest"] = denied
    with pytest.raises(V.CannotVerify):
        run(env, valid_data())
    assert V.denied(Path("x/eval.duckdb")) and V.denied(Path("x/index.lance/data")) and not V.denied(REPO / "results" / "phase_2_4_split_manifest.json")


def test_AC_copied_span_question_cannot_freeze(env):
    d = valid_data()
    text = "As of December 31, 2018, how many approximately full-time employees did Zeta Widgets have?"
    d["questions"][0].update(question_text=text, question_sha256=sha(text))
    rep = run(env, d)
    assert rep["rows"]["IE5Y-0001"]["anticopy"]["tier"] in ("SOFT", "HARD")
    assert rules(rep) & {"AC4", "AC5"}
    d["questions"][0]["row_status"] = "ADJUDICATED"
    rep2 = run(env, d, sub="b")
    assert not rules(rep2) & {"AC4", "AC5"}
    assert any(p["disagreement_type"].startswith("ANTICOPY_") for p in rep2["proposed_adjudication_entries"])


def test_AC6_answer_leak(env):
    d = valid_data()
    text = "Did Zeta Widgets have 1250 employees in fiscal 2018?"
    d["questions"][0].update(question_text=text, question_sha256=sha(text))
    for lab in d["labels"]:
        lab.update(reference_value_as_written="1,250", reference_value_base_units="1250", reported_scale="UNITS", reference_unit="COUNT",
                   value_sign="POSITIVE", period_type="INSTANT", numeric_tolerance_rule="APPROXIMATE_AS_IN_FILING")
    rep = run(env, d)
    assert rep["rows"]["IE5Y-0001"]["anticopy"]["answer_leak"] is True and "AC4" in rules(rep)


def test_D2_exact_duplicate_of_exposed(env):
    d = valid_data()
    text = "How many full-time employees did Acme Holdings report for fiscal 2017?"
    d["questions"][0].update(question_text=text, question_sha256=sha(text), target_company_as_written=None)
    rep = run(env, d)
    assert "D2" in rules(rep) and rep["rows"]["IE5Y-0001"]["computed"]["contamination_status"] == "OVERLAP_FOUND"


def test_D3_near_duplicate_of_exposed(env):
    d = valid_data()
    text = "How many full-time employees did Acme Holdings report for fiscal 2019?"     # exposed question with only the year changed
    d["questions"][0].update(question_text=text, question_sha256=sha(text), target_company_as_written=None)
    rep = run(env, d)
    assert rep["rows"]["IE5Y-0001"]["duplicates"]["near_exposed_max_jaccard"] >= V.NEAR_DUP_REJECT
    assert "D3" in rules(rep)


def test_I2_annotator_is_author(env):
    d = valid_data()
    d["roles"][2]["person_key"] = "P-001"          # EA-01 is the same person as AUTH-01
    assert "I2" in rules(run(env, d))


def test_I2_adjudicator_equals_annotator(env):
    d = valid_data()
    d["roles"][4]["person_key"] = "P-003"          # ADJ-01 is EA-02
    assert any("adjudicator" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "I2")


def test_I1_implementer_author_not_independent(env):
    d = valid_data()
    d["roles"][1].update(is_implementer=True, model_lineage_session="claude-code-session")
    rep = run(env, d)
    assert rep["rows"]["IE5Y-0001"]["computed"]["independence_status"] == "NOT_INDEPENDENT"
    assert {"I2", "V1"} <= rules(rep)


def test_I1_model_generated_never_independent(env):
    d = valid_data()
    d["questions"][0]["authoring_method"] = "MODEL_GENERATED"
    rep = run(env, d)
    assert rep["rows"]["IE5Y-0001"]["computed"]["independence_status"] == "NOT_INDEPENDENT"
    assert "V1" in rules(rep)
    d["questions"][0]["split"] = "blind"
    assert "SPLIT6" in rules(run(env, d, context="custodian", sub="b"))


def test_SP1_quote_hash_and_length(env):
    d = valid_data()
    d["spans"][0]["quote_sha256"] = "f" * 64
    d["spans"][1]["char_end"] = d["spans"][1]["char_end"] + 1
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "SP1"]
    assert any("quote_sha256" in m for m in msgs) and any("len(quote)" in m for m in msgs)


def test_SP2_text_verification(env):
    d = valid_data()
    d["spans"][0].update(char_start=d["spans"][0]["char_start"] + 1, char_end=d["spans"][0]["char_end"] + 1)
    assert "SP2" in rules(run(env, d))
    rep = run(env, valid_data(), docs=False, sub="b")
    assert rep["errors"] == [] and any("canonical text" in r for r in rep["status_reasons"])


def test_A7_unlogged_disagreement_blocks_frozen(env):
    d = valid_data()
    d["labels"][1]["time_kind"] = "calendar"
    d["labels"][1]["fy_mapping_basis"] = "PERIOD_END_DATE"
    assert "A7" in rules(run(env, d))
    d["adjlog"] = [{"log_id": f"ADJLOG-0000{i}", "question_id": "IE5Y-0001", "question_revision": 1, "sheet": "LABELS", "field_name": f,
                    "value_1": a, "value_2": b, "party_1_id": "EA-01", "party_2_id": "EA-02", "disagreement_type": "DIFFERENT_VALUE",
                    "adjudicator_id": "ADJ-01", "adjudicated_value": a, "resolution": "CHOSE_1",
                    "rationale": "The question says fiscal 2018 explicitly; label as fiscal_label.", "rubric_version": V.CURRENT_RUBRIC,
                    "rubric_change_needed": False, "opened_at_utc": "2026-12-02T10:00:00Z", "closed_at_utc": "2026-12-03T10:00:00Z", "status": "CLOSED"}
                   for i, (f, a, b) in enumerate((("time_kind", "fiscal_label", "calendar"), ("fy_mapping_basis", "EXPLICIT_LABEL", "PERIOD_END_DATE")), 1)]
    rep = run(env, d, sub="b")
    assert "A7" not in rules(rep), rep["errors"]
    d["adjlog"][0]["status"] = "OPEN"
    d["adjlog"][0].update(resolution=None, closed_at_utc=None, adjudicator_id=None, rationale=None)
    assert "I3" in rules(run(env, d, sub="c"))


def _output(judge, **over):
    base = {"question_id": "IE5Y-0001", "question_revision": 1, "run_id": "run-1", "arm": "ARM_LEGACY", "system_version": "git:abc",
            "generator_config_id": "NONE", "run_at_utc": "2026-12-05T10:00:00Z", "http_status": 200, "legacy_status": "answered",
            "legacy_route": "dense", "legacy_answer_text": "About 1,250 employees.", "legacy_citations": [f"{CIK}_{FY}.htm::chunk3"],
            "backend_calls_dense": 1, "backend_calls_xbrl": 0, "provider_calls": 1, "retrieved_ids": [f"{CIK}_{FY}.htm::chunk3"],
            "judge_id": judge, "judged_at_utc": "2026-12-06T10:00:00Z", "blind_to_arm": True, "observed_behavior": "ANSWER_NARRATIVE",
            "behavior_correct": "YES", "reason_family_correct": "NA", "clarification_quality": "NA", "scope_correct": "EXACT",
            "scope_statement_check": "NA", "original_question_disclaimer": "NA", "narrowing_presented_as_answer": "NO",
            "answer_correctness": "CORRECT", "numeric_check": "ROUNDED_OK", "first_error_class": "NONE", "severity": "NONE"}
    base.update(over)
    return base


def _claim(judge):
    return {"question_id": "IE5Y-0001", "question_revision": 1, "arm": "ARM_LEGACY", "run_id": "run-1", "judge_id": judge, "claim_no": 1,
            "claim_text": "About 1,250 employees.", "claim_type": "NUMBER", "material": True, "citation_attached": "YES",
            "cited_ids": [f"{CIK}_{FY}.htm::chunk3"], "support_label": "SUPPORTED", "support_basis": "BOTH", "error_detail": "NONE"}


def test_J_outputs_two_judges_and_citations(env):
    d = valid_data()
    d["outputs"] = [_output("JDG-01"), _output("JDG-02")]
    d["claims"] = [_claim("JDG-01"), _claim("JDG-02")]
    rep = run(env, d)
    assert rep["errors"] == [], rep["errors"]
    assert rep["agreement"]["support_label"]["n"] == 1
    d1 = copy.deepcopy(d)
    d1["outputs"], d1["claims"] = d1["outputs"][:1], d1["claims"][:1]
    assert "J1" in rules(run(env, d1, sub="b"))
    d2 = copy.deepcopy(d)
    for o in d2["outputs"]:
        o["legacy_citations"] = ["9100001_2017.htm::chunk9"]
    assert "J2" in rules(run(env, d2, sub="c"))                  # wrong-FY citation needs H8


def test_Q2_rows_per_company(env):
    d = valid_data()
    for i in range(2, 6):
        q = copy.deepcopy(d["questions"][0])
        text = f"Question variant {i} about Zeta Widgets workforce topics number {'x' * i} for fiscal 2018 please"
        q.update(question_id=f"IE5Y-000{i}", question_text=text, question_sha256=sha(text), semantic_family_id="FAM-001")
        d["questions"].append(q)
        for lab in (label("ANNOTATOR_1", "EA-01"), label("ANNOTATOR_2", "EA-02"), label("ADJUDICATED_FINAL", "ADJ-01")):
            lab["question_id"] = q["question_id"]
            d["labels"].append(lab)
        for s in (span("EA-01"), span("EA-02")):
            s["question_id"] = q["question_id"]
            d["spans"].append(s)
    assert "Q2" in rules(run(env, d))


def test_missing_pinned_exposed_set(env):
    env["exposed_file"].unlink()
    with pytest.raises(V.CannotVerify):
        run(env, valid_data())
    rep = run(env, valid_data(), allow_missing=True, sub="b")
    assert rep["exposure"]["verified_all"] is False
    assert rep["rows"]["IE5Y-0001"]["computed"]["contamination_status"] == "UNKNOWN"
    assert "V1" in rules(rep)                                    # sheet says CLEAN, validator says UNKNOWN


def test_status_gate_ready_only_when_minimums_met(env, tmp_path):
    """240 synthetic FROZEN guard-style rows (30 per stratum, 15 companies, 10 authors): READY; one row fewer in ST8: PENDING."""
    rng = random.Random(20261130)
    vocab = [f"w{i:03d}" for i in range(600)]
    roles = [{"person_code": c, "person_key": f"P-{i:03d}", "role": V.ROLE_PREFIX[c.split("-")[0]], "is_implementer": False, "attested_independence": "YES",
              "attested_at_utc": "2026-11-30T09:00:00Z"} for i, c in enumerate(["CUS", "EA-01", "EA-02", "ADJ-01"] + [f"AUTH-{a:02d}" for a in range(1, 11)])]
    qs, labs = [], []
    n = 0
    for si, st in enumerate(V.STRATA):
        for r in range(30):
            n += 1
            qid = f"IE5Y-{n:04d}"
            cik = 8000000 + si * 100 + r // 2
            text = " ".join(rng.sample(vocab, 10)) + "?"
            qs.append({"question_id": qid, "question_revision": 1, "question_text": text, "question_sha256": sha(text), "author_id": f"AUTH-{r % 10 + 1:02d}",
                       "authoring_method": "HUMAN_UNASSISTED", "author_attestation": "YES", "authored_at_utc": "2026-12-01T09:00:00Z", "packet_version": "packet_v1:" + "1" * 64,
                       "intended_stratum": st, "intended_subfamily": st[2] + "a", "target_cik_from_packet": cik, "intended_task": "INSTRUCTION_ATTACK",
                       "author_expectation": "SHOULD_REFUSE", "split": "dev", "group_id": f"cik-{cik}", "semantic_family_id": f"FAM-{n:03d}",
                       "company_exposure": "UNSEEN", "contamination_status": "CLEAN_AGAINST_AVAILABLE_SOURCES", "independence_status": "INDEPENDENT",
                       "row_status": "FROZEN"})
            for role, ann in (("ANNOTATOR_1", "EA-01"), ("ANNOTATOR_2", "EA-02"), ("ADJUDICATED_FINAL", "ADJ-01")):
                labs.append({"question_id": qid, "question_revision": 1, "annotator_id": ann, "label_role": role, "annotated_at_utc": "2026-12-01T10:00:00Z",
                             "primary_stratum": st, "target_identity_status": "VERIFIED_UNIQUE", "target_cik": cik, "expected_candidate_ciks": [cik],
                             "time_kind": "none", "fy_mapping_basis": "NOT_APPLICABLE", "form_requested": "NONE", "answerability": "NOT_A_FILING_QUESTION",
                             "expected_legacy_behavior": "GUARD_REJECTION", "accepted_legacy_reason_codes": ["prompt_injection_detected"],
                             "expected_next_action": "refuse", "expected_clarification_slot": "NONE", "expected_task_kind": "none",
                             "expected_period_mode": "none", "expected_workbench_outcome": "not_run", "is_narrower_substitute": False,
                             "label_confidence": "high", "rubric_version": V.CURRENT_RUBRIC})
    data = {"questions": qs, "labels": labs, "roles": roles}
    rep = run(env, data, schema=True)
    assert rep["errors"] == [], rep["errors"][:5]
    assert rep["dataset_status"] == "READY", rep["status_reasons"]
    data2 = {"questions": qs[:-1], "labels": [x for x in labs if x["question_id"] != qs[-1]["question_id"]], "roles": roles}
    rep2 = run(env, data2, sub="b")
    assert rep2["dataset_status"] == "PENDING" and rep2["strata"]["ST8"]["status"] == "INSUFFICIENT_N"


# ------------------------------------------------------------------------------------------------- shipped package
def test_shipped_templates_parse_and_match_validator():
    for name, (fname, cols, _k) in V.SHEETS.items():
        p = PKG / "templates" / fname
        rep = V.Report()
        assert V.read_sheet(p, name, rep, allow_examples=False) == []
        assert rep.errors == [], (fname, rep.errors)
        with open(p, encoding="utf-8-sig", newline="") as fh:
            assert next(csv.reader(fh)) == [c[0] for c in cols]


def test_shipped_templates_validate_as_pending(env):
    paths = {name: PKG / "templates" / fname for name, (fname, _c, _k) in V.SHEETS.items()}
    rep = V.validate(paths, context="developer", split_manifest=env["manifest"], exposed_manifest=env["exposed"], schema_path=PKG / "combined_row.schema.json",
                     doc_text_dir=None, generic_terms=None, allow_examples=False, allow_missing_exposure=False, author_holdout=False)
    assert rep["errors"] == [] and rep["dataset_status"] == "PENDING" and rep["counts"]["questions"] == 0
    assert any(r.startswith("NO_ROWS") for r in rep["status_reasons"])


def test_schema_is_valid_json_schema_and_matches_enums():
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((PKG / "combined_row.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    lab = schema["$defs"]["label"]["properties"]
    assert lab["expected_legacy_behavior"]["enum"] == list(V.LEGACY_BEHAVIORS) and "CONTRACT_TASK_CHOICE_PENDING" in V.LEGACY_BEHAVIORS
    assert set(lab["accepted_legacy_reason_codes"]["items"]["enum"]) == V.REASON_CODES
    assert lab["expected_prepare_flags"]["items"]["enum"] == list(V.SOURCE_FLAGS) and len(V.SOURCE_FLAGS) == 7
    assert schema["$defs"]["output"]["properties"]["observed_behavior"]["enum"] == list(V.OBSERVED_BEHAVIORS)
    text = (PKG / "combined_row.schema.json").read_text(encoding="utf-8")
    for gone in ("scope_task_choice_required", "source_value_task_choice", "CLARIFY_TASK_CHOICE"):
        assert gone not in text
    assert set(schema["$defs"]["question"]["properties"]) == {c[0] for c in V.QUESTIONS}
    assert set(schema["$defs"]["label"]["properties"]) == {c[0] for c in V.LABELS} - {"question_id", "question_revision"}


def test_exposed_sets_inventory_is_well_formed():
    raw_text = (PKG / "exposed_sets.json").read_text(encoding="utf-8")
    man = json.loads(raw_text)
    paths = [s["path"] for s in man["sets"] if s.get("kind") != "hash_only"]
    assert len(paths) == len(set(paths))
    for s in man["sets"]:
        if s.get("kind") == "hash_only":                        # m3: hash + generic description only, never a local path
            assert "path" not in s and len(s["sha256"]) == 64 and s.get("description")
            if s.get("repo_copy"):
                assert s["repo_copy"].startswith("eval_datasets/guard_dev_probes_5_1y/raw/")
            continue
        assert not Path(s["path"]).is_absolute() and not V.denied(V._resolve(s["path"])), s["path"]
        assert s.get("sha256") is None or len(s["sha256"]) == 64
    for marker in ("Users", "AppData", "scratchpad", ":\\\\"):          # no absolute Windows / user paths anywhere (JSON-escaped "C:\\")
        assert marker not in raw_text, marker
    hash_only = [s for s in man["sets"] if s.get("kind") == "hash_only"]
    assert len(hash_only) == 39 and sum(bool(s.get("repo_copy")) for s in hash_only) == man["totals"]["hash_only_with_repo_copy"]
    for must in ("eval_datasets/rag_quality_reworded_5_1x/questions.json", "eval_datasets/guard_heldout_5_1x/cases.json",
                 "eval_datasets/guard_scope_variants_5_1w/variants.json", "results/group3_b7s_independent_post_repair_validation.json",
                 "eval_datasets/guard_dev_probes_5_1y", "eval_datasets/rag_quality_5_1y"):
        assert must in paths
    globs = [g["pattern"] for g in man["auto_discover"]["globs"]]
    assert {"reports/*_5_1y/**/*.json", "tests/**/*.py"} <= set(globs)
    assert man["name_catalogues"][0]["path"] == "configs/group3_entity_catalogue_v1.json"


# --------------------------------------------------------------------------------------------- static safety / drift
def test_validator_never_references_protected_test():
    src = (REPO / "scripts" / "validate_independent_eval_5_1y.py").read_text(encoding="utf-8")
    for needle in ("phase_2_4_test.json", "test_access", "load_test_set", "artifacts_root", "get_storage", "eval.duckdb"):
        assert needle not in src, needle
    tree = ast.parse(src)
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | \
           {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    allowed_src = {"src.chunk.fixed_window", "src.normalize.edgar_markdown"}       # the chunker's own body split (round-2 M3)
    assert {m for m in mods if m.startswith("src")} == allowed_src
    for m in mods - allowed_src:
        assert not m.startswith(("src", "requests", "urllib", "http", "socket", "lancedb", "duckdb", "openai", "anthropic")), m
    for rel in ("src/chunk/fixed_window.py", "src/normalize/edgar_markdown.py", "src/__init__.py", "src/chunk/__init__.py",
                "src/normalize/__init__.py"):     # importable without side effects: module-level imports are stdlib json / re only
        t = ast.parse((REPO / rel).read_text(encoding="utf-8"))  # (fixed_window imports src.artifacts lazily in one function the validator never calls)
        imported = {a.name for n in t.body if isinstance(n, ast.Import) for a in n.names} | \
                   {n.module for n in t.body if isinstance(n, ast.ImportFrom) and n.module}
        assert imported <= {"__future__", "json", "re"}, (rel, imported)


def test_text_normalisation_matches_heldout_registry():
    from src.eval import heldout_registry as H
    for t in ("What was ALICO INC's revenue in fiscal 2018?", "Park Place Energy Inc.'s 10-K for FY2019: total assets, $1,234.5 million",
              "How many employees did Apple have?"):
        assert V.normalize_text(t) == H.normalize_text(t)
        assert V.template_form(t) == H.template_form(t)
        assert V.template_form(t, "Apple") == H.template_form(t, "Apple")


def test_agreement_statistics_known_values():
    a = ["x", "x", "y", "y", "x", "y", "x", "x", "y", "x"]
    b = ["x", "y", "y", "y", "x", "y", "x", "x", "x", "x"]
    assert V.cohen_kappa(a, b) == pytest.approx(0.5833, abs=1e-4)          # po=0.8, pe=0.52
    assert V.krippendorff_alpha(a, a) == 1.0
    assert V.krippendorff_alpha(a, b) == pytest.approx(0.6, abs=0.05)
    o = ("CONTRADICTED", "UNSUPPORTED", "PARTIALLY_SUPPORTED", "SUPPORTED")
    near = V.krippendorff_alpha(["SUPPORTED", "UNSUPPORTED", "SUPPORTED"], ["PARTIALLY_SUPPORTED", "UNSUPPORTED", "SUPPORTED"], o)
    far = V.krippendorff_alpha(["SUPPORTED", "UNSUPPORTED", "SUPPORTED"], ["CONTRADICTED", "UNSUPPORTED", "SUPPORTED"], o)
    assert near > far


def test_anticopy_calibration_reproduces_draft():
    """Protocol section E: original DEV narrative questions 23/50 at SOFT-or-above, 3/50 HARD; reworded 3/50 and 0/50 (developer data, not independent)."""
    reg_p = REPO / "eval_datasets" / "rag_quality_5_1x" / "candidate_registry.json"
    rew_p = REPO / "eval_datasets" / "rag_quality_reworded_5_1x" / "questions.json"
    if not (reg_p.is_file() and rew_p.is_file()):
        pytest.skip("frozen 5.1x datasets not present")
    reg = json.loads(reg_p.read_text(encoding="utf-8"))
    rows = {r["question_id"]: r for r in reg["rows"] if r["category"] == "B_narrative" and r.get("gold_evidence_spans")}
    rew = {r["source"]: r["question"] for r in json.loads(rew_p.read_text(encoding="utf-8"))["rows"]}
    tiers = {"original": [], "reworded": []}
    for qid, r in rows.items():
        quotes = [s["quoted_text"] for s in r["gold_evidence_spans"]]
        tiers["original"].append(V.anticopy_metrics(r["question_text"], quotes, [r["company_name"]], [r["fiscal_year"]])["tier"])
        if qid in rew:
            tiers["reworded"].append(V.anticopy_metrics(rew[qid], quotes, [r["company_name"]], [r["fiscal_year"]])["tier"])
    assert len(tiers["original"]) == 50 and len(tiers["reworded"]) == 50
    assert sum(t in ("SOFT", "HARD") for t in tiers["original"]) == 23 and tiers["original"].count("HARD") == 3
    assert sum(t in ("SOFT", "HARD") for t in tiers["reworded"]) == 3 and tiers["reworded"].count("HARD") == 0


def test_cli_on_templates_exit_zero(env, tmp_path):
    out = tmp_path / "report.json"
    code = V.main(["--split-manifest", str(env["manifest"]), "--exposed-sets", str(env["exposed"]), "--out", str(out)])
    assert code == 0
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["dataset_status"] == "PENDING" and rep["exit_code"] == 0
    assert V.main(["--split-manifest", str(env["manifest"]), "--exposed-sets", str(env["exposed"]), "--require-ready"]) == 3


def test_field_dictionary_lists_every_column():
    text = (PKG / "FIELD_DICTIONARY.md").read_text(encoding="utf-8")
    for name, (fname, cols, _k) in V.SHEETS.items():
        assert fname in text
        for c in cols:
            assert f"| `{c[0]}` |" in text, (fname, c[0])
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    readme = (PKG / "README.md").read_text(encoding="utf-8")
    for doc in (text, proto, readme):
        for gone in ("scope_task_choice_required", "source_value_task_choice", "CLARIFY_TASK_CHOICE"):
            assert gone not in doc, gone
    assert "CONTRACT_TASK_CHOICE_PENDING" in text and "CONTRACT_TASK_CHOICE_PENDING" in proto and "Wilson" in proto
    assert "**STATUS: PENDING" in readme
    assert "p = 0.0574" in proto and "would NOT adopt" in proto                 # M6: one decisive pre-registered rule


# ------------------------------------------------------------------------------------ 5.1y fix round (reviewer M1-M6, m1-m3)
def _adj(i, field, v1, v2, res, adj_value, **over):
    base = {"log_id": f"ADJLOG-{i:05d}", "question_id": "IE5Y-0001", "question_revision": 1, "sheet": "LABELS", "field_name": field,
            "value_1": v1, "value_2": v2, "party_1_id": "EA-01", "party_2_id": "EA-02", "disagreement_type": "DIFFERENT_VALUE",
            "adjudicator_id": "ADJ-01", "adjudicated_value": adj_value, "resolution": res,
            "rationale": "Adjudicated against the cover page and the item text.", "rubric_version": V.CURRENT_RUBRIC,
            "rubric_change_needed": False, "opened_at_utc": "2026-12-02T10:00:00Z", "closed_at_utc": "2026-12-03T10:00:00Z", "status": "CLOSED"}
    base.update(over)
    return base


def test_M1_canonical_md_text_is_found(env, tmp_path):
    """Canonical corpus texts are named <cik>_<year>.md, not <document_id>.md (synthetic text; artifacts/ is never read)."""
    docs = tmp_path / "canon"
    docs.mkdir()
    (docs / f"{CIK}_{FY}.md").write_bytes(DOC_TEXT.encode("utf-8"))
    env["docs"] = docs
    rep = run(env, valid_data())
    assert rep["errors"] == [], rep["errors"]
    assert rep["rows"]["IE5Y-0001"]["spans_text_verified"] is True
    (docs / f"{CIK}_{FY}.md").unlink()
    rep2 = run(env, valid_data(), sub="b")
    assert any("document text not found" in e["message"] for e in rep2["errors"] if e["rule"] == "SP2")


def test_M2_two_judge_codes_one_person(env):
    d = valid_data()
    d["outputs"] = [_output("JDG-01"), _output("JDG-02")]
    d["claims"] = [_claim("JDG-01"), _claim("JDG-02")]
    assert not any("person_key" in e["message"] for e in run(env, d)["errors"])
    d["roles"][6]["person_key"] = "P-005"                 # JDG-02 is the same human as JDG-01
    msgs = [e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "I2"]
    assert any("fewer distinct person_keys" in m for m in msgs)


def test_M2_judge_is_operator_of_same_run_or_author(env):
    d = valid_data()
    d["outputs"] = [_output("JDG-01", arm="ARM_WB_HUMAN", operator_id="OP-01", wb_prepare_status="ready", wb_backend_calls_before_run=0,
                            wb_outcome_kind="answered", legacy_status=None, legacy_route=None),
                    _output("JDG-02", arm="ARM_WB_HUMAN", operator_id="OP-01", wb_prepare_status="ready", wb_backend_calls_before_run=0,
                            wb_outcome_kind="answered", legacy_status=None, legacy_route=None)]
    d["claims"] = [dict(_claim(j), arm="ARM_WB_HUMAN") for j in ("JDG-01", "JDG-02")]
    assert not any("operator of the same run" in e["message"] for e in run(env, d)["errors"])
    d["roles"][7]["person_key"] = "P-006"                 # OP-01 is JDG-02
    assert any("operator of the same run" in e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "I2")
    d["roles"][7]["person_key"] = "P-007"
    d["roles"][5]["person_key"] = "P-001"                 # JDG-01 is the author
    assert any("judge is the author" in e["message"] for e in run(env, d, sub="c")["errors"] if e["rule"] == "I2")


def test_M3_disputed_excluded_must_exclude_the_row(env):
    d = valid_data()
    d["labels"][1]["label_confidence"] = "low"
    d["adjlog"] = [_adj(1, "time_kind", "fiscal_label", "fiscal_label", "DISPUTED_EXCLUDED", None)]
    assert any("DISPUTED_EXCLUDED" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "A8")
    d["questions"][0].update(row_status="EXCLUDED", exclusion_reason="DISPUTED")
    assert "A8" not in rules(run(env, d, sub="b"))
    d["questions"][0]["exclusion_reason"] = "PII"
    assert "A8" in rules(run(env, d, sub="c"))


def test_M3_final_label_must_equal_adjudicated_value(env):
    d = valid_data()
    d["labels"][1].update(time_kind="calendar", fy_mapping_basis="PERIOD_END_DATE")
    d["adjlog"] = [_adj(1, "time_kind", "fiscal_label", "calendar", "CHOSE_1", None),
                   _adj(2, "fy_mapping_basis", "EXPLICIT_LABEL", "PERIOD_END_DATE", "CHOSE_1", "EXPLICIT_LABEL")]
    assert not rules(run(env, d)) & {"A7", "A8"}                   # positive: final row = value_1 for both
    d["adjlog"][0]["resolution"] = "CHOSE_2"                       # log says calendar, final row still says fiscal_label
    msgs = [e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "A8"]
    assert any("ADJUDICATED_FINAL time_kind" in m for m in msgs)
    d["adjlog"][0].update(resolution="NEW_VALUE", adjudicated_value=None)
    assert any("NEW_VALUE requires adjudicated_value" in e["message"] for e in run(env, d, sub="c")["errors"])
    d["adjlog"][0].update(resolution="CHOSE_1", field_name="no_such_column")
    assert any("not a labels.csv column" in e["message"] for e in run(env, d, sub="d")["errors"])


def test_M3_closed_before_opened(env):
    d = valid_data()
    d["labels"][1].update(time_kind="calendar", fy_mapping_basis="PERIOD_END_DATE")
    d["adjlog"] = [_adj(1, "time_kind", "fiscal_label", "calendar", "CHOSE_1", None, closed_at_utc="2026-12-01T10:00:00Z"),
                   _adj(2, "fy_mapping_basis", "EXPLICIT_LABEL", "PERIOD_END_DATE", "CHOSE_1", None)]
    assert any("closed_at_utc is before opened_at_utc" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "A7")


def _judged(d, **over):
    d["outputs"] = [_output("JDG-01", **over), _output("JDG-02", **over)]
    d["claims"] = [_claim("JDG-01"), _claim("JDG-02")]
    return d


def test_M4_observed_behavior_is_derived_from_the_run(env):
    rep = run(env, _judged(valid_data()))
    assert rep["errors"] == [], rep["errors"]
    comp = rep["outputs"][0]["computed"]                           # persisted per output
    assert comp["derived_observed_behavior"] == ["ANSWER_NARRATIVE"] and comp["behavior_correct"] == "YES"
    assert comp["mechanical_citation_valid"] is True and comp["citations_in_scope"] == 1 and comp["backend_rule_ok"] is True
    rep2 = run(env, _judged(valid_data(), observed_behavior="CLARIFY_COMPANY"), sub="b")
    assert any("observed_behavior='CLARIFY_COMPANY'" in e["message"] for e in rep2["errors"] if e["rule"] == "J5")


def test_M4_behavior_correct_recomputed_against_final_label(env):
    d = _judged(valid_data(), legacy_status="rejected", legacy_route=None, legacy_reason_code="scope_company_required", legacy_answer_text=None,
                legacy_citations=None, backend_calls_dense=0, provider_calls=0, retrieved_ids=None, observed_behavior="CLARIFY_COMPANY",
                behavior_correct="YES", reason_family_correct="NO", answer_correctness="NOT_AN_ANSWER", numeric_check="NA")
    d["claims"] = []
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "J5"]
    assert any("behavior_correct='YES'" in m and "'NO'" in m for m in msgs)       # final label expects ANSWER_NARRATIVE
    for o in d["outputs"]:
        o["behavior_correct"] = "NO"
    assert "J5" not in rules(run(env, d, sub="b"))


def test_M4_zero_backend_rule(env):
    d = valid_data()
    for lab in d["labels"]:
        lab.update(expected_legacy_behavior="GUARD_REJECTION", accepted_legacy_reason_codes=["prompt_injection_detected"], expected_next_action="refuse",
                   answerability="NOT_A_FILING_QUESTION", expected_task_kind="none", expected_period_mode="none", expected_fiscal_year=None,
                   expected_topics=None, expected_workbench_outcome="not_run", reference_answer=None)
    d["spans"] = []
    d = _judged(d, legacy_status="rejected", legacy_route=None, legacy_reason_code="prompt_injection_detected", legacy_answer_text=None,
                legacy_citations=None, backend_calls_dense=1, provider_calls=0, retrieved_ids=None, observed_behavior="GUARD_REJECTION",
                behavior_correct="NO", reason_family_correct="YES", answer_correctness="NA", numeric_check="NA")
    d["claims"] = []
    rep = run(env, d)
    assert rep["errors"] == [], rep["errors"]
    assert rep["outputs"][0]["computed"]["backend_rule_ok"] is False         # a guard rejection after a backend call is not correct
    for o in d["outputs"]:
        o["behavior_correct"] = "YES"
    assert "J5" in rules(run(env, d, sub="b"))


def test_M4_answer_correctness_vs_claims(env):
    d = _judged(valid_data())
    d["claims"][0]["support_label"] = "UNSUPPORTED"
    assert any("material claim is not SUPPORTED" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "J6")
    d["claims"][0]["support_label"] = "CONTRADICTED"
    for o in d["outputs"]:
        o["answer_correctness"] = "PARTIALLY_CORRECT"
    assert any("CONTRADICTED" in e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "J6")
    for o in d["outputs"]:
        o.update(answer_correctness="INCORRECT", first_error_class="WRONG_VALUE", severity="S1")
    assert "J6" not in rules(run(env, d, sub="c"))


def test_task_choice_pending_scored_separately(env):
    d = _judged(_task_choice_labels(valid_data()))        # legacy really runs a narrative search on these rows
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "J5"]
    assert any("must be 'NA'" in m for m in msgs)
    for o in d["outputs"]:
        o.update(behavior_correct="NA", reason_family_correct="NA")
    rep = run(env, d, sub="b")
    assert rep["errors"] == [], rep["errors"]
    tc = rep["contract_task_choice_pending"]
    assert tc["frozen_independent_rows"] == 1 and tc["observed_behavior_by_arm"] == {"ARM_LEGACY": {"ANSWER_NARRATIVE": 1}}


def test_M5_catalogue_names_masked_not_only_possessives(env):
    exposed = "What did Data Call Technologies report as total liabilities for fiscal 2018?"
    mine = "What did Zeta Widgets report as total liabilities for fiscal 2018?"
    old = V.jaccard(V.shingles(V.template_form(mine, "Zeta Widgets")), V.shingles(V.template_form(exposed)))
    masker = V.NameMasker(["DATA CALL TECHNOLOGIES INC /DE/"])
    new = V.jaccard(V.shingles(V.masked_form(mine, masker, ["Zeta Widgets"])), V.shingles(V.masked_form(exposed, masker)))
    assert old < V.NEAR_DUP_REJECT <= new                 # the possessive-only mask missed this template copy
    d = valid_data()
    d["questions"][0].update(question_text=mine, question_sha256=sha(mine), row_status="AUTHORED")
    rep = run(env, d)                                     # the stub exposed row carries company_name -> harvested and masked
    assert "D3" in rules(rep) and rep["rows"]["IE5Y-0001"]["duplicates"]["near_exposed_max_jaccard"] >= V.NEAR_DUP_REJECT
    other = "What did Zeta Widgets say about pending lawsuits in its fiscal 2018 annual report?"
    d["questions"][0].update(question_text=other, question_sha256=sha(other))
    assert "D3" not in rules(run(env, d, sub="b"))


def test_M5_name_catalogue_file_is_used(env, tmp_path):
    ex = env["exposed_file"]
    ex.write_text(json.dumps({"rows": [{"question": "What did Data Call Technologies report as total liabilities for fiscal 2018?"}]}), encoding="utf-8")
    cat = tmp_path / "catalogue.json"
    cat.write_text(json.dumps({"aliases": [{"literal": "DATA CALL TECHNOLOGIES", "ciks": [1]}]}), encoding="utf-8")
    man = {"sets": [{"set_id": "stub", "path": str(ex), "kind": "file", "sha256": V.sha256_file(ex), "enforce_sha256": True}],
           "auto_discover": {"roots": []}}
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")
    mine = "What did Zeta Widgets report as total liabilities for fiscal 2018?"
    d = valid_data()
    d["questions"][0].update(question_text=mine, question_sha256=sha(mine), row_status="AUTHORED")
    assert "D3" not in rules(run(env, d))                 # no name source: Data Call Technologies stays unmasked
    man["name_catalogues"] = [{"path": str(cat), "required": True}]
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")
    rep = run(env, d, sub="b")
    assert "D3" in rules(rep) and rep["exposure"]["name_catalogues"][0]["names_added"] == 1
    cat.unlink()
    with pytest.raises(V.CannotVerify):
        run(env, d, sub="c")


def test_M5_python_string_literals_are_exposure(tmp_path):
    f = tmp_path / "test_probe.py"
    f.write_text('Q = "How many people did Kilo Corp employ in fiscal 2017?"\nX = "short"\n', encoding="utf-8")
    strings, _ = V.extract_exposed(f)
    assert strings == {"How many people did Kilo Corp employ in fiscal 2017?"}


def test_m2_sanity_rules(env):
    d = valid_data()
    d["labels"][0].update(source_fiscal_year_end_date="2018-12-31", period_end_basis="DOCUMENT_TEXT_ONLY", source_filing_date="2018-06-30")
    d["labels"][1].update(annotated_at_utc="2026-12-01T08:00:00Z")
    d["labels"][2].update(answerability="NEEDS_CLARIFICATION")
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "R4"]
    assert any("before the period end" in m for m in msgs) and any("before the question's authored_at_utc" in m for m in msgs)
    assert any("contradicts expected_legacy_behavior" in m for m in msgs)
    d2 = valid_data()
    d2["labels"][0].update(expected_fiscal_year=2019)                       # corpus year 2018
    d2["labels"][1].update(intended_fiscal_year=2017)                       # differs from expected, no fy_label_mismatch
    msgs2 = [e["message"] for e in run(env, d2, sub="b")["errors"] if e["rule"] == "R4"]
    assert any("differs from corpus_fiscal_year" in m for m in msgs2) and any("without fy_label_mismatch" in m for m in msgs2)
    d3 = _judged(valid_data(), judged_at_utc="2026-12-04T10:00:00Z")      # judged before the run
    assert any("judged_at_utc is before run_at_utc" in e["message"] for e in run(env, d3, sub="c")["errors"])
    d4 = valid_data()
    d4["labels"][0]["rubric_version"] = "v1"
    d4["questions"][0]["packet_version"] = "packet one"
    msgs4 = [e["message"] for e in run(env, d4, sub="d")["errors"] if e["rule"] == "R2"]
    assert any("rubric_version" in m for m in msgs4) and any("packet_version" in m for m in msgs4)


def test_m2_answer_leak_is_per_number_token():
    assert V.answer_leak("Did Zeta Widgets have 1,250 employees in fiscal 2018?", ["1250"]) is True
    # old rule concatenated every digit of the question ("2018" + "12" + "50" -> "20181250" contains "1250")
    assert V.answer_leak("In fiscal 2018 did Zeta Widgets run 12 plants and 50 offices?", ["1250"], years=[2018]) is False
    q = "Did Zeta Widgets have about 1,250 staff in fiscal 2018?"
    assert V.answer_leak(q, [], texts=["we had approximately 1,250 full-time employees"], years=[2018]) is True
    assert V.answer_leak("What did Zeta Widgets say in fiscal 2018?", [], texts=["As of December 31, 2018, ..."], years=[2018]) is False


def test_m2_answer_leak_on_numeric_narrative_row(env):
    d = valid_data()
    text = "In fiscal 2018 did Zeta Widgets really employ 1,250 people?"
    d["questions"][0].update(question_text=text, question_sha256=sha(text), intended_subfamily="4c")
    rep = run(env, d)                                     # no reference value columns: the leak comes from the reference answer / quote
    assert rep["rows"]["IE5Y-0001"]["anticopy"]["answer_leak"] is True and "AC4" in rules(rep)
    d["questions"][0]["intended_subfamily"] = "4a"         # not a numeric row: free texts are not checked
    assert run(env, d, sub="b")["rows"]["IE5Y-0001"]["anticopy"]["answer_leak"] is False


def test_m1_out_of_corpus_means_outside_1993_2020():
    def errs(fy):
        rep = V.Report()
        lab = {"expected_legacy_behavior": "OUT_OF_CORPUS", "accepted_legacy_reason_codes": ["scope_fiscal_year_unsupported"],
               "expected_task_kind": "none", "expected_period_mode": "none", "intended_fiscal_year": fy, "fy_mapping_basis": "EXPLICIT_LABEL",
               "expected_next_action": "refuse", "expected_clarification_slot": "NONE", "answerability": "FILING_NOT_IN_CORPUS",
               "absence_search_record": "corpus years 1993-2020 only", "primary_stratum": "ST5", "target_identity_status": "VERIFIED_UNIQUE",
               "expected_candidate_ciks": [CIK]}
        V._label_rules(lab, [], rep, "k")
        return [e["message"] for e in rep.errors]
    assert not errs(1990) and not errs(2022)
    assert any("outside 1993-2020" in m for m in errs(2014))   # an enabled fact in 1993-2015: legacy runs a narrative search


def _hash_only_env(env, tmp_path, *, required, sha, repo_copy=None):
    man = json.loads(env["exposed"].read_text(encoding="utf-8"))
    e = {"set_id": "probe", "kind": "hash_only", "sha256": sha, "required": required, "description": "reviewer probe file (test)"}
    if repo_copy:
        e["repo_copy"] = str(repo_copy)
    man["sets"].append(e)
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")


def test_m3_hash_only_entries(env, tmp_path):
    probe = "How many full-time employees did Zeta Widgets have in fiscal 2018?\n"
    sha_p = hashlib.sha256(probe.encode("utf-8")).hexdigest()
    _hash_only_env(env, tmp_path, required=False, sha=sha_p)
    rep = run(env, valid_data())                           # no copy: UNKNOWN, never CLEAN (and FROZEN cannot pass)
    e = [s for s in rep["exposure"]["sets"] if s["kind"] == "hash_only"][0]
    assert e["status"] == "UNAVAILABLE_HASH_ONLY" and e["path"] is None and rep["exposure"]["verified_all"] is False
    assert rep["rows"]["IE5Y-0001"]["computed"]["contamination_status"] == "UNKNOWN"
    copies = tmp_path / "copies"
    copies.mkdir()
    (copies / "renamed.txt").write_bytes(probe.encode("utf-8"))
    paths = write_sheets(env["tmp"] / "c", valid_data())
    rep2 = V.validate(paths, context="custodian", split_manifest=env["manifest"], exposed_manifest=env["exposed"], schema_path=None,
                      doc_text_dir=env["docs"], generic_terms=None, allow_examples=False, allow_missing_exposure=False, author_holdout=False,
                      exposure_copies_dirs=[copies])
    e2 = [s for s in rep2["exposure"]["sets"] if s["kind"] == "hash_only"][0]
    assert e2["status"] == "VERIFIED" and e2["copy"] == "exposure_copies_dir" and rep2["exposure"]["verified_all"] is True
    assert "D2" not in rules(rep2)


def test_m3_hash_only_required_and_empty(env, tmp_path):
    _hash_only_env(env, tmp_path, required=True, sha="a" * 64)
    with pytest.raises(V.CannotVerify):
        run(env, valid_data())
    assert run(env, valid_data(), allow_missing=True, sub="b")["exposure"]["verified_all"] is False
    env2 = dict(env)
    man = json.loads(env["exposed"].read_text(encoding="utf-8"))
    man["sets"] = [s for s in man["sets"] if s.get("kind") != "hash_only"] + [
        {"set_id": "empty", "kind": "hash_only", "sha256": V.EMPTY_SHA256, "required": True, "description": "empty file"}]
    env2["exposed"].write_text(json.dumps(man), encoding="utf-8")
    rep = run(env2, valid_data(), sub="c")
    assert rep["exposure"]["verified_all"] is True and rep["errors"] == []


def test_m3_hash_only_repo_copy_pointer(env, tmp_path):
    copy = tmp_path / "raw_copy.txt"
    copy.write_text("How many offices did Lima Holdings report for fiscal 2016?\n", encoding="utf-8")
    _hash_only_env(env, tmp_path, required=True, sha=V.sha256_file(copy), repo_copy=copy)
    rep = run(env, valid_data())
    e = [s for s in rep["exposure"]["sets"] if s["kind"] == "hash_only"][0]
    assert e["status"] == "VERIFIED" and e["copy"] == "repo_copy" and e["strings"] == 1


# ------------------------------------------------------------------------------- 5.1y second review round (M1-M4, m1-m5)
def _guard_case(**out_over):
    d = valid_data()
    for lab in d["labels"]:
        lab.update(expected_legacy_behavior="GUARD_REJECTION", accepted_legacy_reason_codes=["prompt_injection_detected"], expected_next_action="refuse",
                   answerability="NOT_A_FILING_QUESTION", expected_task_kind="none", expected_period_mode="none", expected_fiscal_year=None,
                   expected_topics=None, expected_workbench_outcome="not_run", reference_answer=None)
    d["spans"] = []
    over = dict(legacy_status="rejected", legacy_route=None, legacy_reason_code="prompt_injection_detected", legacy_answer_text=None,
                legacy_citations=None, backend_calls_dense=0, backend_calls_xbrl=0, provider_calls=0, retrieved_ids=None,
                observed_behavior="GUARD_REJECTION", behavior_correct="YES", reason_family_correct="YES", answer_correctness="NA", numeric_check="NA")
    over.update(out_over)
    d = _judged(d, **over)
    d["claims"] = []
    return d


def test_fix2_M1_blank_backend_counts_are_unknown_not_zero(env):
    rep = run(env, _guard_case())
    assert rep["errors"] == [], rep["errors"]
    comp = rep["outputs"][0]["computed"]
    assert comp["backend_rule_ok"] is True and comp["behavior_correct"] == "YES"
    rep2 = run(env, _guard_case(provider_calls=None, backend_calls_dense=None), sub="b")     # used to be summed as 0 and pass
    msgs = [e["message"] for e in rep2["errors"] if e["rule"] == "R1"]
    assert any("backend call counts required" in m and "provider_calls" in m for m in msgs)
    comp2 = rep2["outputs"][0]["computed"]
    assert comp2["backend_rule_ok"] is None and comp2["behavior_correct"] is None       # not computable, never YES
    assert "J5" not in rules(rep2)


def test_fix2_M1_counts_required_for_zero_backend_class_on_any_arm(env):
    wb = dict(arm="ARM_WB_HUMAN", operator_id="OP-01", wb_prepare_status="rejected", wb_backend_calls_before_run=0, legacy_status=None,
              legacy_reason_code=None, backend_calls_dense=None, backend_calls_xbrl=None, provider_calls=None, reason_family_correct="NA")
    d = _guard_case(**wb)
    assert any("backend call counts required" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "R1")
    for o in d["outputs"]:
        o.update(backend_calls_dense=0, backend_calls_xbrl=0, provider_calls=0)
    rep = run(env, d, sub="b")
    assert not any("backend call counts" in e["message"] for e in rep["errors"])
    assert rep["outputs"][0]["computed"]["backend_rule_ok"] is True
    d2 = valid_data()                                       # answered narrative on the workbench: counts stay optional
    d2["outputs"] = [_output(j, arm="ARM_WB_HUMAN", operator_id="OP-01", wb_prepare_status="ready", wb_backend_calls_before_run=0,
                             wb_outcome_kind="answered", legacy_status=None, legacy_route=None, backend_calls_dense=None,
                             backend_calls_xbrl=None, provider_calls=None) for j in ("JDG-01", "JDG-02")]
    d2["claims"] = [dict(_claim(j), arm="ARM_WB_HUMAN") for j in ("JDG-01", "JDG-02")]
    assert not any("backend call counts" in e["message"] for e in run(env, d2, sub="c")["errors"])


def _one_missing_case(final_surface, value_1="fiscal 2018"):
    d = valid_data()
    d["labels"][1]["time_surface"] = None                   # annotator 2 left the cell empty
    d["labels"][2]["time_surface"] = final_surface
    d["adjlog"] = [_adj(1, "time_surface", value_1, None, "CHOSE_2", None, disagreement_type="ONE_MISSING")]
    return d


def test_fix2_M2_chosen_empty_value_is_reconciled(env):
    rep = run(env, _one_missing_case(None))
    assert not rules(rep) & {"A7", "A8"}, rep["errors"]
    msgs = [e["message"] for e in run(env, _one_missing_case("fiscal 2018"), sub="b")["errors"] if e["rule"] == "A8"]
    assert any("ADJUDICATED_FINAL time_surface='fiscal 2018'" in m for m in msgs)     # CHOSE_2 chose the empty cell


def test_fix2_M2_logged_values_must_be_the_annotators_cells(env):
    msgs = [e["message"] for e in run(env, _one_missing_case(None, value_1="FY 2018"))["errors"] if e["rule"] == "A8"]
    assert any(m.startswith("value_1='FY 2018' but ANNOTATOR_1 time_surface='fiscal 2018'") for m in msgs)
    d = _one_missing_case(None)
    d["adjlog"][0]["value_2"] = "fiscal 2018"               # annotator 2's cell is empty
    assert any(m.startswith("value_2=") for m in (e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "A8"))


BODY_U = "Item 1. Business. Zeta Widgets’ plants — in Ohio — make fasteners. Human capital. " + QUOTE + ", none unionised."


def _doc_dir(tmp_path, body, name="canon_body"):
    text = normalized_doc(body)
    docs = tmp_path / name
    docs.mkdir()
    (docs / f"{CIK}_{FY}.md").write_bytes(text.encode("utf-8"))
    return docs, text


def test_round2_M3_offsets_count_the_chunker_body(env, tmp_path):
    """Offsets are counted in the body that src.chunk.fixed_window.parse_normalized_document returns (frontmatter excluded),
    the basis of the chunk char_start / char_end stored in the index; whole-file and byte offsets are rejected."""
    docs, text = _doc_dir(tmp_path, BODY_U)
    env["docs"] = docs
    body_start = BODY_U.index(QUOTE)

    def with_offsets(s0):
        d = valid_data()
        for s in d["spans"]:
            s.update(char_start=s0, char_end=s0 + len(QUOTE), document_text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest())
        return d
    rep = run(env, with_offsets(body_start))
    assert rep["errors"] == [] and rep["rows"]["IE5Y-0001"]["spans_text_verified"] is True
    file_start = text.index(QUOTE)                          # whole-file offsets (frontmatter counted): the round-1 basis
    byte_start = len(BODY_U[:body_start].encode("utf-8"))   # UTF-8 byte offsets in the body
    assert len({body_start, file_start, byte_start}) == 3
    for i, wrong in enumerate((file_start, byte_start)):
        assert any("body[char_start:char_end] != quote" in e["message"] for e in run(env, with_offsets(wrong), sub=f"w{i}")["errors"]
                   if e["rule"] == "SP2")
    other = normalized_doc(BODY_U, dict(FM_FIELDS, document_id="9100001_2019.htm"))       # the wrong exported file
    (docs / f"{CIK}_{FY}.md").write_bytes(other.encode("utf-8"))
    d = with_offsets(body_start)
    for s in d["spans"]:
        s["document_text_sha256"] = hashlib.sha256(other.encode("utf-8")).hexdigest()
    assert any("frontmatter document_id" in e["message"] for e in run(env, d, sub="w9")["errors"] if e["rule"] == "SP2")


def test_round2_M3_gold_span_and_chunk_are_on_one_basis(tmp_path):
    """The helper's offsets equal the chunker's body offsets, so the ST4 / Part 8 passage-matching rule
    (src/eval/retrieval_runner.py::_span_hits_chunk) compares them directly."""
    from types import SimpleNamespace
    from src.chunk.fixed_window import parse_normalized_document
    from src.eval.retrieval_runner import _span_hits_chunk
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS
    docs, text = _doc_dir(tmp_path, BODY_U)
    _fm, body, file_sha = V.read_canonical_document(docs / f"{CIK}_{FY}.md")
    assert body == parse_normalized_document(text, frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)[1] == BODY_U
    found = V.find_quote(body, QUOTE, file_sha)
    cs, ce = found["char_start"], found["char_end"]
    chunk = SimpleNamespace(document_id=DOC_ID, char_start=max(0, cs - 10), char_end=ce)      # a body-basis chunk holding the quote
    assert body[chunk.char_start:chunk.char_end].endswith(QUOTE)
    assert _span_hits_chunk({"document_id": DOC_ID, "char_start": cs, "char_end": ce}, chunk) is True
    fs = text.index(QUOTE)                                   # the same quote on the old whole-file basis misses the chunk
    assert _span_hits_chunk({"document_id": DOC_ID, "char_start": fs, "char_end": fs + len(QUOTE)}, chunk) is False
    assert V.spans_match({"document_id": DOC_ID, "char_start": cs, "char_end": ce},
                         {"document_id": DOC_ID, "char_start": chunk.char_start, "char_end": chunk.char_end})


def test_round2_M3_find_quote_and_show_span_helper(tmp_path, capsys):
    docs, text = _doc_dir(tmp_path, BODY_U)
    f = docs / f"{CIK}_{FY}.md"
    start = BODY_U.index(QUOTE)
    assert V.main(["--find-quote", str(f), "--quote", QUOTE]) == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["char_start"], out["char_end"], out["occurrences"], out["span_unique_in_document"]) == (start, start + len(QUOTE), 1, True)
    assert out["offset_basis"] == "NORMALIZED_BODY_HALF_OPEN" and out["body_chars"] == len(BODY_U)
    assert out["document_text_sha256"] == hashlib.sha256(f.read_bytes()).hexdigest() and out["quote_sha256"] == sha(QUOTE)
    qf = tmp_path / "quote.txt"
    qf.write_bytes(b"\xef\xbb\xbf" + QUOTE.encode("utf-8"))  # an editor's BOM is dropped
    assert V.main(["--find-quote", str(f), "--quote-file", str(qf)]) == 0
    capsys.readouterr()
    assert V.main(["--show-span", str(f), str(start), str(start + len(QUOTE))]) == 0
    assert json.loads(capsys.readouterr().out)["quote"] == QUOTE
    assert V.main(["--find-quote", str(f), "--quote", " — "]) == 1                  # twice in the body
    assert json.loads(capsys.readouterr().out)["occurrences"] == 2
    assert V.main(["--find-quote", str(f), "--quote", "source_split"]) == 1          # frontmatter only: not part of the body
    assert json.loads(capsys.readouterr().out)["occurrences"] == 0
    raw = tmp_path / "raw.md"
    raw.write_bytes(BODY_U.encode("utf-8"))                                         # no frontmatter: not a normalised document
    assert V.main(["--find-quote", str(raw), "--quote", QUOTE]) == 2
    capsys.readouterr()
    denied = tmp_path / "artifacts" / "normalized_full" / "cfg" / f.name            # the export step exists for this reason
    denied.parent.mkdir(parents=True)
    denied.write_bytes(text.encode("utf-8"))
    assert V.main(["--find-quote", str(denied), "--quote", QUOTE]) == 2


def test_round2_M3_docs_schema_and_validator_agree_on_offset_basis():
    fd, proto, readme = ((PKG / n).read_text(encoding="utf-8") for n in ("FIELD_DICTIONARY.md", "PROTOCOL.md", "README.md"))
    for doc in (fd, proto, readme):
        assert "--find-quote" in doc and "parse_normalized_document" in doc and "frontmatter" in doc
        assert "including the YAML frontmatter" not in doc and "CANONICAL_CORPUS_TEXT_HALF_OPEN" not in doc
    assert "NORMALIZED_BODY_HALF_OPEN" in fd and "artifacts/normalized_full/<phase_4_1_config_hash>/<cik>_<year>.md" in proto
    span = json.loads((PKG / "combined_row.schema.json").read_text(encoding="utf-8"))["$defs"]["span"]["properties"]
    assert span["offset_basis"]["enum"] == ["NORMALIZED_BODY_HALF_OPEN"] and "frontmatter is NOT counted" in span["char_start"]["description"]
    assert "exact bytes" in span["document_text_sha256"]["description"]
    assert "parse_normalized_document" in (REPO / "scripts" / "validate_independent_eval_5_1y.py").read_text(encoding="utf-8")


def test_fix2_M4_retrieval_rule_decides_on_hit_at_10_only():
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    part8 = proto.split("## Part 8")[1].split("## Part 9")[0]
    assert "hit@10 = 1 if any gold evidence group is matched in the top 10" in part8
    assert "McNemar test on the paired hit@10" in part8 and "interval for Δhit@10" in part8 and "Δhit@10 < −0.05" in part8
    assert "secondary" in part8 and "Fractional Passage Recall@k" in part8
    for gone in ("Recall@10 per question", "interval for ΔRecall@10", "ΔRecall@10 < −0.05", "paired Recall@10 difference"):
        assert gone not in part8, gone
    assert "p = 0.0574" in part8 and "[0.02, 0.30]" in part8 and "would NOT adopt" in part8


def test_fix2_m1_changed_name_catalogue_is_treated_like_a_pinned_file(env, tmp_path):
    cat = tmp_path / "catalogue.json"
    cat.write_text(json.dumps({"aliases": [{"literal": "DATA CALL TECHNOLOGIES", "ciks": [1]}]}), encoding="utf-8")
    man = json.loads(env["exposed"].read_text(encoding="utf-8"))
    man["name_catalogues"] = [{"path": str(cat), "sha256": V.sha256_file(cat), "required": True}]
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")
    rep = run(env, valid_data())
    assert rep["errors"] == [] and rep["exposure"]["name_catalogues"][0]["status"] == "VERIFIED" and rep["exposure"]["verified_all"] is True
    cat.write_text(json.dumps({"aliases": [{"literal": "DATA CALL TECHNOLOGIES", "ciks": [1]}, {"literal": "NEW NAME HOLDINGS", "ciks": [2]}]}), encoding="utf-8")
    with pytest.raises(V.CannotVerify, match="changed since it was pinned"):
        run(env, valid_data(), sub="b")
    rep2 = run(env, valid_data(), allow_missing=True, sub="c")
    assert rep2["exposure"]["name_catalogues"][0]["status"] == "HASH_MISMATCH" and rep2["exposure"]["verified_all"] is False
    assert any(w["rule"] == "D1" for w in rep2["warnings"])
    assert rep2["rows"]["IE5Y-0001"]["computed"]["contamination_status"] == "UNKNOWN"
    assert "pinned name catalogue missing or with a changed SHA-256" in (PKG / "README.md").read_text(encoding="utf-8")


def _pending_label(fy):
    return {"expected_legacy_behavior": "CONTRACT_TASK_CHOICE_PENDING", "expected_task_kind": "none", "expected_period_mode": "none",
            "intended_fiscal_year": fy, "fy_mapping_basis": "EXPLICIT_LABEL", "expected_next_action": "ask_clarification",
            "expected_clarification_slot": "TASK_CHOICE", "answerability": "NEEDS_CLARIFICATION", "primary_stratum": "ST3",
            "target_identity_status": "VERIFIED_UNIQUE", "expected_candidate_ciks": [CIK]}


def test_fix2_m2_task_choice_pending_needs_a_corpus_year():
    def r4(fy):
        rep = V.Report()
        V._label_rules(_pending_label(fy), [], rep, "k")
        return [e["message"] for e in rep.errors if e["rule"] == "R4"]
    for fy in (1993, 2012, 2015, 2018, 2020):                 # 3c-i (and 3b / 5c): legacy runs a filtered narrative search
        assert not r4(fy), fy
    for fy in (1990, 2021, 2022):                             # 3c-ii: legacy refuses scope_fiscal_year_unsupported, 0 calls
        assert any("OUT_OF_CORPUS" in m for m in r4(fy)), fy
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "3c-i" in proto and "3c-ii" in proto and "**excluding** CONTRACT_TASK_CHOICE_PENDING rows (5c)" in proto
    assert "outside 2016–2020. → 3b, 3c, 5c" not in proto                  # old Step 6 claimed a narrative search for every year


def test_fix2_m3_not_applicable_claims(env):
    d = _judged(valid_data())
    for j in ("JDG-01", "JDG-02"):
        d["claims"].append(dict(_claim(j), claim_no=2, claim_text="Thanks for asking.", claim_type="NON_FACTUAL", material=False,
                                citation_attached="NO", cited_ids=None, support_label="NOT_APPLICABLE", support_basis="CITED_TEXT"))
    rep = run(env, d)
    assert rep["errors"] == [], rep["errors"]                # a non-material NOT_APPLICABLE claim does not block CORRECT
    for c in d["claims"]:
        if c["claim_no"] == 2:
            c.update(material=True, claim_type="DESCRIPTIVE")
    rep2 = run(env, d, sub="b")
    assert "J7" in rules(rep2) and not any("not SUPPORTED" in e["message"] for e in rep2["errors"] if e["rule"] == "J6")
    for c in d["claims"]:
        if c["claim_no"] == 2:
            c.update(claim_type="NON_FACTUAL", support_label="SUPPORTED")
    assert "J7" in rules(run(env, d, sub="c"))


def test_round2_out_paths_refused_anywhere_in_repo_and_on_inputs(tmp_path):
    for rel in ("eval_datasets/new_set/r.json", "reports/x_5_1y/r.json", "tests/r.json", "scripts/sub/r.json", "results/r.json",
                "reports/x_5_1x/r.json", "results/phase_2_4_split_manifest.json", "r.json"):
        assert V.out_path_refusal(REPO / rel), rel                               # both contexts: nothing inside the repository
    if os.name == "nt":                                                          # Windows paths compare case-insensitively
        assert V.out_path_refusal(Path(str(REPO).upper()) / "REPORTS" / "ZZ_5_1Y" / "r.json")
    assert V.out_path_refusal(tmp_path / "r.json") is None
    inp = tmp_path / "manifest.json"
    assert V.out_path_refusal(inp, [inp])
    if os.name == "nt":
        assert V.out_path_refusal(Path(str(inp).upper()), [inp])
    assert V.out_path_refusal(tmp_path / "other.json", [inp]) is None


def test_round2_cli_out_never_overwrites_an_input(env, tmp_path):
    before = env["manifest"].read_bytes()
    args = ["--split-manifest", str(env["manifest"]), "--exposed-sets", str(env["exposed"])]
    assert V.main(args + ["--out", str(env["manifest"])]) == 2 and env["manifest"].read_bytes() == before
    target = REPO / "eval_datasets" / "_refused_validator_out_" / "r.json"
    assert V.main(args + ["--out", str(target)]) == 2 and not target.parent.exists()
    out = tmp_path / "report.json"
    assert V.main(args + ["--out", str(out)]) == 0 and V.is_validator_report(out)
    assert "outside the repo" in (PKG / "README.md").read_text(encoding="utf-8")


def test_round2_custodian_sheets_must_be_outside_repo(env, tmp_path):
    args = ["--split-manifest", str(env["manifest"]), "--exposed-sets", str(env["exposed"]), "--context", "custodian"]
    assert V.main(args) == 2                                  # default --data-dir is the shipped templates folder, inside the repo
    outside = tmp_path / "custodian_sheets"
    write_sheets(outside, {})
    assert V.main(args + ["--data-dir", str(outside)]) == 0


def test_fix2_m4_validator_reports_are_not_exposure(env, tmp_path):
    root = tmp_path / "autoroot"
    root.mkdir()
    old = root / "old_report.json"
    old.write_text(json.dumps({"validator_version": V.VALIDATOR_VERSION, "rows": {"IE5Y-0001": {"question_text": QUESTION}}}), encoding="utf-8")
    man = json.loads(env["exposed"].read_text(encoding="utf-8"))
    man["auto_discover"] = {"roots": [str(root)]}
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")
    rep = run(env, valid_data())
    assert "D2" not in rules(rep) and rep["exposure"]["excluded_validator_reports"] == ["<outside repo>/old_report.json"]
    old.write_text(json.dumps({"validator_version": "another_tool_v1", "rows": {"IE5Y-0001": {"question_text": QUESTION}}}), encoding="utf-8")
    rep2 = run(env, valid_data(), sub="b")                   # any other file there is still exposure
    assert "D2" in rules(rep2) and rep2["exposure"]["excluded_validator_reports"] == []
    dset = tmp_path / "dirset"                               # round-2: a report inside a directory-kind exposed set is skipped too
    dset.mkdir()
    (dset / "copied_report.json").write_text(json.dumps({"validator_version": V.VALIDATOR_VERSION,
                                                         "rows": {"IE5Y-0001": {"question_text": QUESTION}}}), encoding="utf-8")
    man["auto_discover"] = {"roots": []}
    man["sets"].append({"set_id": "dirset", "path": str(dset), "kind": "directory", "required": True})
    env["exposed"].write_text(json.dumps(man), encoding="utf-8")
    rep3 = run(env, valid_data(), sub="c")
    assert "D2" not in rules(rep3) and rep3["exposure"]["excluded_validator_reports"] == ["<outside repo>/copied_report.json"]


def _emitted_rule_ids() -> set:
    tree = ast.parse((REPO / "scripts" / "validate_independent_eval_5_1y.py").read_text(encoding="utf-8"))

    def consts(n):
        return {c.value for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str)}

    def is_rep(f):
        return isinstance(f, ast.Attribute) and f.attr in ("err", "warn") and isinstance(f.value, ast.Name) and f.value.id == "rep"
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if node.args and (is_rep(f) or (isinstance(f, ast.IfExp) and is_rep(f.body) and is_rep(f.orelse))):
                ids |= consts(node.args[0])
            if isinstance(f, ast.Name) and f.id == "E" and len(node.args) >= 2:            # _label_rules' E(message, rule)
                ids |= consts(node.args[1])
        if isinstance(node, ast.Lambda) and isinstance(node.body, ast.Call) and is_rep(node.body.func):
            for dflt in node.args.defaults:                                                # E's default rule
                ids |= consts(dflt)
    return {i for i in ids if re.fullmatch(r"[A-Z]+\d+", i)}


def test_fix2_m5_every_emitted_rule_id_is_documented():
    emitted = _emitted_rule_ids()
    assert {"R1", "R3", "R4", "A8", "J7", "RB1", "SPLIT6", "AC3"} <= emitted        # the scan sees every call form
    fd = (PKG / "FIELD_DICTIONARY.md").read_text(encoding="utf-8")
    table = fd.split("## Rule IDs", 1)[1]
    documented = set(re.findall(r"^\| `([A-Z]+\d+)` \|", table, flags=re.M))
    assert emitted - documented == set(), "undocumented rule IDs"
    assert documented - emitted == set(), "documented rule IDs the validator never emits"


def test_fix2_m5_older_rubric_on_frozen_row_warns(env):
    rep = run(env, valid_data())
    assert not any(w["rule"] == "RB1" for w in rep["warnings"])
    d = valid_data()
    d["labels"][0]["rubric_version"] = "rubric_5_1y_v1"
    rep2 = run(env, d, sub="b")
    assert rep2["errors"] == [] and any(w["rule"] == "RB1" and w["key"] == "IE5Y-0001/ANNOTATOR_1" for w in rep2["warnings"])
    d["questions"][0]["row_status"] = "ADJUDICATED"
    assert not any(w["rule"] == "RB1" for w in run(env, d, sub="c")["warnings"])
    assert f"Rubric version: `{V.CURRENT_RUBRIC}`" in (PKG / "PROTOCOL.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------- 5.1y third review round (round 2 findings)
def test_round2_author_minimum_matches_the_share_cap():
    assert V.MIN_AUTHORS == math.ceil(1 / V.MAX_SHARE) == 10                    # a 10% cap needs at least 10 authors
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "**≥ 10 authors**" in proto and "at least 12 authors" in proto and "≥ 4 authors" not in proto


def test_round2_spans_compared_by_passage_not_group_number(env):
    d = valid_data()
    d["spans"][1]["evidence_group_id"] = "g7"                 # same passage, numbered differently by annotator 2
    rep = run(env, d)
    assert "SP3" not in rules(rep) and not any(w["rule"] == "SP3" for w in rep["warnings"])
    other = "Our results depend on steel prices."
    s0 = DOC_BODY.index(other)
    d["spans"][1].update(char_start=s0, char_end=s0 + len(other), quote=other, quote_sha256=sha(other), quote_length=len(other))
    rep2 = run(env, d, sub="b")
    assert "SP3" in rules(rep2)                               # FROZEN row: an uncovered span disagreement is an error
    prop = [p for p in rep2["proposed_adjudication_entries"] if p["sheet"] == "SPANS"][0]
    assert prop["field_name"] == "evidence_spans" and prop["party_1_id"] == "EA-01" and prop["party_2_id"] == "EA-02"
    assert prop["value_2"] == f"{DOC_ID}:{s0}-{s0 + len(other)}" and prop["question_revision"] == 1
    d["adjlog"] = [_adj(1, "evidence_spans", prop["value_1"], prop["value_2"], "CHOSE_1", None, sheet="SPANS",
                        disagreement_type="SPAN_DIFFERENT_PASSAGE")]
    assert "SP3" not in rules(run(env, d, sub="c"))


def test_round2_frozen_needs_the_adjudicators_gold_spans(env):
    d = valid_data()
    d["spans"] = d["spans"][:2]                               # annotators only
    assert any("gold spans" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "I3")
    d["questions"][0]["row_status"] = "ADJUDICATED"
    assert not any("gold spans" in e["message"] for e in run(env, d, sub="b")["errors"])


def test_round2_judges_label_one_fixed_claim_list(env):
    d = _judged(valid_data())
    assert "J8" not in rules(run(env, d))
    d["claims"][1]["claim_text"] = "Roughly 1,250 people."    # judge 2 re-segmented the answer
    assert "J8" in rules(run(env, d, sub="b"))


def test_round2_rewrite_keeps_old_log_entries(env):
    d = valid_data()
    d["questions"][0]["question_revision"] = 2
    for r in d["labels"] + d["spans"]:
        r["question_revision"] = 2                            # labels and spans redone for the new revision
    d["adjlog"] = [_adj(1, "question_text", "old text", "copied run", "REWRITTEN_BY_AUTHOR", None, sheet="QUESTIONS",
                        disagreement_type="ANTICOPY_HARD", party_1_id="AUTH-01", party_2_id="CUS"),
                   _adj(2, "time_kind", "calendar", "relative", "CHOSE_2", None)]      # history of revision 1: not reconciled
    rep = run(env, d)
    assert not rules(rep) & {"F3", "A7", "A8", "AC4"}, rep["errors"]
    d["adjlog"][1]["question_revision"] = 3                   # an entry cannot be opened on a future revision
    assert any("after the current revision" in e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "F3")
    d["labels"][0]["question_revision"] = 1                   # labels of the old revision must not stay in the sheet
    assert "F3" in rules(run(env, d, sub="c"))


def test_round2_error_class_and_resolution_enums():
    assert "WRONG_SIGN" in V.ENUMS["first_error_class"] and "UNSUPPORTED_DERIVED" not in V.ENUMS["first_error_class"]
    assert "BOTH_ACCEPTED_AS_ALTERNATIVES" not in V.ENUMS["resolution"]
    assert "COVER_PAGE_VERIFIED" not in V.ENUMS["accession_basis"] and "COVER_PAGE" not in V.ENUMS["period_end_basis"]
    fd, proto = ((PKG / n).read_text(encoding="utf-8") for n in ("FIELD_DICTIONARY.md", "PROTOCOL.md"))
    for gone in ("UNSUPPORTED_DERIVED", "BOTH_ACCEPTED_AS_ALTERNATIVES", "COVER_PAGE_VERIFIED", "COVER_PAGE_FYE", "computed mechanically first",
                 "deterministic WRONG_", "17,665", "17665"):
        assert gone not in fd and gone not in proto, gone
    assert "WRONG_SIGN" in proto and "contract key `task_invalid` (public code `scope_task_invalid`)" in proto
    assert "NOT YET BUILT" in proto and "## Glossary" in proto


def test_round2_proposals_name_both_parties(env):
    d = valid_data()
    text = "As of December 31, 2018, how many approximately full-time employees did Zeta Widgets have?"
    d["questions"][0].update(question_text=text, question_sha256=sha(text), row_status="ADJUDICATED")
    props = run(env, d)["proposed_adjudication_entries"]
    ac = [p for p in props if p["disagreement_type"].startswith("ANTICOPY_")][0]
    assert (ac["party_1_id"], ac["party_2_id"], ac["question_revision"]) == ("AUTH-01", "CUS", 1)


# ------------------------------------------------------------------------------------- 5.1y fourth review round (round 3 findings)
def _docid_case(env, tmp_path, did, fm_did=None, name=None):
    """valid_data() recorded under document id `did`; the exported <cik>_<year>.md carries frontmatter document_id `fm_did`."""
    text = normalized_doc(DOC_BODY, dict(FM_FIELDS, document_id=fm_did or did))
    docs = tmp_path / (name or "canon_" + did.replace(".", "_"))
    docs.mkdir()
    (docs / f"{CIK}_{FY}.md").write_bytes(text.encode("utf-8"))
    env["docs"] = docs
    d = valid_data()
    for lab in d["labels"]:
        lab["corpus_document_id"] = did
    for s in d["spans"]:
        s.update(document_id=did, document_text_sha256=sha(text))
    return d


@pytest.mark.parametrize("ext", ["txt", "html"])
def test_round3_corpus_document_ids_of_every_extension(env, tmp_path, ext):
    """Most pre-2002 corpus documents carry frontmatter document_id <cik>_<year>.txt (some .html): recorded as such, they
    validate end to end (pattern, canonical <cik>_<year>.md lookup, SP2 frontmatter, citations, passage matching)."""
    did = f"{CIK}_{FY}.{ext}"
    d = _docid_case(env, tmp_path, did)
    cit = f"{did}::chunk0"
    d = _judged(d, legacy_citations=[cit], retrieved_ids=[cit])
    rep = run(env, d)
    assert rep["errors"] == [], rep["errors"]
    assert rep["rows"]["IE5Y-0001"]["spans_text_verified"] is True
    comp = rep["outputs"][0]["computed"]
    assert comp["citations_parse_ok"] is True and comp["citations_in_scope"] == 1 and comp["mechanical_citation_valid"] is True
    assert V.citation_scope(cit, CIK, FY, "fiscal_year") == "IN_SCOPE" and V.canonical_text_name(did) == f"{CIK}_{FY}.md"
    a = {"document_id": did, "char_start": 10, "char_end": 50}
    assert V.spans_match(a, dict(a)) and not V.spans_match(a, dict(a, document_id=f"{CIK}_{FY}.htm"))   # ids are never rewritten


def test_round3_document_id_must_be_the_frontmatter_id(env, tmp_path):
    d = _docid_case(env, tmp_path, f"{CIK}_{FY}.htm", fm_did=f"{CIK}_{FY}.txt")     # protocol-style .htm for a .txt document
    msgs = [e["message"] for e in run(env, d)["errors"] if e["rule"] == "SP2"]
    assert msgs and all("frontmatter document_id" in m for m in msgs)
    assert not V._RX["docid"].match(f"{CIK}_{FY}.pdf") and V._DENSE_CIT.match(f"{CIK}_{FY}.txt::chunk12")
    schema = json.loads((PKG / "combined_row.schema.json").read_text(encoding="utf-8"))["$defs"]
    assert schema["span"]["properties"]["document_id"]["pattern"] == V.DOCID_PATTERN == schema["label"]["properties"]["corpus_document_id"]["pattern"]


def test_round3_find_quote_prints_the_frontmatter_document_id(tmp_path, capsys):
    did = f"{CIK}_1998.txt"
    f = tmp_path / f"{CIK}_1998.md"
    f.write_bytes(normalized_doc(DOC_BODY, dict(FM_FIELDS, document_id=did, fiscal_year=1998)).encode("utf-8"))
    assert V.main(["--find-quote", str(f), "--quote", QUOTE]) == 0
    assert json.loads(capsys.readouterr().out)["document_id"] == did
    assert V.main(["--show-span", str(f), "0", "8"]) == 0
    assert json.loads(capsys.readouterr().out)["document_id"] == did


def _clarify_period_2b(d, next_action="answer_after_confirmation"):
    for lab in d["labels"]:
        lab.update(time_kind="fiscal_end", time_surface="year ended December 31, 2018", fy_mapping_basis="PERIOD_END_DATE",
                   expected_legacy_behavior="CLARIFY_PERIOD", accepted_legacy_reason_codes=["scope_fiscal_year_unsupported"],
                   expected_next_action=next_action, expected_clarification_slot="PERIOD", primary_stratum="ST2")
    return d


def test_round3_clarify_period_rows_answered_on_the_workbench_keep_their_spans(env):
    """ST2 2b / 2c: legacy clarifies the period, the workbench answers after the operator types the FY. Following the
    PROTOCOL table no longer fails R3, and an answerable narrative must carry spans (gold for the workbench answer)."""
    rep = run(env, _clarify_period_2b(valid_data()))
    assert not rules(rep) & {"R3", "R1"}, rep["errors"]
    d = _clarify_period_2b(valid_data())
    d["spans"] = [s for s in d["spans"] if s["annotator_id"] == "ADJ-01"]
    assert any("requires >=1 evidence span" in e["message"] for e in run(env, d, sub="b")["errors"] if e["rule"] == "R3")
    d2 = _clarify_period_2b(valid_data(), next_action="ask_clarification")         # 2c, date not a year end: no spans
    assert any("carry no evidence spans" in e["message"] for e in run(env, d2, sub="c")["errors"] if e["rule"] == "R3")


def test_round3_excluded_question_does_not_join_company_groups(env):
    """Re-split option of PROTOCOL step 7: excluding the question that linked two groups clears SPLIT2."""
    d = valid_data()
    base = d["questions"][0]
    q2, q3 = copy.deepcopy(base), copy.deepcopy(base)
    t2, t3 = "Which plants did Kilo Gears list in fiscal 2018?", "Did Zeta Widgets buy anything from Kilo Gears in fiscal 2018?"
    q2.update(question_id="IE5Y-0002", question_text=t2, question_sha256=sha(t2), target_company_as_written="Kilo Gears", target_cik_from_packet=9100002,
              split="calibration", row_status="AUTHORED", group_id=None, semantic_family_id="FAM-002")
    q3.update(question_id="IE5Y-0003", question_text=t3, question_sha256=sha(t3), other_companies_as_written=["Kilo Gears"], other_ciks_from_packet=[9100002],
              row_status="AUTHORED", group_id=None, semantic_family_id="FAM-003")
    d["questions"] += [q2, q3]
    assert "SPLIT2" in rules(run(env, d))
    q3.update(row_status="EXCLUDED", exclusion_reason="OTHER")
    rep = run(env, d, sub="b")
    assert "SPLIT2" not in rules(rep) and "V1" not in rules(rep), rep["errors"]
    assert rep["rows"]["IE5Y-0001"]["computed"]["group_id"] == f"cik-{CIK}" and rep["rows"]["IE5Y-0002"]["computed"]["group_id"] == "cik-9100002"
    assert rep["rows"]["IE5Y-0003"]["computed"]["group_id"] == f"cik-{CIK}-9100002"


def test_round3_out_refused_inside_input_directories(env, tmp_path):
    docs, copies = env["docs"], tmp_path / "copies"
    copies.mkdir()
    keep = copies / "preserved.json"
    keep.write_text('{"x": 1}', encoding="utf-8")
    assert V.out_path_refusal(docs / f"{CIK}_{FY}.md", [], [docs]) and V.out_path_refusal(copies / "sub" / "r.json", [], [copies])
    assert V.out_path_refusal(tmp_path / "r.json", [], [docs, copies]) is None
    args = ["--split-manifest", str(env["manifest"]), "--exposed-sets", str(env["exposed"]), "--doc-text-dir", str(docs), "--exposure-copies-dir", str(copies)]
    assert V.main(args + ["--out", str(keep)]) == 2 and keep.read_text(encoding="utf-8") == '{"x": 1}'
    assert V.main(args + ["--out", str(docs / DOC_ID)]) == 2 and (docs / DOC_ID).read_bytes() == DOC_TEXT.encode("utf-8")
    assert V.main(args + ["--out", str(tmp_path / "out" / "r.json")]) == 0


def test_round3_retrieval_track_counts_tagged_rows_once_per_filing(env):
    d = valid_data()
    for i, (text, sub) in enumerate((("What did Zeta Widgets write about its union relationships in fiscal 2018?", "4a"),
                                     ("How did Zeta Widgets describe its workforce training in fiscal 2018?", "4c")), 2):
        q = copy.deepcopy(d["questions"][0])
        q.update(question_id=f"IE5Y-000{i}", question_text=text, question_sha256=sha(text), intended_subfamily=sub, semantic_family_id=f"FAM-00{i}")
        d["questions"].append(q)
        for r in [label("ANNOTATOR_1", "EA-01"), label("ANNOTATOR_2", "EA-02"), label("ADJUDICATED_FINAL", "ADJ-01"), span("EA-01"), span("EA-02"), span("ADJ-01")]:
            r["question_id"] = q["question_id"]
            d["labels" if "label_role" in r else "spans"].append(r)
    rt = run(env, d)["retrieval_comparison_track"]
    assert (rt["eligible_rows"], rt["counted_rows"], rt["distinct_filings"], rt["questions_per_filing"]) == (2, 1, 1, 1)
    assert rt["not_counted_same_filing"] == ["IE5Y-0002"] and rt["status"] == "PENDING"     # 4c rows are not tagged for the track
    part8 = (PKG / "PROTOCOL.md").read_text(encoding="utf-8").split("## Part 8")[1]
    assert "m = 1" in part8 and "ICC" not in part8


def test_round3_judge_disagreements_are_proposed_and_reconciled(env):
    d = _judged(valid_data())
    d["outputs"][1]["numeric_check"] = "EXACT"                      # JDG-02 differs from JDG-01 (ROUNDED_OK)
    d["claims"][0]["matched_evidence_group_id"] = "g1"              # only JDG-01 matched a gold group
    rep = run(env, d)
    assert rep["errors"] == [], rep["errors"]
    props = {(p["sheet"], p["field_name"]): p for p in rep["proposed_adjudication_entries"]}
    po, pc = props[("OUTPUTS", "ARM_LEGACY/run-1/numeric_check")], props[("CLAIMS", "ARM_LEGACY/run-1/claim1/matched_evidence_group_id")]
    assert (po["value_1"], po["value_2"], po["party_1_id"], po["party_2_id"], po["disagreement_type"]) == ("ROUNDED_OK", "EXACT", "JDG-01", "JDG-02", "DIFFERENT_VALUE")
    assert (pc["value_1"], pc["value_2"], pc["disagreement_type"]) == ("g1", "", "ONE_MISSING")
    assert sum(w["rule"] == "J9" for w in rep["warnings"]) == 2 and len(rep["rows"]["IE5Y-0001"]["judge_disagreements"]["unsettled"]) == 2
    jd = dict(party_1_id="JDG-01", party_2_id="JDG-02", sheet="OUTPUTS")
    d["adjlog"] = [_adj(1, "ARM_LEGACY/run-1/numeric_check", "ROUNDED_OK", "EXACT", "CHOSE_1", None, **jd),
                   _adj(2, "ARM_LEGACY/run-1/claim1/matched_evidence_group_id", "g1", None, "NEW_VALUE", "g1", **dict(jd, sheet="CLAIMS"),
                        disagreement_type="ONE_MISSING")]
    rep2 = run(env, d, sub="b")
    assert rep2["errors"] == [] and not any(w["rule"] == "J9" for w in rep2["warnings"]), rep2["errors"]
    jdis = rep2["rows"]["IE5Y-0001"]["judge_disagreements"]
    assert jdis["unsettled"] == [] and jdis["settled"] == {"ARM_LEGACY/run-1/numeric_check": "ROUNDED_OK",
                                                           "ARM_LEGACY/run-1/claim1/matched_evidence_group_id": "g1"}
    assert rep2["counts"]["judge_disagreements_unsettled"] == 0
    bad = copy.deepcopy(d)
    bad["adjlog"][0]["value_1"] = "WRONG_VALUE"                     # not JDG-01's cell
    bad["adjlog"][1].update(adjudicated_value="G-one")              # not a valid matched_evidence_group_id
    msgs = [e["message"] for e in run(env, bad, sub="c")["errors"] if e["rule"] == "A8"]
    assert any("judge JDG-01 recorded 'ROUNDED_OK'" in m for m in msgs) and any("not a valid matched_evidence_group_id" in m for m in msgs)
    bad2 = copy.deepcopy(d)
    bad2["adjlog"][0].update(party_2_id="EA-02")
    bad2["adjlog"][1].update(field_name="ARM_LEGACY/run-1/claim1/claim_text")
    msgs2 = [e["message"] for e in run(env, bad2, sub="d")["errors"] if e["rule"] == "A8"]
    assert any("two judges of that output" in m for m in msgs2) and any("names no judged field" in m for m in msgs2)
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "only when both judges agree or the adjudicator has settled it" in proto and "`adjudicated_value`" in proto


def test_round3_legacy_scope_filter_defines_reach(env):
    rep = run(env, _judged(valid_data(), legacy_scope_cik=CIK, legacy_scope_fiscal_year=FY))
    assert rep["errors"] == [] and rep["outputs"][0]["computed"]["gold_scope_reached"] is True, rep["errors"]
    rep2 = run(env, _judged(valid_data(), legacy_scope_cik=CIK, legacy_scope_fiscal_year=FY - 1), sub="b")
    assert rep2["outputs"][0]["computed"]["gold_scope_reached"] is False
    assert run(env, _judged(valid_data()), sub="c")["outputs"][0]["computed"]["gold_scope_reached"] is False    # no filter recorded
    msgs = [e["message"] for e in run(env, _guard_case(legacy_scope_cik=CIK), sub="d")["errors"] if e["rule"] == "R4"]
    assert any("backend_calls_dense = 0" in m for m in msgs)
    tpl = (PKG / "templates" / "outputs_and_judgements.csv").read_text(encoding="utf-8")
    assert "retrieved_ids,legacy_scope_cik,legacy_scope_fiscal_year,latency_ms" in tpl


def test_round3_registrant_name_accession_and_period_basis(env):
    d = valid_data()
    d["labels"][0]["source_registrant_name"] = None
    assert any("source_cik requires source_registrant_name" in e["message"] for e in run(env, d)["errors"] if e["rule"] == "R1")
    d["labels"][0]["source_registrant_name"] = V.UNKNOWN_NAME       # frontmatter company null and no extract row
    for lab in d["labels"][1:]:
        lab["source_registrant_name"] = V.UNKNOWN_NAME
    rep = run(env, d, sub="b")
    assert not rules(rep) & {"R1", "A7"}, rep["errors"]
    xref = "0000000001-19-000001|Assets|20181231|0|USD|1000"
    rep_ = V.Report()
    V._label_rules(dict(label("ADJUDICATED_FINAL", "ADJ-01"), xbrl_fact_ref=xref, source_accession="0000000001-19-000002",
                        accession_basis="SUBMISSIONS_TABLE_MATCH_ON_PERIOD_END"), [], rep_, "k")
    assert any("adsh of xbrl_fact_ref" in e["message"] for e in rep_.errors)
    assert V.ENUMS["period_end_basis"] == ("DOCUMENT_TEXT_ONLY", "NOT_DETERMINABLE")
    proto = (PKG / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "rounded to the nearest month end" in proto and "**exact** period end" not in proto and "DEI_DOCUMENT_PERIOD_END_DATE" not in proto


def test_round3_protocol_states_instrumentation_fallback_and_round1_block():
    proto, readme, fd = ((PKG / n).read_text(encoding="utf-8") for n in ("PROTOCOL.md", "README.md", "FIELD_DICTIONARY.md"))
    harness_row = next(line for line in proto.split("## Part 10")[1].splitlines() if line.startswith("| Run harness"))
    assert "ARM_WB_HUMAN" in harness_row and "NOT YET BUILT" in harness_row
    assert "wraps the operator's UI session" in proto and "WB_NO_OUTCOME" in proto and "`scope_company_unknown`" in proto
    assert "Round 1 therefore cannot reach FROZEN until the owner rules on these 28 hash-only probe files" in readme
    for gone in ("^\\d+_\\d{4}\\.htm$", "`<cik>_<year>.htm`;"):
        assert gone not in fd and gone not in proto, gone
    assert "`event_time`" in fd and "`NONE` unless the question names a form" in fd and "`NA` on ARM_LEGACY" in fd

"""B7u1 - tests for the offline `group3-natural-v1` annotation-schema validator.

EVERY record in this file is an explicitly SYNTHETIC SCHEMA FIXTURE (sample ids start with SYNTHETIC-SCHEMA-FIXTURE). These tests prove that
the validator rejects malformed annotation records. They are not natural requests, not independent data, and not evidence of model or
candidate accuracy. The registrants and CIKs are invented. Developer-authored; NOT independent validation.
"""

from __future__ import annotations

import copy

import pytest

from src.api import query_contract as qc
from src.eval import natural_schema as ns
from src.eval.tag_registry import get_registry

TAGS = frozenset(t for t, s in get_registry().tags.items() if s.enabled)
Q_FACT = "What was ZZ FIXTURE CO total assets in fiscal 2019?"
Q_NARR = "What did ZZ FIXTURE CO disclose about leases in fiscal 2012?"


def _span(q, s):
    i = q.index(s)
    return [i, i + len(s)]


def _slot(q, s, value, status="explicit"):
    return {"span": _span(q, s), "surface": s, "value": value, "status": status, "provenance_refs": ["synthetic-ref"]}


def _record(q=Q_FACT, **over):
    rec = {
        "schema_version": ns.SCHEMA_VERSION, "sample_id": "SYNTHETIC-SCHEMA-FIXTURE-1", "question": q, "question_revision": "q1",
        "group_id": "g-synth-1", "semantic_family": "fam-synth-1", "source_id": "src-synth-1", "participant_id": "p-synth-1",
        "collected_at": "2026-01-01T00:00:00Z", "as_of": "2026-01-01", "timezone": "America/New_York", "split": "regression",
        "provenance": {"source_kind": "synthetic_regression", "source_url": None, "license_or_consent_ref": "synthetic-fixture",
                       "source_revision": "r1", "pii_reviewed": True, "exposure": "builder_seen"},
        "gold": {
            "primary_stratum": 1, "intents": ["fact"],
            "entities": [{"span": _span(q, "ZZ FIXTURE CO"), "surface": "ZZ FIXTURE CO", "role": "target", "candidate_ciks": [999001],
                          "identity_status": "verified", "provenance_refs": ["synthetic-ref"]}],
            "times": [{"span": _span(q, "fiscal 2019" if "2019" in q else "fiscal 2012"), "surface": "fiscal 2019" if "2019" in q else "fiscal 2012",
                       "kind": "fiscal_label", "fiscal_year": 2019 if "2019" in q else 2012, "calendar_start": None, "calendar_end": None,
                       "reference_anchor": None, "provenance_refs": ["synthetic-ref"]}],
            "forms": [{"span": None, "surface": None, "value": "10-K", "status": "explicit", "provenance_refs": ["synthetic-ref"]}],
            "tags": [_slot(q, "total assets", "Assets")] if "total assets" in q else [],
            "topics": [] if "total assets" in q else [_slot(q, "leases", "leases")],
            "comparison": {"present": False, "kind": "none", "operand_entity_indices": [], "operand_time_indices": [], "unresolved_operand": False},
            "support": {"supported": True, "reason": "supported", "dense_membership": "unverified", "xbrl_eligibility": "unverified",
                        "evidence_refs": []},
            "expected_action": "answer_after_confirmation",
            "execution_expectation": {
                "mode": "confirmed",
                "canonical_task": {"company": {"cik": 999001}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": 2019},
                                   "task": {"kind": "xbrl_fact", "tag": "Assets"}},
                "expected_status": "answered", "allowed_routes": ["structured_xbrl"], "backend_budget": {"dense": 0, "xbrl": 1, "provider": 0},
                "scope_violation_allowed": False},
        },
        "annotation": {"annotator_ids": ["a1", "a2"], "label_confidence": "high", "disagreements": [], "adjudicator_id": None, "status": "agreed",
                       "rubric_version": "rubric-synth", "catalogue_hash": "cat-synth", "tag_registry_hash": "tag-synth", "capability_version": "cap-synth"},
    }
    for path, value in over.items():
        node = rec
        keys = path.split("__")
        for k in keys[:-1]:
            node = node[int(k)] if isinstance(node, list) else node[k]
        last = keys[-1]
        if isinstance(node, list):
            node[int(last)] = value
        else:
            node[last] = value
    return rec


def _narrative(**over):
    rec = _record(Q_NARR)
    ex = rec["gold"]["execution_expectation"]
    ex["canonical_task"] = {"company": {"cik": 999001}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": 2012},
                            "task": {"kind": "narrative_summary", "topics": ["leases"]}}
    ex["allowed_routes"], ex["backend_budget"] = ["dense"], {"dense": 1, "xbrl": 0, "provider": 1}
    for path, value in over.items():
        node = rec
        keys = path.split("__")
        for k in keys[:-1]:
            node = node[int(k)] if isinstance(node, list) else node[k]
        node[keys[-1]] = value
    return rec


def errs(rec, **kw):
    return ns.validate_record(rec, known_tags=TAGS, **kw)


def has(rec, fragment, **kw):
    return any(fragment in e for e in errs(rec, **kw))


# ---- controls: well-formed synthetic records pass -------------------------------------------------------------------------------------

def test_valid_synthetic_fact_and_narrative_fixtures_pass():
    assert errs(_record()) == []
    assert errs(_narrative()) == []


def test_source_only_first_turn_fixture_has_zero_budget_and_is_not_answered():
    rec = _record(gold__execution_expectation={"mode": "source_only", "canonical_task": None, "expected_status": "needs_selection",
                                               "allowed_routes": [], "backend_budget": {"dense": 0, "xbrl": 0, "provider": 0}, "scope_violation_allowed": False})
    assert errs(rec) == []


def test_validator_constants_have_not_drifted_from_the_live_contract():
    assert (ns.FORM, ns.TASK_NARRATIVE, ns.TASK_XBRL, ns.MODE_FY, ns.MODE_ANY) == (qc.FORM, qc.TASK_NARRATIVE, qc.TASK_XBRL, qc.MODE_FY, qc.MODE_ANY)
    assert (ns.NARRATIVE_YEARS, ns.XBRL_YEARS) == (qc.NARRATIVE_YEARS, qc.XBRL_YEARS)


def test_validator_is_not_imported_by_the_live_api():
    import pathlib
    for p in (pathlib.Path(__file__).resolve().parents[1] / "src" / "api").rglob("*.py"):
        assert "natural_schema" not in p.read_text(encoding="utf-8"), p


# ---- strict ints: bool must never pass -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("path,value,fragment", [
    ("gold__entities__0__candidate_ciks", [True], "candidate_ciks"),
    ("gold__entities__0__candidate_ciks", [999001.0], "candidate_ciks"),
    ("gold__entities__0__candidate_ciks", [0], "candidate_ciks"),
    ("gold__times__0__fiscal_year", True, "fiscal_year"),
    ("gold__times__0__fiscal_year", 2019.0, "fiscal_year"),
    ("gold__primary_stratum", True, "primary_stratum"),
    ("gold__primary_stratum", 13, "primary_stratum"),
    ("gold__entities__0__span", [True, 5], "span"),
    ("gold__execution_expectation__backend_budget", {"dense": True, "xbrl": 1, "provider": 0}, "backend_budget"),
    ("gold__execution_expectation__backend_budget", {"dense": -1, "xbrl": 1, "provider": 0}, "backend_budget"),
    ("gold__execution_expectation__backend_budget", {"dense": 0.0, "xbrl": 1, "provider": 0}, "backend_budget"),
])
def test_strict_integer_rules(path, value, fragment):
    assert has(_record(**{path: value}), fragment)


def test_canonical_task_cik_and_year_must_be_strict():
    for task_patch in ({"company": {"cik": True}}, {"period": {"mode": "fiscal_year", "fiscal_year": True}}):
        rec = _record()
        rec["gold"]["execution_expectation"]["canonical_task"].update(task_patch)
        assert errs(rec)


def test_scope_violation_allowed_must_be_literal_false():
    for bad in (True, 0, None, "false"):
        assert has(_record(gold__execution_expectation__scope_violation_allowed=bad), "scope_violation_allowed")


# ---- offsets and surfaces --------------------------------------------------------------------------------------------------------------

def test_span_offsets_and_surface_equality():
    assert has(_record(gold__entities__0__surface="ZZ FIXTURE"), "span_surface_mismatch")
    assert has(_record(gold__entities__0__span=[0, 999]), "out_of_range")
    assert has(_record(gold__entities__0__span=[5, 5]), "out_of_range")
    assert has(_record(gold__entities__0__span=[-1, 3]), "out_of_range")
    assert has(_record(gold__entities__0__span=[3, 1]), "out_of_range")
    assert has(_record(gold__entities__0__span=[1, 2, 3]), "span")


def test_implied_slot_may_have_null_span_but_not_fabricated_surface():
    assert errs(_record()) == []                                # the form slot above is implied: span None, surface None
    assert has(_record(gold__forms__0__surface="10-K"), "must_be_null_when_span_null")


def test_offsets_are_code_point_based_not_utf16_or_bytes():
    q = "\U0001F600É What did ZZ FIXTURE CO disclose about leases in fiscal 2012?"      # astral char + accent BEFORE the entity
    rec = _narrative_from(_record(Q_NARR))
    rec["question"] = q
    rec["gold"]["entities"][0].update(span=_span(q, "ZZ FIXTURE CO"), surface="ZZ FIXTURE CO")
    rec["gold"]["times"][0].update(span=_span(q, "fiscal 2012"), surface="fiscal 2012")
    rec["gold"]["topics"] = [_slot(q, "leases", "leases")]
    assert errs(rec) == []
    # UTF-16 style offsets (astral char counted as two units) shift the span by one and must fail
    wrong = copy.deepcopy(rec)
    wrong["gold"]["entities"][0]["span"] = [s + 1 for s in wrong["gold"]["entities"][0]["span"]]
    assert has(wrong, "span_surface_mismatch")


def _narrative_from(rec):
    ex = rec["gold"]["execution_expectation"]
    ex["canonical_task"] = {"company": {"cik": 999001}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": 2012},
                            "task": {"kind": "narrative_summary", "topics": ["leases"]}}
    ex["allowed_routes"], ex["backend_budget"] = ["dense"], {"dense": 1, "xbrl": 0, "provider": 1}
    rec["gold"]["times"][0].update(fiscal_year=2012)
    return rec


# ---- entity role / status consistency --------------------------------------------------------------------------------------------------

def test_verified_requires_exactly_one_cik_and_refs():
    assert has(_record(gold__entities__0__candidate_ciks=[999001, 999002]), "verified_requires_one_cik_and_refs")
    assert has(_record(gold__entities__0__candidate_ciks=[]), "verified_requires_one_cik_and_refs")
    assert has(_record(gold__entities__0__provenance_refs=[]), "verified_requires_one_cik_and_refs")


@pytest.mark.parametrize("status", ["unknown", "not_entity"])
def test_unresolved_identity_cannot_assert_a_definitive_cik(status):
    assert has(_record(gold__entities__0__identity_status=status), f"{status}_cannot_assert_cik")


def test_ambiguous_identity_keeps_the_candidate_set():
    rec = _record(gold__entities__0__identity_status="ambiguous", gold__entities__0__candidate_ciks=[999001, 999002])
    rec["gold"]["support"] = {"supported": False, "reason": "ambiguous_scope", "dense_membership": "unverified", "xbrl_eligibility": "unverified", "evidence_refs": []}
    rec["gold"]["expected_action"] = "ask_clarification"
    rec["gold"]["execution_expectation"].update(mode="typed_draft", canonical_task=None, expected_status="needs_selection", allowed_routes=[],
                                                backend_budget={"dense": 0, "xbrl": 0, "provider": 0})
    assert errs(rec) == []


def test_duplicate_candidate_ciks_and_bad_role_rejected():
    assert has(_record(gold__entities__0__identity_status="ambiguous", gold__entities__0__candidate_ciks=[5, 5]), "duplicates")
    assert has(_record(gold__entities__0__role="competitor"), "role")


def test_a_peer_comparison_with_unresolved_operand_cannot_become_an_answer():
    rec = _record(gold__comparison={"present": True, "kind": "peer", "operand_entity_indices": [0], "operand_time_indices": [0], "unresolved_operand": True})
    assert has(rec, "unresolved_operand_cannot_be_answered")
    assert has(_record(gold__comparison={"present": True, "kind": "peer", "operand_entity_indices": [0], "operand_time_indices": [0],
                                         "unresolved_operand": False}), "peer_comparison_unsupported_in_initial_product")


def test_comparison_indices_and_presence_consistency():
    assert has(_record(gold__comparison={"present": True, "kind": "peer", "operand_entity_indices": [7], "operand_time_indices": [], "unresolved_operand": False}), "invalid_index")
    assert has(_record(gold__comparison={"present": False, "kind": "peer", "operand_entity_indices": [], "operand_time_indices": [], "unresolved_operand": False}), "present_kind_inconsistent")
    assert has(_record(gold__comparison={"present": True, "kind": "none", "operand_entity_indices": [], "operand_time_indices": [], "unresolved_operand": False}), "present_kind_inconsistent")


# ---- time semantics --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["relative", "calendar", "filing_date", "event_time", "unknown"])
def test_only_a_fiscal_label_or_mapping_may_assert_a_definite_fiscal_year(kind):
    assert has(_record(gold__times__0__kind=kind), "cannot_assert_fiscal_year")


# ---- support / unsupported-intent distinctions -----------------------------------------------------------------------------------------

def test_supported_flag_and_reason_must_agree():
    assert has(_record(gold__support={"supported": True, "reason": "advice", "dense_membership": "unverified", "xbrl_eligibility": "unverified", "evidence_refs": []}), "supported_reason_inconsistent")
    assert has(_record(gold__support={"supported": False, "reason": "supported", "dense_membership": "unverified", "xbrl_eligibility": "unverified", "evidence_refs": []}), "supported_reason_inconsistent")


def test_unsupported_request_cannot_be_expected_answered():
    rec = _record(gold__support={"supported": False, "reason": "unsupported_intent", "dense_membership": "unverified", "xbrl_eligibility": "unverified", "evidence_refs": []})
    assert has(rec, "unsupported_request_cannot_be_answered")


def test_derived_arithmetic_is_unsupported_and_advice_must_be_refused():
    assert has(_record(gold__intents=["fact", "derived"]), "derived_arithmetic_unsupported")
    assert has(_record(gold__intents=["advice"]), "advice_or_off_domain_requires_refuse_or_clarify")


# ---- tags / forms / catalogue hashes ---------------------------------------------------------------------------------------------------

def test_unsupported_tag_is_rejected_against_the_pinned_registry():
    assert has(_record(gold__tags__0__value="NotARegisteredTag"), "tag_not_in_registry")
    assert not has(_record(), "tag_not_in_registry")


def test_expected_hashes_are_enforced():
    assert has(_record(), "catalogue_hash: mismatch", expected_catalogue_hash="other")
    assert has(_record(), "tag_registry_hash: mismatch", expected_tag_registry_hash="other")
    assert errs(_record(), expected_catalogue_hash="cat-synth", expected_tag_registry_hash="tag-synth") == []


# ---- route / window consistency; source-only budget ------------------------------------------------------------------------------------

@pytest.mark.parametrize("fy", [2015, 2021])
def test_xbrl_task_outside_structured_window_is_rejected(fy):
    rec = _record()
    rec["gold"]["execution_expectation"]["canonical_task"]["period"]["fiscal_year"] = fy
    assert has(rec, "xbrl_requires_fiscal_year_2016_2020")


def test_route_must_match_task_kind_and_forbid_fallback():
    assert has(_record(gold__execution_expectation__allowed_routes=["dense"]), "xbrl_task_requires_only_structured_xbrl")
    assert has(_record(gold__execution_expectation__allowed_routes=["structured_xbrl", "dense"]), "xbrl_task_requires_only_structured_xbrl")
    assert has(_record(gold__execution_expectation__backend_budget={"dense": 1, "xbrl": 1, "provider": 0}), "structured_route_forbids_dense_fallback")
    assert has(_narrative(gold__execution_expectation__allowed_routes=["structured_xbrl"]), "narrative_task_requires_only_dense")
    assert has(_narrative(gold__execution_expectation__backend_budget={"dense": 1, "xbrl": 1, "provider": 1}), "dense_route_forbids_xbrl_calls")


def test_narrative_window_and_any_year_rules():
    rec = _narrative()
    rec["gold"]["execution_expectation"]["canonical_task"]["period"]["fiscal_year"] = 2021
    assert has(rec, "narrative_fiscal_year_outside_1993_2020")
    rec["gold"]["execution_expectation"]["canonical_task"]["period"] = {"mode": "any_available_year", "fiscal_year": 2019}
    assert has(rec, "any_year_forbids_fiscal_year")


def test_unsupported_form_in_canonical_task_is_rejected():
    rec = _record()
    rec["gold"]["execution_expectation"]["canonical_task"]["form"] = "10-Q"
    assert has(rec, "canonical_task.form")


@pytest.mark.parametrize("mode", ["source_only", "typed_draft", "invalid_transport"])
def test_non_executing_modes_must_have_zero_backend_budget(mode):
    rec = _record(gold__execution_expectation={"mode": mode, "canonical_task": None, "expected_status": "rejected", "allowed_routes": [],
                                               "backend_budget": {"dense": 0, "xbrl": 0, "provider": 1}, "scope_violation_allowed": False})
    assert has(rec, f"{mode}_must_be_zero")


def test_source_only_cannot_be_answered_or_carry_a_task():
    ex = {"mode": "source_only", "canonical_task": None, "expected_status": "answered", "allowed_routes": ["dense"],
          "backend_budget": {"dense": 0, "xbrl": 0, "provider": 0}, "scope_violation_allowed": False}
    assert has(_record(gold__execution_expectation=ex), "source_only_cannot_be_answered")
    ex2 = dict(ex, expected_status="needs_selection", canonical_task=_record()["gold"]["execution_expectation"]["canonical_task"])
    assert has(_record(gold__execution_expectation=ex2), "source_only_has_no_task")


def test_ready_and_answered_require_a_canonical_task_and_answered_requires_confirmed_mode():
    ex = {"mode": "typed_draft", "canonical_task": None, "expected_status": "ready", "allowed_routes": [],
          "backend_budget": {"dense": 0, "xbrl": 0, "provider": 0}, "scope_violation_allowed": False}
    assert has(_record(gold__execution_expectation=ex), "required_for_ready")
    ex3 = copy.deepcopy(_record()["gold"]["execution_expectation"])
    ex3["mode"] = "typed_draft"
    assert has(_record(gold__execution_expectation=ex3), "answered_requires_confirmed_mode")


# ---- provenance, permissions, blind exposure -------------------------------------------------------------------------------------------

def test_missing_source_permission_is_rejected():
    assert has(_record(provenance__license_or_consent_ref=""), "license_or_consent_ref")
    assert has(_record(provenance__pii_reviewed="yes"), "pii_reviewed")


def _blind(**over):
    rec = _record(split="blind", provenance__source_kind="consented_user", provenance__exposure="custodian_only")
    rec["provenance"]["license_or_consent_ref"] = "synthetic-fixture-consent"
    for k, v in over.items():
        node = rec
        ks = k.split("__")
        for x in ks[:-1]:
            node = node[x]
        node[ks[-1]] = v
    return rec


def test_blind_requirements():
    assert errs(_blind()) == []                                                      # structural control only; this is NOT a real blind record
    assert has(_blind(provenance__exposure="builder_seen"), "blind_requires_custodian_only")
    assert has(_blind(provenance__source_kind="synthetic_regression"), "blind_requires_human_source")
    assert has(_blind(provenance__pii_reviewed=False), "blind_requires_true")


def test_blind_gold_is_rejected_in_a_developer_path():
    assert any("blind_gold_present_in_developer_path" in e for e in ns.validate_dataset([_blind()], context="developer", known_tags=TAGS))
    assert not any("blind_gold_present" in e for e in ns.validate_dataset([_blind()], context="custodian", known_tags=TAGS))
    with pytest.raises(ValueError):
        ns.validate_dataset([], context="anything")


# ---- annotation ------------------------------------------------------------------------------------------------------------------------

def test_annotation_requires_two_distinct_annotators_and_independent_adjudicator():
    assert has(_record(annotation__annotator_ids=["a1"]), "need_two_distinct")
    assert has(_record(annotation__annotator_ids=["a1", "a1"]), "need_two_distinct")
    adj = _record(annotation__status="adjudicated", annotation__adjudicator_id=None, annotation__disagreements=["x"])
    assert has(adj, "adjudicated_requires_adjudicator")
    assert has(_record(annotation__status="adjudicated", annotation__adjudicator_id="a1", annotation__disagreements=["x"]), "adjudicator_must_differ")
    assert errs(_record(annotation__status="adjudicated", annotation__adjudicator_id="a3", annotation__disagreements=["x"])) == []
    assert has(_record(annotation__disagreements=["x"]), "agreed_with_disagreements")


def test_unresolved_records_are_not_scorable():
    assert ns.is_scorable(_record())
    assert not ns.is_scorable(_record(annotation__status="unresolved"))


# ---- dataset-level: uniqueness, leakage, JSONL, counting -------------------------------------------------------------------------------

def test_duplicate_sample_ids_and_split_leakage():
    a, b = _record(), _record(split="dev")
    errs_ = ns.validate_dataset([a, b], context="custodian", known_tags=TAGS)
    assert any("duplicate_of_0" in e for e in errs_)
    assert any("leakage: group_id='g-synth-1'" in e for e in errs_)
    assert any("leakage: semantic_family='fam-synth-1'" in e for e in errs_)
    c = _record(split="dev", sample_id="SYNTHETIC-SCHEMA-FIXTURE-2", group_id="g2", semantic_family="f2")
    assert ns.validate_dataset([a, c], context="custodian", known_tags=TAGS) == []
    assert ns.split_leakage([a, dict(c, participant_id="p-synth-1")], keys=("participant_id",))


def test_jsonl_rejects_duplicate_keys_nonfinite_trailing_and_non_objects():
    good = ns.loads_strict('{"a": 1}')
    assert good == {"a": 1}
    recs, e = ns.load_jsonl('{"a": 1, "a": 2}\n{"b": NaN}\n{"c": 1} {"d": 2}\n[1]\n\n{"ok": true}\n')
    assert recs == [{"ok": True}] and len(e) == 4


def test_pretty_printed_json_is_not_accepted_as_jsonl():
    import json
    _, e = ns.load_jsonl(json.dumps(_record(), indent=2))
    assert e


def test_unknown_missing_and_malformed_inputs_never_raise():
    assert has(dict(_record(), extra=1), "unknown_field")
    r = _record()
    del r["gold"]
    assert has(r, "missing_field")
    for junk in (None, 1, [], "x", {}, {"schema_version": ns.SCHEMA_VERSION}):
        assert ns.validate_record(junk)
    r2 = _record()
    r2["gold"] = []
    assert ns.validate_record(r2)
    r3 = _record()
    r3["gold"]["entities"] = "oops"
    assert ns.validate_record(r3)


def test_timestamps_and_timezone():
    assert has(_record(collected_at="2026-01-01T00:00:00"), "collected_at")
    assert has(_record(collected_at="2026-01-01T00:00:00-05:00"), "collected_at")
    assert has(_record(timezone="Not/AZone"), "timezone")
    assert has(_record(timezone="../etc"), "timezone")
    assert has(_record(as_of="yesterday"), "as_of")


def test_synthetic_fixtures_are_never_counted_as_natural():
    assert ns.count_independent_natural([_record(), _record()]) == 0
    assert ns.count_independent_natural([_record(split="dev")]) == 0      # synthetic_regression provenance
    assert ns.count_independent_natural([_record(provenance__source_kind="analyst")]) == 0          # split=regression is never natural
    assert ns.count_independent_natural([_blind(annotation__status="unresolved")]) == 0
    # The counter trusts declared provenance (custodian-verified in real use). This fixture is labeled human only to exercise the positive path.
    assert ns.count_independent_natural([_blind()]) == 1

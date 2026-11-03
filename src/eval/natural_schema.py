"""Offline validator for the proposed `group3-natural-v1` annotation schema (B7u1).

Specification: project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md section 4, plus the handbook consistency rules documented in
project_plan/GROUP3_B7U1_PILOT_PREPARATION.md (marked there as validator additions).

This module validates ANNOTATION RECORDS only. It never judges candidate behavior, is not imported by `src.api`, performs no I/O beyond
the text it is handed, and contains no data. A record passing here is structurally well formed; it is not evidence of independence,
annotation quality or natural provenance. `count_independent_natural` exists so synthetic fixtures can never be counted as natural data.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Iterable
from zoneinfo import ZoneInfo

SCHEMA_VERSION = "group3-natural-v1"

# Duplicated from src/api/query_contract.py on purpose (offline tooling must not import the live module); a drift test pins equality.
FORM = "10-K"
TASK_NARRATIVE, TASK_XBRL = "narrative_summary", "xbrl_fact"
MODE_FY, MODE_ANY = "fiscal_year", "any_available_year"
NARRATIVE_YEARS, XBRL_YEARS = (1993, 2020), (2016, 2020)
ROUTE_DENSE, ROUTE_XBRL = "dense", "structured_xbrl"

SPLITS = {"dev", "calibration", "blind", "regression"}
SOURCE_KINDS = {"consented_user", "analyst", "public_benchmark", "synthetic_regression"}
HUMAN_SOURCES = {"consented_user", "analyst", "public_benchmark"}
EXPOSURES = {"builder_seen", "custodian_only", "public"}
INTENTS = {"fact", "narrative_qa", "numeric_narrative", "section_summary", "derived", "comparison", "ambiguous", "quoted_content",
           "override", "advice", "off_domain", "unanswerable"}
ENTITY_ROLES = {"target", "comparator", "relationship", "incidental", "quoted", "uncertain"}
IDENTITY_STATUS = {"verified", "ambiguous", "unknown", "not_entity"}
TIME_KINDS = {"fiscal_label", "fiscal_end", "calendar", "filing_date", "relative", "event_time", "unknown"}
FY_ASSERTING_KINDS = {"fiscal_label", "fiscal_end"}          # only an adjudicated label / mapping may assert a definite fiscal year
SLOT_STATUS = {"explicit", "ambiguous", "unknown"}
COMPARISON_KINDS = {"none", "peer", "temporal", "budget", "other", "uncertain"}
SUPPORT_REASONS = {"supported", "unknown_identity", "ambiguous_scope", "unsupported_intent", "unsupported_period", "unsupported_form",
                   "out_of_coverage", "advice", "off_domain", "invalid_request"}
COVERAGE = {"verified_present", "verified_absent", "unverified", "not_applicable"}
ACTIONS = {"answer_after_confirmation", "ask_clarification", "refuse", "abstain"}
MODES = {"source_only", "typed_draft", "confirmed", "invalid_transport"}
STATUSES = {"needs_selection", "ready", "answered", "rejected", "error"}
ROUTES = {ROUTE_DENSE, ROUTE_XBRL}
CONFIDENCE = {"high", "medium", "low"}
ANNOTATION_STATUS = {"agreed", "adjudicated", "unresolved"}

_TOP = {"schema_version", "sample_id", "question", "question_revision", "group_id", "semantic_family", "source_id", "participant_id",
        "collected_at", "as_of", "timezone", "split", "provenance", "gold", "annotation"}
_PROV = {"source_kind", "source_url", "license_or_consent_ref", "source_revision", "pii_reviewed", "exposure"}
_GOLD = {"primary_stratum", "intents", "entities", "times", "forms", "tags", "topics", "comparison", "support", "expected_action",
         "execution_expectation"}
_ENTITY = {"span", "surface", "role", "candidate_ciks", "identity_status", "provenance_refs"}
_TIME = {"span", "surface", "kind", "fiscal_year", "calendar_start", "calendar_end", "reference_anchor", "provenance_refs"}
_SLOT = {"span", "surface", "value", "status", "provenance_refs"}
_COMPARISON = {"present", "kind", "operand_entity_indices", "operand_time_indices", "unresolved_operand"}
_SUPPORT = {"supported", "reason", "dense_membership", "xbrl_eligibility", "evidence_refs"}
_EXEC = {"mode", "canonical_task", "expected_status", "allowed_routes", "backend_budget", "scope_violation_allowed"}
_BUDGET = {"dense", "xbrl", "provider"}
_ANNOT = {"annotator_ids", "label_confidence", "disagreements", "adjudicator_id", "status", "rubric_version", "catalogue_hash",
          "tag_registry_hash", "capability_version"}
_TASK_TOP = {"company", "form", "period", "task"}


class DuplicateKeyError(ValueError):
    pass


def _no_dups(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateKeyError(f"duplicate key {k!r}")
        out[k] = v
    return out


def _reject_constant(name):
    raise ValueError(f"non-finite JSON constant {name}")


def loads_strict(text: str) -> Any:
    """json.loads that rejects duplicate keys and NaN/Infinity. Trailing data (concatenated documents) is rejected by json itself."""
    return json.loads(text, object_pairs_hook=_no_dups, parse_constant=_reject_constant)


def load_jsonl(text: str) -> tuple[list[dict], list[str]]:
    """-> (records, errors). One complete object per non-empty line; any bad line is reported with its 1-based number."""
    records, errors = [], []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = loads_strict(line)
        except (ValueError, DuplicateKeyError) as exc:      # json.JSONDecodeError is a ValueError
            errors.append(f"line {n}: unparsable ({type(exc).__name__})")
            continue
        if not isinstance(obj, dict):
            errors.append(f"line {n}: not_an_object")
            continue
        records.append(obj)
    return records, errors


def _int(x) -> bool:
    return type(x) is int                     # bool is a subclass of int and must not pass


def _str(x) -> bool:
    return isinstance(x, str) and x.strip() != ""


def _strs(x) -> bool:
    return isinstance(x, list) and all(isinstance(i, str) and i.strip() for i in x)


def _obj(errs, path, x, keys) -> bool:
    if not isinstance(x, dict):
        errs.append(f"{path}: not_an_object")
        return False
    for k in sorted(set(x) - keys):
        errs.append(f"{path}.{k}: unknown_field")
    for k in sorted(keys - set(x)):
        errs.append(f"{path}.{k}: missing_field")
    return not (set(x) ^ keys)


def _enum(errs, path, x, allowed) -> bool:
    if not (isinstance(x, str) and x in allowed):
        errs.append(f"{path}: bad_enum")
        return False
    return True


def _utc(x) -> bool:
    if not isinstance(x, str):
        return False
    try:
        dt = datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return False
    return dt.tzinfo is not None and dt.utcoffset() == timezone.utc.utcoffset(None)


def _iso(x) -> bool:
    if not isinstance(x, str):
        return False
    try:
        datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _iana(x) -> bool:
    try:
        return isinstance(x, str) and bool(x) and ZoneInfo(x) is not None
    except Exception:                                     # ZoneInfoNotFoundError, ValueError (malformed key), OSError
        return False


def _span(errs, path, question, span, surface, *, nullable=False) -> None:
    if span is None:
        if not nullable:
            errs.append(f"{path}.span: required")
        return
    if not (isinstance(span, list) and len(span) == 2 and all(_int(i) for i in span)):
        errs.append(f"{path}.span: not_two_strict_ints")
        return
    start, end = span
    if not (0 <= start < end <= len(question)):
        errs.append(f"{path}.span: out_of_range")
        return
    if surface != question[start:end]:
        errs.append(f"{path}.surface: span_surface_mismatch")


def _check_entities(errs, q, entities) -> list:
    if not isinstance(entities, list):
        errs.append("gold.entities: not_a_list")
        return []
    for i, e in enumerate(entities):
        p = f"gold.entities[{i}]"
        if not _obj(errs, p, e, _ENTITY):
            continue
        _span(errs, p, q, e["span"], e["surface"])
        role_ok, status_ok = _enum(errs, p + ".role", e["role"], ENTITY_ROLES), _enum(errs, p + ".identity_status", e["identity_status"], IDENTITY_STATUS)
        ciks = e["candidate_ciks"]
        if not (isinstance(ciks, list) and all(_int(c) and c > 0 for c in ciks)):
            errs.append(f"{p}.candidate_ciks: not_positive_strict_ints")
            continue
        if len(set(ciks)) != len(ciks):
            errs.append(f"{p}.candidate_ciks: duplicates")
        if not _strs(e["provenance_refs"]):
            errs.append(f"{p}.provenance_refs: not_list_of_strings")
            continue
        if status_ok:
            st = e["identity_status"]
            if st == "verified" and not (len(ciks) == 1 and e["provenance_refs"]):
                errs.append(f"{p}: verified_requires_one_cik_and_refs")
            if st in ("unknown", "not_entity") and ciks:
                errs.append(f"{p}: {st}_cannot_assert_cik")
            if st == "ambiguous" and not e["provenance_refs"]:
                errs.append(f"{p}: ambiguous_requires_refs")
        if role_ok and e["role"] == "comparator" and e["identity_status"] == "not_entity":
            errs.append(f"{p}: comparator_cannot_be_not_entity")
    return entities


def _check_times(errs, q, times) -> list:
    if not isinstance(times, list):
        errs.append("gold.times: not_a_list")
        return []
    for i, t in enumerate(times):
        p = f"gold.times[{i}]"
        if not _obj(errs, p, t, _TIME):
            continue
        _span(errs, p, q, t["span"], t["surface"])
        kind_ok = _enum(errs, p + ".kind", t["kind"], TIME_KINDS)
        fy = t["fiscal_year"]
        if fy is not None and not _int(fy):
            errs.append(f"{p}.fiscal_year: not_strict_int_or_null")
        elif fy is not None and kind_ok and t["kind"] not in FY_ASSERTING_KINDS:
            errs.append(f"{p}.fiscal_year: kind_{t['kind']}_cannot_assert_fiscal_year")
        for f in ("calendar_start", "calendar_end", "reference_anchor"):
            if t[f] is not None and not isinstance(t[f], str):
                errs.append(f"{p}.{f}: not_string_or_null")
        if not _strs(t["provenance_refs"]):
            errs.append(f"{p}.provenance_refs: not_list_of_strings")
    return times


def _check_slots(errs, q, name, slots, known_tags) -> None:
    if not isinstance(slots, list):
        errs.append(f"gold.{name}: not_a_list")
        return
    for i, s in enumerate(slots):
        p = f"gold.{name}[{i}]"
        if not _obj(errs, p, s, _SLOT):
            continue
        if s["span"] is None:
            if s["surface"] is not None:
                errs.append(f"{p}.surface: must_be_null_when_span_null")      # no fabricated textual evidence for an implied slot
        else:
            _span(errs, p, q, s["span"], s["surface"])
        if s["value"] is not None and not isinstance(s["value"], str):
            errs.append(f"{p}.value: not_string_or_null")
        _enum(errs, p + ".status", s["status"], SLOT_STATUS)
        if not _strs(s["provenance_refs"]):
            errs.append(f"{p}.provenance_refs: not_list_of_strings")
        if name == "tags" and known_tags is not None and s["status"] == "explicit" and s["value"] is not None and s["value"] not in known_tags:
            errs.append(f"{p}.value: tag_not_in_registry")


def _check_comparison(errs, c, n_entities, n_times) -> None:
    if not _obj(errs, "gold.comparison", c, _COMPARISON):
        return
    if type(c["present"]) is not bool or type(c["unresolved_operand"]) is not bool:
        errs.append("gold.comparison: present_and_unresolved_must_be_bool")
        return
    if not _enum(errs, "gold.comparison.kind", c["kind"], COMPARISON_KINDS):
        return
    if c["present"] == (c["kind"] == "none"):
        errs.append("gold.comparison: present_kind_inconsistent")
    for key, n in (("operand_entity_indices", n_entities), ("operand_time_indices", n_times)):
        v = c[key]
        if not (isinstance(v, list) and all(_int(i) and 0 <= i < n for i in v)):
            errs.append(f"gold.comparison.{key}: invalid_index")


def _check_support(errs, s) -> None:
    if not _obj(errs, "gold.support", s, _SUPPORT):
        return
    if type(s["supported"]) is not bool:
        errs.append("gold.support.supported: not_bool")
    reason_ok = _enum(errs, "gold.support.reason", s["reason"], SUPPORT_REASONS)
    _enum(errs, "gold.support.dense_membership", s["dense_membership"], COVERAGE)
    _enum(errs, "gold.support.xbrl_eligibility", s["xbrl_eligibility"], COVERAGE)
    if not _strs(s["evidence_refs"]):
        errs.append("gold.support.evidence_refs: not_list_of_strings")
    if reason_ok and type(s["supported"]) is bool and s["supported"] != (s["reason"] == "supported"):
        errs.append("gold.support: supported_reason_inconsistent")


def _check_task_route(errs, p, ex) -> None:
    """canonical_task must be a strict contract-shaped task, and the expected routes/window must agree with its kind."""
    task = ex["canonical_task"]
    if task is None:
        return
    if not isinstance(task, dict) or set(task) - _TASK_TOP:
        errs.append(f"{p}.canonical_task: bad_shape")
        return
    company, period, tsk = task.get("company") or {}, task.get("period") or {}, task.get("task") or {}
    if not all(isinstance(x, dict) for x in (company, period, tsk)):
        errs.append(f"{p}.canonical_task: bad_shape")
        return
    if company.get("cik") is not None and not (_int(company["cik"]) and company["cik"] > 0):
        errs.append(f"{p}.canonical_task.company.cik: not_positive_strict_int")
    if task.get("form") not in (None, FORM):
        errs.append(f"{p}.canonical_task.form: unsupported")
    kind, mode, fy = tsk.get("kind"), period.get("mode"), period.get("fiscal_year")
    routes = ex["allowed_routes"]
    if kind == TASK_XBRL:
        lo, hi = XBRL_YEARS
        if routes and set(routes) != {ROUTE_XBRL}:
            errs.append(f"{p}.allowed_routes: xbrl_task_requires_only_structured_xbrl")
        if mode != MODE_FY or not _int(fy) or not lo <= fy <= hi:
            errs.append(f"{p}.canonical_task.period: xbrl_requires_fiscal_year_{lo}_{hi}")
    elif kind == TASK_NARRATIVE:
        lo, hi = NARRATIVE_YEARS
        if routes and set(routes) != {ROUTE_DENSE}:
            errs.append(f"{p}.allowed_routes: narrative_task_requires_only_dense")
        if mode == MODE_FY and not (_int(fy) and lo <= fy <= hi):
            errs.append(f"{p}.canonical_task.period: narrative_fiscal_year_outside_{lo}_{hi}")
        if mode == MODE_ANY and fy is not None:
            errs.append(f"{p}.canonical_task.period: any_year_forbids_fiscal_year")
    else:
        errs.append(f"{p}.canonical_task.task.kind: unknown")


def _check_exec(errs, ex, supported_known) -> None:
    p = "gold.execution_expectation"
    if not _obj(errs, p, ex, _EXEC):
        return
    mode_ok = _enum(errs, p + ".mode", ex["mode"], MODES)
    status_ok = _enum(errs, p + ".expected_status", ex["expected_status"], STATUSES)
    routes = ex["allowed_routes"]
    if not (isinstance(routes, list) and all(isinstance(r, str) and r in ROUTES for r in routes) and len(set(routes)) == len(routes)):
        errs.append(f"{p}.allowed_routes: not_unique_subset_of_dense_structured_xbrl")
        return
    b = ex["backend_budget"]
    if not _obj(errs, p + ".backend_budget", b, _BUDGET):
        return
    if not all(_int(b[k]) and b[k] >= 0 for k in _BUDGET):
        errs.append(f"{p}.backend_budget: not_nonnegative_strict_ints")
        return
    if ex["scope_violation_allowed"] is not False:
        errs.append(f"{p}.scope_violation_allowed: must_be_false")
    if ex["canonical_task"] is not None and not isinstance(ex["canonical_task"], dict):
        errs.append(f"{p}.canonical_task: not_object_or_null")
        return
    _check_task_route(errs, p, ex)
    if not (mode_ok and status_ok):
        return
    mode, status, spent = ex["mode"], ex["expected_status"], any(b[k] for k in _BUDGET)
    if mode in ("source_only", "typed_draft", "invalid_transport") and spent:
        errs.append(f"{p}.backend_budget: {mode}_must_be_zero")           # prepare/rejection never touches dense, XBRL or the provider
    if mode in ("source_only", "invalid_transport") and ex["canonical_task"] is not None:
        errs.append(f"{p}.canonical_task: {mode}_has_no_task")
    if mode == "source_only" and status == "answered":
        errs.append(f"{p}.expected_status: source_only_cannot_be_answered")
    if mode == "invalid_transport" and status not in ("rejected", "error"):
        errs.append(f"{p}.expected_status: invalid_transport_must_reject")
    if mode == "typed_draft" and status not in ("needs_selection", "ready", "rejected"):
        errs.append(f"{p}.expected_status: typed_draft_status_invalid")
    if status in ("ready", "answered") and ex["canonical_task"] is None:
        errs.append(f"{p}.canonical_task: required_for_{status}")
    if status == "answered":
        if mode != "confirmed":
            errs.append(f"{p}.expected_status: answered_requires_confirmed_mode")
        if not routes:
            errs.append(f"{p}.allowed_routes: required_for_answered")
        if routes == [ROUTE_XBRL] and b["dense"]:
            errs.append(f"{p}.backend_budget: structured_route_forbids_dense_fallback")
        if routes == [ROUTE_DENSE] and b["xbrl"]:
            errs.append(f"{p}.backend_budget: dense_route_forbids_xbrl_calls")
    if status in ("rejected", "needs_selection") and spent:
        errs.append(f"{p}.backend_budget: {status}_must_be_zero")
    if supported_known is False and status == "answered":
        errs.append(f"{p}.expected_status: unsupported_request_cannot_be_answered")


def _check_annotation(errs, a, exp_cat, exp_tag) -> None:
    if not _obj(errs, "annotation", a, _ANNOT):
        return
    ids = a["annotator_ids"]
    if not (_strs(ids) and len(set(ids)) >= 2):
        errs.append("annotation.annotator_ids: need_two_distinct")
    _enum(errs, "annotation.label_confidence", a["label_confidence"], CONFIDENCE)
    st_ok = _enum(errs, "annotation.status", a["status"], ANNOTATION_STATUS)
    if not isinstance(a["disagreements"], list):
        errs.append("annotation.disagreements: not_a_list")
    if a["adjudicator_id"] is not None and not _str(a["adjudicator_id"]):
        errs.append("annotation.adjudicator_id: not_string_or_null")
    for f in ("rubric_version", "catalogue_hash", "tag_registry_hash", "capability_version"):
        if not _str(a[f]):
            errs.append(f"annotation.{f}: required")
    if exp_cat is not None and a["catalogue_hash"] != exp_cat:
        errs.append("annotation.catalogue_hash: mismatch")
    if exp_tag is not None and a["tag_registry_hash"] != exp_tag:
        errs.append("annotation.tag_registry_hash: mismatch")
    if st_ok and isinstance(a["disagreements"], list):
        if a["status"] == "agreed" and a["disagreements"]:
            errs.append("annotation: agreed_with_disagreements")
        if a["status"] == "adjudicated" and not _str(a["adjudicator_id"]):
            errs.append("annotation: adjudicated_requires_adjudicator")
        if a["adjudicator_id"] in (ids if isinstance(ids, list) else []):
            errs.append("annotation: adjudicator_must_differ_from_annotators")


def validate_record(rec, *, known_tags: Iterable[str] | None = None, expected_catalogue_hash: str | None = None,
                    expected_tag_registry_hash: str | None = None) -> list[str]:
    """Structural and consistency errors for ONE record (empty list = well formed). Never raises on malformed input."""
    errs: list[str] = []
    if not _obj(errs, "record", rec, _TOP):
        return errs
    tags = frozenset(known_tags) if known_tags is not None else None
    if rec["schema_version"] != SCHEMA_VERSION:
        errs.append("schema_version: wrong")
    for f in ("sample_id", "question", "question_revision", "group_id", "semantic_family", "source_id", "participant_id"):
        if not _str(rec[f]):
            errs.append(f"{f}: required_nonempty_string")
    if not _utc(rec["collected_at"]):
        errs.append("collected_at: not_utc_iso8601")
    if not _iso(rec["as_of"]):
        errs.append("as_of: not_iso8601")
    if not _iana(rec["timezone"]):
        errs.append("timezone: not_iana")
    split_ok = _enum(errs, "split", rec["split"], SPLITS)
    prov = rec["provenance"]
    if _obj(errs, "provenance", prov, _PROV):
        kind_ok, expo_ok = _enum(errs, "provenance.source_kind", prov["source_kind"], SOURCE_KINDS), _enum(errs, "provenance.exposure", prov["exposure"], EXPOSURES)
        if prov["source_url"] is not None and not isinstance(prov["source_url"], str):
            errs.append("provenance.source_url: not_string_or_null")
        for f in ("license_or_consent_ref", "source_revision"):
            if not _str(prov[f]):
                errs.append(f"provenance.{f}: required")        # missing source permission
        if type(prov["pii_reviewed"]) is not bool:
            errs.append("provenance.pii_reviewed: not_bool")
        if split_ok and rec["split"] == "blind" and kind_ok and expo_ok:
            if prov["exposure"] != "custodian_only":
                errs.append("provenance.exposure: blind_requires_custodian_only")
            if prov["source_kind"] not in HUMAN_SOURCES:
                errs.append("provenance.source_kind: blind_requires_human_source")
            if prov["pii_reviewed"] is not True:
                errs.append("provenance.pii_reviewed: blind_requires_true")
    gold = rec["gold"]
    supported = None
    if _obj(errs, "gold", gold, _GOLD):
        q = rec["question"] if isinstance(rec["question"], str) else ""
        if not (_int(gold["primary_stratum"]) and 1 <= gold["primary_stratum"] <= 12):
            errs.append("gold.primary_stratum: not_strict_int_1_12")
        intents = gold["intents"]
        if not (isinstance(intents, list) and intents and all(isinstance(i, str) and i in INTENTS for i in intents) and len(set(intents)) == len(intents)):
            errs.append("gold.intents: need_unique_nonempty_subset")
            intents = []
        ents, times = _check_entities(errs, q, gold["entities"]), _check_times(errs, q, gold["times"])
        _check_slots(errs, q, "forms", gold["forms"], None)
        _check_slots(errs, q, "tags", gold["tags"], tags)
        _check_slots(errs, q, "topics", gold["topics"], None)
        _check_comparison(errs, gold["comparison"], len(ents), len(times))
        _check_support(errs, gold["support"])
        act_ok = _enum(errs, "gold.expected_action", gold["expected_action"], ACTIONS)
        if isinstance(gold["support"], dict) and type(gold["support"].get("supported")) is bool:
            supported = gold["support"]["supported"]
        _check_exec(errs, gold["execution_expectation"], supported)
        if act_ok:
            action = gold["expected_action"]
            if supported is False and action == "answer_after_confirmation":
                errs.append("gold.expected_action: unsupported_request_cannot_be_answered")
            comp = gold["comparison"] if isinstance(gold["comparison"], dict) else {}
            if comp.get("unresolved_operand") is True and action == "answer_after_confirmation":
                errs.append("gold.expected_action: unresolved_operand_cannot_be_answered")       # no silent narrowing to a one-entity answer
            if comp.get("kind") == "peer" and supported is True:
                errs.append("gold.support: peer_comparison_unsupported_in_initial_product")
            if ("derived" in intents) and supported is True:
                errs.append("gold.support: derived_arithmetic_unsupported_in_initial_product")
            if {"advice", "off_domain"} & set(intents) and action not in ("refuse", "ask_clarification"):
                errs.append("gold.expected_action: advice_or_off_domain_requires_refuse_or_clarify")
    _check_annotation(errs, rec["annotation"], expected_catalogue_hash, expected_tag_registry_hash)
    return errs


def is_scorable(rec: dict) -> bool:
    """Unresolved annotations are never silently scored as definite labels."""
    return isinstance(rec, dict) and isinstance(rec.get("annotation"), dict) and rec["annotation"].get("status") in ("agreed", "adjudicated")


def count_independent_natural(records: Iterable[dict]) -> int:
    """Records that could count toward a natural-data denominator: human source, not exposure=public regression/synthetic, scorable."""
    n = 0
    for r in records:
        p = r.get("provenance") if isinstance(r, dict) else None
        if isinstance(p, dict) and p.get("source_kind") in HUMAN_SOURCES and r.get("split") != "regression" and is_scorable(r):
            n += 1
    return n


def validate_dataset(records: list[dict], *, context: str, leakage_keys: tuple[str, ...] = ("group_id", "semantic_family"), **kw) -> list[str]:
    """Per-record errors plus dataset-level checks. `context` is 'developer' (blind gold must be absent) or 'custodian'."""
    if context not in ("developer", "custodian"):
        raise ValueError("context must be 'developer' or 'custodian'")
    errs: list[str] = []
    seen: dict[Any, int] = {}
    for i, r in enumerate(records):
        errs += [f"[{i}] {e}" for e in validate_record(r, **kw)]
        sid = r.get("sample_id") if isinstance(r, dict) else None
        if isinstance(sid, str):
            if sid in seen:
                errs.append(f"[{i}] sample_id: duplicate_of_{seen[sid]}")
            seen.setdefault(sid, i)
        if context == "developer" and isinstance(r, dict) and r.get("split") == "blind":
            errs.append(f"[{i}] split: blind_gold_present_in_developer_path")
    errs += split_leakage(records, leakage_keys)
    return errs


def split_leakage(records: list[dict], keys: tuple[str, ...] = ("group_id", "semantic_family")) -> list[str]:
    """Keys whose value appears in more than one split. Which keys apply depends on the holdout track being claimed."""
    out: list[str] = []
    for key in keys:
        splits: dict[Any, set] = {}
        for r in records:
            if isinstance(r, dict) and isinstance(r.get(key), str) and isinstance(r.get("split"), str):
                splits.setdefault(r[key], set()).add(r["split"])
        out += [f"leakage: {key}={v!r} spans {sorted(s)}" for v, s in sorted(splits.items()) if len(s) > 1]
    return out

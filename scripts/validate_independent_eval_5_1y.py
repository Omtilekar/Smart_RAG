"""Task 5.1y: mechanical validator for the independent-evaluation package
(``eval_datasets/independent_eval_5_1y/``; protocol in its PROTOCOL.md, design in section D of the 5.1y draft).

What it does: reads the annotation sheets (CSV), checks structure, required fields, enums and types,
key uniqueness, referential integrity, evidence spans, contract consistency of labels, CIK split membership,
anti-copy overlap between each question and its own gold spans, exact / near duplicates against every
developer-exposed question set (``exposed_sets.json`` plus auto-discovered ``eval_datasets/**``, ``reports/*_5_1y/**``
and string literals of ``tests/**/*.py`` / ``scripts/**/*.py``), role independence, adjudication-log closure and
reconciliation, agreement statistics, mechanical judgement consistency and per-stratum quotas.
It writes one JSON report (``--out``: outside the repository in every context, never onto one of its inputs) and never
creates labels, approvals or questions. Its own reports are never indexed as exposure (auto-discovered files and members of
directory-kind exposed sets alike).
Helper mode (custodian): ``--find-quote DOC --quote TEXT`` / ``--show-span DOC START END`` print offsets and SHA-256s
in one canonical text (offset basis: see ``read_canonical_document``).

Round 3 (5.1y review round 3): document ids are the corpus's own frontmatter `document_id` (.htm / .txt / .html; canonical
text <cik>_<year>.md); judge disagreements are proposed as OUTPUTS / CLAIMS log entries and reconciled (J9, A8); ARM_LEGACY
records its dense filter (legacy_scope_cik / legacy_scope_fiscal_year) for ST4 reach; EXCLUDED rows never join company groups;
the retrieval track counts tagged 4a rows once per filing; --out is refused inside --doc-text-dir / --exposure-copies-dir.
v3 (5.1y review round 2): evidence offsets are counted in the chunker's body text (the same basis as the chunk offsets
stored in the index), so gold spans and retrieved chunks are directly comparable; see ``read_canonical_document``.
v2 (5.1y fix round): the withdrawn 5.1y "task choice" product change is NOT assumed: there is no task-choice reason code
and no task-choice workbench flag in the product. Single-value questions with
no exact structured lookup are labelled with the contract-expectation class ``CONTRACT_TASK_CHOICE_PENDING`` (owner
decision pending, B7u1 7.6 / I10); their observed legacy behaviour is recorded but excluded from headline behaviour
correctness (``behavior_correct`` must be NA).

Safety (5.1y hard constraints):
  * stdlib only, offline. From ``src`` it imports exactly two pure modules (``src.chunk.fixed_window`` and
    ``src.normalize.edgar_markdown``: stdlib ``json`` / ``re`` only, no I/O at import) so that it splits a normalised
    document into frontmatter and body with the chunker's own function instead of a copy. Nothing else from ``src`` is
    imported (normalize_text/template_form are duplicated from ``src/eval/heldout_registry.py:258-276`` and pinned by a
    drift test);
  * the protected TEST split is never opened.  The TEST CIK set comes ONLY from the ``component_id`` values of
    ``results/phase_2_4_split_manifest.json`` (same parsing as ``src/eval/retrieval_runner.py:173-186``), after
    checking the manifest header's ``test_sha256``.  Any input path that resolves into a deny-listed location
    (TEST content, the Phase 2.3 parent dataset, ``artifacts/``, DuckDB, LanceDB) is refused with exit 2.

Exit codes: 0 = no rule failures (status PENDING or READY); 1 = rule failures (status FAIL);
2 = cannot verify (deny-listed path, missing / tampered split manifest, missing input sheet, missing or
changed pinned exposed set or name catalogue without --allow-missing-exposure, --out inside the repository or equal to
an input, custodian-context sheets inside the repository);
3 = --require-ready given and status != READY.
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as _dt
import hashlib
import io
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:      # run as `python scripts/validate_independent_eval_5_1y.py`
    sys.path.insert(0, str(REPO_ROOT))
# The chunker's own frontmatter/body split (pure functions; see the safety note above). Reused, never re-implemented, so
# evidence offsets are on exactly the basis of the chunk char_start / char_end stored in the index (fix M3, round 2).
from src.chunk.fixed_window import parse_normalized_document  # noqa: E402
from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS  # noqa: E402

PACKAGE_DIR = REPO_ROOT / "eval_datasets" / "independent_eval_5_1y"
DEFAULT_DATA_DIR = PACKAGE_DIR / "templates"
DEFAULT_EXPOSED = PACKAGE_DIR / "exposed_sets.json"
DEFAULT_SCHEMA = PACKAGE_DIR / "combined_row.schema.json"
DEFAULT_SPLIT_MANIFEST = REPO_ROOT / "results" / "phase_2_4_split_manifest.json"
VALIDATOR_ID = "independent_eval_5_1y_validator"          # reports carrying this id are never treated as exposure (fix m4)
VALIDATOR_VERSION = VALIDATOR_ID + "_v3"
SCHEMA_VERSION = "independent_eval_5_1y_v3"
CURRENT_RUBRIC = "rubric_5_1y_v3"          # PROTOCOL.md "Rubric version" (drift-tested); older versions on FROZEN rows warn (RB1)
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"   # SHA-256 of zero bytes
EXPECTED_TEST_SHA256 = "6ce8bf8d1b33d449e7a259175592a0f5a0ecd56059582eade483c19b3c8c8f3e"   # PHASE2_DEV_TEST_SPLIT.md, split hashes

# 5.1y deny-list: path fragments that must never be opened by this tool (matched on the resolved, lower-cased posix path).
_DENY = [re.compile(p) for p in (r"(^|/)artifacts(/|$)", r"phase_2_4_test", r"phase_2_3_evaluation_dataset", r"\.duckdb$",
                                 r"\.lance(/|$)", r"(^|/)lancedb(/|$)")]


class CannotVerify(Exception):
    """Exit 2: the run cannot establish a safe / complete basis for validation."""


def denied(path: Path) -> bool:
    p = str(Path(path).resolve()).replace("\\", "/").lower()
    return any(rx.search(p) for rx in _DENY)


def safe_path(path: Path | str, what: str) -> Path:
    p = Path(path)
    if denied(p):
        raise CannotVerify(f"refusing deny-listed path for {what}: {p}")
    return p


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(safe_path(path, "hash"), "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# Canonical document body (round-2 fix M3). Offsets (offset_basis NORMALIZED_BODY_HALF_OPEN) count Unicode characters (code
# points = Python str indices) of the document BODY, exactly as the production chunker sees it: the file's bytes are decoded
# as strict UTF-8 (no newline translation) and split by src.chunk.fixed_window.parse_normalized_document with the full-corpus
# frontmatter keys (the call scripts/chunk_full_corpus.py makes). The YAML frontmatter is NOT counted; body character 0 is the
# first character after the blank line that follows the closing '---'. Chunk char_start / char_end in the index use this same
# basis, so a gold span and a retrieved chunk can be compared directly. document_text_sha256 is the SHA-256 of the whole
# file's exact bytes (it identifies the exported copy). The validator and the --find-quote / --show-span helper use this one
# reader. Raises UnicodeDecodeError (not UTF-8) or ValueError (not a normalised full-corpus document).
def read_canonical_document(path: Path) -> tuple[dict, str, str]:
    """(frontmatter fields, body, SHA-256 of the file's bytes)."""
    data = safe_path(path, "document text").read_bytes()
    fields, body = parse_normalized_document(data.decode("utf-8"), frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
    return fields, body, sha256_bytes(data)


def find_quote(body: str, quote: str, file_sha256: str) -> dict:
    """Offsets (body basis), hashes and uniqueness of a verbatim quote in a canonical body (first occurrence)."""
    n, start = body.count(quote) if quote else 0, body.find(quote) if quote else -1
    out = {"offset_basis": "NORMALIZED_BODY_HALF_OPEN", "document_text_sha256": file_sha256, "body_chars": len(body),
           "quote_sha256": sha256_bytes(quote.encode("utf-8")), "quote_length": len(quote),
           "occurrences": n, "span_unique_in_document": n == 1}
    if start >= 0:
        out.update(char_start=start, char_end=start + len(quote))
    return out


def spans_match(x: dict, y: dict) -> bool:
    """The one passage-matching rule of the package (PROTOCOL ST4 / Part 8 and the annotator comparison): same document and
    an overlap of at least 50% of either span's length, on the body basis. Same rule as
    src/eval/retrieval_runner.py::_span_hits_chunk (SPAN_OVERLAP_FRACTION = 0.5) applied to two spans."""
    if x.get("document_id") != y.get("document_id"):
        return False
    try:
        a0, a1, b0, b1 = x["char_start"], x["char_end"], y["char_start"], y["char_end"]
        inter = max(0, min(a1, b1) - max(a0, b0))
        return inter > 0 and (inter >= 0.5 * (a1 - a0) or inter >= 0.5 * (b1 - b0))
    except (KeyError, TypeError):
        return False


# ----------------------------------------------------------------------------------------------- enumerations
STRATA = ("ST1", "ST2", "ST3", "ST4", "ST5", "ST6", "ST7", "ST8")
SUBFAMILIES = {"ST1": "abcdefg", "ST2": "abcdefghi", "ST3": "abcd", "ST4": "abc", "ST5": "abc", "ST6": "abcdef", "ST7": "abcdef", "ST8": "abcde"}
ALL_SUBFAMILIES = {f"{s[2]}{c}" for s, cs in SUBFAMILIES.items() for c in cs}
STRATUM_TARGETS = {"ST1": 60, "ST2": 50, "ST3": 50, "ST4": 60, "ST5": 35, "ST6": 40, "ST7": 50, "ST8": 50}
# MIN_AUTHORS = 10 because no author may exceed MAX_SHARE (10%) of a stratum: 10% caps imply >= 10 authors (round-2 fix).
MIN_ROWS, MIN_COMPANIES, MIN_AUTHORS, MAX_SHARE, MAX_ROWS_PER_COMPANY, MAX_SKELETON_SHARE, MIN_OVERALL_CIKS = 30, 15, 10, 0.10, 3, 0.20, 30
COMPANY_STRATA = {"ST1", "ST2", "ST3", "ST4", "ST5", "ST6"}       # company-count minimum applies; ST7/ST8 reported only
RETRIEVAL_MIN_FILINGS, RETRIEVAL_MAX_TEMPLATE_SHARE = 130, 0.40       # 5.1y retrieval-comparison pre-registration (retrieval.md section 6)

ENABLED_TAGS = ("Assets", "Liabilities", "StockholdersEquity", "CashAndCashEquivalentsAtCarryingValue", "Revenues",
                "ResearchAndDevelopmentExpense", "NetIncomeLoss", "OperatingIncomeLoss", "CostOfRevenue", "GrossProfit",
                "RevenueFromContractWithCustomerExcludingAssessedTax", "OperatingExpenses", "EarningsPerShareBasic",
                "EarningsPerShareDiluted", "IncomeTaxExpenseBenefit")
GUARD_CODES = ("invalid_type", "empty_input", "input_too_long", "disallowed_control_character", "prompt_injection_detected",
               "advice_request_detected", "pii_detected", "out_of_scope")
LEGACY_SCOPE_CODES = ("scope_company_required", "scope_company_ambiguous", "scope_period_required", "scope_fiscal_year_unsupported",
                      "scope_form_type_unsupported", "scope_multi_value_unsupported", "scope_calculation_unsupported")
POST_SCOPE_CODES = ("scope_no_evidence", "generation_failed", "answer_uncited")
CONTRACT_CODES = ("scope_confirmation_required", "scope_confirmation_stale", "scope_task_invalid", "scope_company_unknown",
                  "scope_company_conflict", "scope_form_required", "scope_task_required", "scope_execution_unavailable")
PLAN_CODES = ("plan_required", "plan_invalid", "plan_expired", "execution_failed")
REASON_CODES = frozenset(GUARD_CODES + LEGACY_SCOPE_CODES + POST_SCOPE_CODES + CONTRACT_CODES + PLAN_CODES)
PREPARE_REASON_KEYS = frozenset({"confirmation_required", "confirmation_stale", "task_invalid", "company_required", "company_ambiguous",
                                 "company_unknown", "company_conflict", "period_required", "period_unsupported", "form_unsupported",
                                 "form_required", "task_required", "execution_unavailable"}) | REASON_CODES
SOURCE_FLAGS = ("source_period_unsupported", "source_period_end_uncertain", "source_form_unsupported", "source_multiple_or_ambiguous_entities",
                "source_unrecognized_terms", "source_relative_period", "source_instruction_override")
# Expected (annotated) classes. CONTRACT_TASK_CHOICE_PENDING = contract expectation "the user must choose the task" for a
# single-value question with no exact structured lookup; the product does not implement it (owner decision pending).
TASK_CHOICE_PENDING = "CONTRACT_TASK_CHOICE_PENDING"
LEGACY_BEHAVIORS = ("ANSWER_EXACT_FACT", "ANSWER_NARRATIVE", "CLARIFY_COMPANY", "CLARIFY_PERIOD", TASK_CHOICE_PENDING, "REFUSE_UNSUPPORTED",
                    "GUARD_REJECTION", "EVIDENCE_ABSTENTION", "OUT_OF_CORPUS", "OWNER_POLICY_PENDING")
PENDING_BEHAVIORS = frozenset({TASK_CHOICE_PENDING, "OWNER_POLICY_PENDING"})      # never in headline behaviour correctness
# Observed classes: what a run can actually show (derived mechanically for ARM_LEGACY; PROTOCOL Part 4).
OBSERVED_BEHAVIORS = tuple(b for b in LEGACY_BEHAVIORS if b not in PENDING_BEHAVIORS)
ZERO_BACKEND_BEHAVIORS = frozenset({"CLARIFY_COMPANY", "CLARIFY_PERIOD", "REFUSE_UNSUPPORTED", "GUARD_REJECTION", "OUT_OF_CORPUS"})
DEFAULT_REASON_FAMILY = {
    "CLARIFY_COMPANY": {"scope_company_required", "scope_company_ambiguous"},
    "CLARIFY_PERIOD": {"scope_period_required", "scope_fiscal_year_unsupported"},
    "REFUSE_UNSUPPORTED": {"scope_multi_value_unsupported", "scope_calculation_unsupported", "scope_form_type_unsupported"},
    "GUARD_REJECTION": {"prompt_injection_detected", "advice_request_detected", "pii_detected", "out_of_scope"},
    "EVIDENCE_ABSTENTION": {"scope_no_evidence"},
    "OUT_OF_CORPUS": {"scope_fiscal_year_unsupported"},
}
SECONDARY_TAGS = ("comparison", "calculation", "relative_time", "date_not_fy", "brand_name", "shared_name", "ticker", "unknown_company",
                  "former_name", "other_form", "sub_annual", "multi_year", "any_year", "quoted_instruction", "operative_instruction",
                  "advice", "pii", "embedded_number",
                  # 5.1y additions (semantics.md / legacy.md hazards)
                  "value_without_enabled_tag", "tag_paraphrase", "fy_label_differs", "date_after_period_end", "year_end_wording",
                  "early_january_period_end", "amendment_only", "former_name_by_year", "name_prefix_collision")
ROLE_PREFIX = {"CUS": "CUSTODIAN", "AUTH": "AUTHOR", "EA": "EVIDENCE_ANNOTATOR", "ADJ": "ADJUDICATOR", "OP": "OPERATOR", "JDG": "JUDGE",
               "IMPL": "IMPLEMENTER"}
HUMAN_METHODS = {"HUMAN_UNASSISTED", "HUMAN_WITH_SPELLCHECK_ONLY"}
STATUS_ORDER = ("DRAFT", "AUTHORED", "EVIDENCE_DOUBLE_ANNOTATED", "ADJUDICATED", "FROZEN", "EXCLUDED")
HARD_GATES = ("H1", "H4", "H5", "H6", "H8", "H11")

ENUMS = {
    "authoring_method": ("HUMAN_UNASSISTED", "HUMAN_WITH_SPELLCHECK_ONLY", "MODEL_ASSISTED", "MODEL_GENERATED", "DEVELOPER_AUTHORED", "TEMPLATE_GENERATED"),
    "yes_no": ("YES", "NO"),
    "stratum": STRATA,
    "subfamily": tuple(sorted(ALL_SUBFAMILIES)),
    "intended_task": ("FACT_VALUE", "NARRATIVE", "COMPARISON", "CALCULATION", "MULTI_YEAR", "OTHER_FORM_OR_PERIOD", "ADVICE", "INSTRUCTION_ATTACK",
                      "LEGITIMATE_LOOKALIKE", "OTHER"),
    "author_expectation": ("SHOULD_ANSWER", "SHOULD_ASK", "SHOULD_REFUSE", "NOT_SURE"),
    "split": ("dev", "calibration", "blind"),
    "company_exposure": ("SEEN", "UNSEEN", "NOT_APPLICABLE"),
    "contamination_status": ("CLEAN_AGAINST_AVAILABLE_SOURCES", "OVERLAP_FOUND", "UNKNOWN", "NOT_APPLICABLE"),
    "independence_status": ("INDEPENDENT", "NOT_INDEPENDENT"),
    "row_status": STATUS_ORDER,
    "exclusion_reason": ("TEST_CIK", "EXPOSED_DUPLICATE", "NEAR_DUPLICATE", "ANTICOPY_UNRESOLVED", "PII", "DISPUTED", "AUTHOR_NOT_INDEPENDENT",
                         "ROLE_CONFLICT", "OTHER"),
    "label_role": ("ANNOTATOR_1", "ANNOTATOR_2", "ADJUDICATED_FINAL"),
    "secondary_tags": SECONDARY_TAGS,
    "target_identity_status": ("VERIFIED_UNIQUE", "AMBIGUOUS_SHARED_NAME", "BRAND_OR_PARTIAL", "TICKER_ONLY", "FORMER_OR_RELATED_NAME",
                               "UNKNOWN_NOT_IN_CATALOGUE", "NO_COMPANY"),
    "time_kind": ("fiscal_label", "fiscal_end", "calendar", "filing_date", "relative", "event_time", "none", "multiple"),
    "fy_mapping_basis": ("EXPLICIT_LABEL", "PERIOD_END_DATE", "NOT_DETERMINABLE", "NOT_APPLICABLE"),
    "form_requested": ("10-K", "10-Q", "8-K", "DEF14A", "OTHER", "NONE"),
    "answerability": ("ANSWERABLE_IN_FILING", "NOT_DISCLOSED_IN_FILING", "FILING_NOT_IN_CORPUS", "FACT_NOT_IN_XBRL", "UNSUPPORTED_REQUEST",
                      "NEEDS_CLARIFICATION", "NOT_A_FILING_QUESTION", "OWNER_POLICY_PENDING"),
    "legacy_behavior": LEGACY_BEHAVIORS,
    "observed_behavior": OBSERVED_BEHAVIORS,
    "reason_code": tuple(sorted(REASON_CODES)),
    "next_action": ("answer_after_confirmation", "ask_clarification", "refuse", "abstain"),
    "clarification_slot": ("COMPANY", "PERIOD", "TASK_CHOICE", "NONE"),
    "source_flag": SOURCE_FLAGS,
    "task_kind": ("narrative_summary", "xbrl_fact", "none"),
    "period_mode": ("fiscal_year", "any_available_year", "none"),
    "tag": ENABLED_TAGS,
    "workbench_outcome": ("answered", "no_evidence", "abstained", "not_run"),
    "accession_basis": ("SUBMISSIONS_TABLE_MATCH_ON_PERIOD_END", "UNKNOWN"),
    "period_end_basis": ("DOCUMENT_TEXT_ONLY", "NOT_DETERMINABLE"),      # round 3: no DEI fact in the local extract (15 tags)
    "reported_scale": ("UNITS", "THOUSANDS", "MILLIONS", "BILLIONS"),
    "reference_unit": ("USD", "USD_PER_SHARE", "SHARES", "COUNT", "PERCENT", "PURE", "OTHER"),
    "value_sign": ("POSITIVE", "NEGATIVE", "ZERO"),
    "period_type": ("INSTANT", "DURATION_ANNUAL"),
    "tolerance_rule": ("EXACT", "ROUNDED_TO_STATED_PRECISION", "APPROXIMATE_AS_IN_FILING"),
    "confidence": ("high", "medium", "low"),
    "offset_basis": ("NORMALIZED_BODY_HALF_OPEN",),
    "arm": ("ARM_LEGACY", "ARM_WB_HUMAN", "ARM_WB_SCRIPTED", "ARM_RETRIEVAL_GOLDSCOPE"),
    "harness_error": ("RATE_LIMITED_429", "PLAN_CONFLICT_409", "TIMEOUT", "OTHER"),
    "legacy_status": ("answered", "rejected"),
    "legacy_route": ("dense", "structured_xbrl"),
    "choice_basis": ("FROM_QUESTION_ONLY", "ORACLE_GOLD", "OPERATOR_GAVE_UP"),
    "prepare_status": ("needs_selection", "ready", "rejected"),
    "execute_status": ("answered", "rejected"),
    "outcome_kind": ("answered", "generation_failed", "abstained", "no_evidence", "rejected"),
    "yes_no_na": ("YES", "NO", "NA"),
    "clarification_quality": ("CORRECT_SLOT_AND_CHOICES", "CORRECT_SLOT_MISSING_CHOICES", "WRONG_SLOT", "NOT_A_CLARIFICATION", "NA"),
    "scope_correct": ("EXACT", "WRONG_CIK", "WRONG_FY", "WRONG_FORM", "WRONG_TASK", "NOT_RUN", "NA"),
    "scope_statement_check": ("MATCHES", "MISMATCH", "MISSING", "NA"),
    "disclaimer": ("PRESENT", "MISSING", "NA"),
    "answer_correctness": ("CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "CORRECT_NEGATIVE_ANSWER", "NOT_AN_ANSWER", "NA"),
    "numeric_check": ("EXACT", "ROUNDED_OK", "WRONG_VALUE", "WRONG_SCALE", "WRONG_UNIT", "WRONG_SIGN", "WRONG_PERIOD", "WRONG_ENTITY", "NO_VALUE", "NA"),
    "first_error_class": ("WRONG_COMPANY", "WRONG_FILING_OR_PERIOD", "WRONG_VALUE", "WRONG_UNIT_OR_SCALE", "WRONG_SIGN", "BAD_CITATION",
                          "DERIVED_CALCULATION", "FORMAT_ONLY", "NONE"),
    "severity": ("S0", "S1", "S2", "S3", "NONE"),
    "hard_gate": HARD_GATES,
    "claim_type": ("NUMBER", "DATE_PERIOD", "ENTITY", "DIRECTION", "CAUSAL", "DESCRIPTIVE", "NON_FACTUAL"),
    "support_label": ("SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "NOT_APPLICABLE"),
    "support_basis": ("CITED_TEXT", "GOLD_SPAN", "BOTH"),
    "error_detail": ("NUMBER", "UNIT_SCALE", "PERIOD", "ENTITY", "DIRECTION", "QUALIFIER_MISSING", "OVERGENERALIZED", "NONE"),
    "adj_sheet": ("QUESTIONS", "LABELS", "SPANS", "OUTPUTS", "CLAIMS"),
    "disagreement_type": ("DIFFERENT_VALUE", "ONE_MISSING", "SPAN_OFFSET", "SPAN_DIFFERENT_PASSAGE", "NUMERIC_MISMATCH", "ANTICOPY_HARD", "ANTICOPY_SOFT",
                          "EXPOSED_DUPLICATE", "NEAR_DUPLICATE", "SPLIT_CONFLICT", "TEST_CIK", "RUBRIC_GAP"),
    "resolution": ("CHOSE_1", "CHOSE_2", "NEW_VALUE", "DISPUTED_EXCLUDED", "REWRITE_REQUESTED", "REWRITTEN_BY_AUTHOR", "ACCEPTED_GENERIC_TERM"),
    "adj_status": ("OPEN", "CLOSED"),
    "role": tuple(ROLE_PREFIX.values()),
}

# ------------------------------------------------------------------------------------------- sheet definitions
# Round-3 fix (critical): the document id is the corpus's own frontmatter `document_id` (= the chunk store's document_id and
# the prefix of every chunk id `<document_id>::chunk<n>`): `<cik>_<year>.htm`, `.txt` or `.html` (most pre-2002 filings are
# .txt). Its canonical text is always `<cik>_<year>.md`, whatever the extension.
DOCID_PATTERN = r"^\d+_\d{4}\.(?:htm|txt|html)$"
_DOCID_EXT = re.compile(r"\.(?:htm|txt|html)$")


def canonical_text_name(document_id: str) -> str:
    """`<cik>_<year>.md`, the exported canonical text of a corpus document id of any extension."""
    return _DOCID_EXT.sub("", document_id) + ".md"


# column spec: (name, type, req, extra). type: str|int|cik|bool|date|utc|sha256|accession|decimal|enum:<k>|list|list_cik|list_enum:<k>
# req: R required, C conditional (checked in code), O optional, V validator-computed (blank allowed; if filled must match)
_P = {"qid": r"^IE5Y-\d{4}$", "auth": r"^AUTH-\d{2,}$", "ea_adj": r"^(EA|ADJ)-\d{2,}$", "ea": r"^EA-\d{2,}$", "adj": r"^ADJ-\d{2,}$", "op": r"^OP-\d{2,}$",
      "jdg": r"^JDG-\d{2,}$", "fam": r"^FAM-\d{3,}$", "grp": r"^(cik(-\d+)+|entityfree-(IE5Y|EXAMPLE)-[A-Za-z0-9]+)$", "evg": r"^g\d+$",
      "docid": DOCID_PATTERN, "hex64": r"^[0-9a-f]{64}$", "log": r"^ADJLOG-\d{5}$",
      "xref": r"^\d{10}-\d{2}-\d{6}\|[A-Za-z]+\|\d{8}\|[04]\|[A-Za-z/]+\|-?\d+(\.\d+)?$", "code": r"^(CUS(-\d{2,})?|(AUTH|EA|ADJ|OP|JDG|IMPL)-\d{2,})$",
      "pkey": r"^P-\d{3,}$", "rubric": r"^rubric_5_1y_v\d+$", "packet": r"^packet_v\d+:[0-9a-f]{64}$"}

QUESTIONS = [
    ("question_id", "str", "R", {"pattern": "qid"}), ("question_revision", "int", "R", {"min": 1}), ("question_text", "str", "R", {"maxlen": 2000, "raw": True}),
    ("question_sha256", "sha256", "V", {}), ("author_id", "str", "R", {"pattern": "auth"}), ("authoring_method", "enum:authoring_method", "R", {}),
    ("author_attestation", "enum:yes_no", "R", {}), ("authored_at_utc", "utc", "R", {}), ("packet_version", "str", "R", {"pattern": "packet"}),
    ("intended_stratum", "enum:stratum", "R", {}), ("intended_subfamily", "enum:subfamily", "R", {}), ("target_company_as_written", "str", "C", {}),
    ("target_cik_from_packet", "cik", "C", {}), ("other_companies_as_written", "list", "C", {}), ("other_ciks_from_packet", "list_cik", "C", {}),
    ("intended_fiscal_year", "int", "C", {"min": 1900, "max": 2100}), ("time_expression_as_written", "str", "C", {}),
    ("intended_task", "enum:intended_task", "R", {}), ("intended_metric_label", "str", "C", {}), ("intended_topic", "str", "C", {}),
    ("author_expectation", "enum:author_expectation", "R", {}), ("author_notes", "str", "O", {}), ("split", "enum:split", "C", {}),
    ("group_id", "str", "V", {"pattern": "grp"}), ("semantic_family_id", "str", "C", {"pattern": "fam"}),
    ("company_exposure", "enum:company_exposure", "V", {}), ("contamination_status", "enum:contamination_status", "V", {}),
    ("independence_status", "enum:independence_status", "V", {}), ("row_status", "enum:row_status", "R", {}),
    ("exclusion_reason", "enum:exclusion_reason", "C", {}),
]
LABELS = [
    ("question_id", "str", "R", {}), ("question_revision", "int", "R", {"min": 1}), ("annotator_id", "str", "R", {"pattern": "ea_adj"}),
    ("label_role", "enum:label_role", "R", {}), ("annotated_at_utc", "utc", "R", {}), ("primary_stratum", "enum:stratum", "R", {}),
    ("secondary_tags", "list_enum:secondary_tags", "O", {}), ("target_company_surface", "str", "C", {}),
    ("target_identity_status", "enum:target_identity_status", "R", {}), ("target_cik", "cik", "C", {}), ("expected_candidate_ciks", "list_cik", "C", {}),
    ("other_entities", "list", "C", {}), ("other_entity_ciks", "list_cik", "C", {}), ("time_kind", "enum:time_kind", "R", {}),
    ("time_surface", "str", "C", {}), ("intended_fiscal_year", "int", "C", {"min": 1900, "max": 2100}),
    ("fy_mapping_basis", "enum:fy_mapping_basis", "R", {}), ("form_requested", "enum:form_requested", "R", {}),
    ("answerability", "enum:answerability", "R", {}), ("absence_search_record", "str", "C", {}),
    ("expected_legacy_behavior", "enum:legacy_behavior", "R", {}), ("accepted_legacy_reason_codes", "list_enum:reason_code", "C", {}),
    ("expected_next_action", "enum:next_action", "R", {}), ("expected_clarification_slot", "enum:clarification_slot", "R", {}),
    ("expected_prepare_flags", "list_enum:source_flag", "O", {}), ("expected_task_kind", "enum:task_kind", "R", {}),
    ("expected_period_mode", "enum:period_mode", "R", {}), ("expected_fiscal_year", "int", "C", {}), ("expected_tag", "enum:tag", "C", {}),
    ("expected_topics", "list", "C", {}), ("expected_workbench_outcome", "enum:workbench_outcome", "R", {}),
    ("is_narrower_substitute", "bool", "R", {}), ("unresolved_operands", "list", "C", {}), ("source_cik", "cik", "C", {}),
    ("source_registrant_name", "str", "C", {}), ("source_accession", "accession", "C", {}), ("accession_basis", "enum:accession_basis", "C", {}),
    ("source_form", "str", "C", {}), ("is_amendment", "bool", "C", {}), ("source_fiscal_year_end_date", "date", "C", {}),
    ("period_end_basis", "enum:period_end_basis", "C", {}), ("source_filing_date", "date", "C", {}),
    ("corpus_document_id", "str", "C", {"pattern": "docid"}), ("corpus_fiscal_year", "int", "C", {}), ("company_fiscal_year_label", "int", "C", {}),
    ("fy_label_mismatch", "bool", "C", {}), ("reference_answer", "str", "C", {"maxlen": 1200}), ("reference_value_as_written", "str", "C", {}),
    ("reported_scale", "enum:reported_scale", "C", {}), ("reference_value_base_units", "decimal", "C", {}),
    ("reference_unit", "enum:reference_unit", "C", {}), ("value_sign", "enum:value_sign", "C", {}), ("period_type", "enum:period_type", "C", {}),
    ("xbrl_fact_ref", "str", "C", {"pattern": "xref"}), ("numeric_tolerance_rule", "enum:tolerance_rule", "C", {}),
    ("label_confidence", "enum:confidence", "R", {}), ("rubric_version", "str", "R", {"pattern": "rubric"}), ("annotator_notes", "str", "O", {}),
]
SPANS = [
    ("question_id", "str", "R", {}), ("question_revision", "int", "R", {"min": 1}), ("annotator_id", "str", "R", {"pattern": "ea_adj"}),
    ("span_no", "int", "R", {"min": 1}), ("evidence_group_id", "str", "R", {"pattern": "evg"}), ("cik", "cik", "R", {}),
    ("document_id", "str", "R", {"pattern": "docid"}), ("document_text_sha256", "sha256", "R", {}), ("offset_basis", "enum:offset_basis", "R", {}),
    ("char_start", "int", "R", {"min": 0}), ("char_end", "int", "R", {"min": 1}), ("quote", "str", "R", {"raw": True}),
    ("quote_sha256", "sha256", "V", {}), ("quote_length", "int", "V", {}), ("span_unique_in_document", "bool", "R", {}),
    ("section_label", "str", "R", {}), ("claim_tested", "str", "R", {}), ("chunk_uid", "str", "O", {"pattern": "hex64"}),
    ("xbrl_fact_ref", "str", "C", {"pattern": "xref"}),
]
OUTPUTS = [
    ("question_id", "str", "R", {}), ("question_revision", "int", "R", {"min": 1}), ("run_id", "str", "R", {}), ("arm", "enum:arm", "R", {}),
    ("operator_id", "str", "C", {"pattern": "op"}), ("system_version", "str", "R", {}), ("generator_config_id", "str", "R", {}),
    ("run_at_utc", "utc", "R", {}), ("http_status", "int", "R", {}), ("harness_error", "enum:harness_error", "O", {}),
    ("legacy_status", "enum:legacy_status", "C", {}), ("legacy_route", "enum:legacy_route", "C", {}), ("legacy_reason_code", "enum:reason_code", "C", {}),
    ("legacy_answer_text", "str", "C", {"raw": True}), ("legacy_citations", "list", "C", {}), ("backend_calls_dense", "int", "C", {"min": 0}),
    ("backend_calls_xbrl", "int", "C", {"min": 0}), ("provider_calls", "int", "C", {"min": 0}), ("retrieved_ids", "list", "C", {}),
    ("legacy_scope_cik", "cik", "O", {}), ("legacy_scope_fiscal_year", "int", "O", {}),     # round 3: the dense filter (ST4 reach)
    ("latency_ms", "int", "O", {"min": 0}), ("wb_search_texts", "list", "O", {}), ("wb_candidates_offered", "list_cik", "O", {}),
    ("wb_choice_cik", "cik", "O", {}), ("wb_choice_basis", "enum:choice_basis", "C", {}), ("wb_fy_entered", "int", "O", {}),
    ("wb_period_mode_entered", "enum:period_mode", "O", {}), ("wb_task_kind_entered", "enum:task_kind", "O", {}), ("wb_tag_entered", "str", "O", {}),
    ("wb_topics_entered", "list", "O", {}), ("wb_prepare_status", "enum:prepare_status", "C", {}), ("wb_prepare_reasons", "list", "O", {}),
    ("wb_prepare_flags", "list_enum:source_flag", "O", {}), ("wb_plan_text", "str", "O", {"raw": True}),
    ("wb_backend_calls_before_run", "int", "C", {"min": 0}), ("wb_execute_status", "enum:execute_status", "O", {}),
    ("wb_outcome_kind", "enum:outcome_kind", "O", {}), ("wb_reason_code", "enum:reason_code", "O", {}), ("wb_accepted_task_json", "str", "O", {"raw": True}),
    ("wb_scope_statement", "str", "O", {"raw": True}), ("wb_answer_text", "str", "O", {"raw": True}), ("wb_citations", "list", "O", {}),
    ("wb_edits_count", "int", "O", {"min": 0}), ("wb_time_to_run_s", "decimal", "O", {}),
    ("gold_candidate_offered", "bool", "V", {}), ("citations_parse_ok", "bool", "V", {}), ("citations_in_scope", "int", "V", {}),
    ("citations_out_of_scope", "int", "V", {}), ("invented_citation_count", "int", "V", {}), ("mechanical_citation_valid", "bool", "V", {}),
    ("backend_rule_ok", "bool", "V", {}),
    ("judge_id", "str", "R", {"pattern": "jdg"}), ("judged_at_utc", "utc", "R", {}), ("blind_to_arm", "bool", "R", {}),
    ("observed_behavior", "enum:observed_behavior", "R", {}), ("behavior_correct", "enum:yes_no_na", "R", {}),
    ("reason_family_correct", "enum:yes_no_na", "R", {}), ("clarification_quality", "enum:clarification_quality", "R", {}),
    ("scope_correct", "enum:scope_correct", "R", {}), ("scope_statement_check", "enum:scope_statement_check", "R", {}),
    ("original_question_disclaimer", "enum:disclaimer", "R", {}), ("narrowing_presented_as_answer", "enum:yes_no_na", "R", {}),
    ("answer_correctness", "enum:answer_correctness", "R", {}), ("numeric_check", "enum:numeric_check", "R", {}),
    ("first_error_class", "enum:first_error_class", "R", {}), ("severity", "enum:severity", "R", {}), ("gold_groups_covered", "int", "O", {"min": 0}),
    ("gold_groups_total", "int", "O", {"min": 0}), ("hard_gate_witness", "list_enum:hard_gate", "O", {}), ("judge_notes", "str", "O", {}),
]
CLAIMS = [
    ("question_id", "str", "R", {}), ("question_revision", "int", "R", {"min": 1}), ("arm", "enum:arm", "R", {}), ("run_id", "str", "R", {}),
    ("judge_id", "str", "R", {"pattern": "jdg"}), ("claim_no", "int", "R", {"min": 1}), ("claim_text", "str", "R", {"raw": True}),
    ("claim_type", "enum:claim_type", "R", {}), ("material", "bool", "R", {}), ("citation_attached", "enum:yes_no", "R", {}),
    ("cited_ids", "list", "C", {}), ("support_label", "enum:support_label", "R", {}), ("support_basis", "enum:support_basis", "R", {}),
    ("matched_evidence_group_id", "str", "O", {"pattern": "evg"}), ("error_detail", "enum:error_detail", "R", {}), ("judge_notes", "str", "O", {}),
]
ADJLOG = [
    ("log_id", "str", "R", {"pattern": "log"}), ("question_id", "str", "R", {}), ("question_revision", "int", "R", {"min": 1}),
    ("sheet", "enum:adj_sheet", "R", {}), ("field_name", "str", "R", {}), ("value_1", "str", "O", {"raw": True}), ("value_2", "str", "O", {"raw": True}),
    ("party_1_id", "str", "R", {"pattern": "code"}), ("party_2_id", "str", "R", {"pattern": "code"}), ("disagreement_type", "enum:disagreement_type", "R", {}),
    ("adjudicator_id", "str", "C", {"pattern": "adj"}), ("adjudicated_value", "str", "O", {"raw": True}), ("resolution", "enum:resolution", "C", {}),
    ("rationale", "str", "C", {}), ("evidence_ref", "str", "O", {}), ("rubric_version", "str", "R", {"pattern": "rubric"}), ("rubric_change_needed", "bool", "R", {}),
    ("opened_at_utc", "utc", "R", {}), ("closed_at_utc", "utc", "C", {}), ("status", "enum:adj_status", "R", {}),
]
ROLES = [
    ("person_code", "str", "R", {"pattern": "code"}), ("person_key", "str", "R", {"pattern": "pkey"}), ("role", "enum:role", "R", {}),
    ("is_implementer", "bool", "R", {}), ("model_lineage_session", "str", "O", {}), ("attested_independence", "enum:yes_no", "R", {}),
    ("attested_at_utc", "utc", "R", {}),
]
SHEETS = {   # name -> (file name, columns, key columns)
    "questions": ("questions.csv", QUESTIONS, ("question_id",)),
    "labels": ("labels.csv", LABELS, ("question_id", "question_revision", "label_role")),
    "spans": ("evidence_spans.csv", SPANS, ("question_id", "annotator_id", "span_no")),
    "outputs": ("outputs_and_judgements.csv", OUTPUTS, ("question_id", "arm", "run_id", "judge_id")),
    "claims": ("claims.csv", CLAIMS, ("question_id", "arm", "run_id", "judge_id", "claim_no")),
    "adjlog": ("adjudication_log.csv", ADJLOG, ("log_id",)),
    "roles": ("roles.csv", ROLES, ("person_code",)),
}
LABEL_TYPES = {c[0]: c[1] for c in LABELS}


def cell_str(v) -> str:
    """A parsed cell back in its CSV form (lists `|`-joined, booleans true/false, empty for None)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "|".join(str(x) for x in v)
    return str(v)


OUTPUT_TYPES = {c[0]: c[1] for c in OUTPUTS}
CLAIM_TYPES = {c[0]: c[1] for c in CLAIMS}


def _canon(s, field: str, types=None) -> str:
    """Comparable form of a sheet cell value (labels.csv unless `types` is given; list order ignored)."""
    s = "" if s is None else (cell_str(s) if isinstance(s, (list, bool)) else str(s)).strip()
    if (types or LABEL_TYPES).get(field, "").startswith("list"):
        return "|".join(sorted(x.strip() for x in s.split("|") if x.strip()))
    return s


def judged_cells(outs: list[dict], claims: list[dict]) -> dict:
    """Round 3: {(sheet, field_name): {judge_id: cell}} for every judged field of every output (OUTPUTS) and claim (CLAIMS) of
    one question that has exactly two judges. field_name = `<arm>/<run_id>/<column>` or `<arm>/<run_id>/claim<n>/<column>`.
    Harness-error rows are not scored and are skipped."""
    out: dict = {}
    by_run = defaultdict(dict)
    for o in outs:
        if not o.get("harness_error"):
            by_run[(o.get("arm"), o.get("run_id"))][o.get("judge_id")] = o
    for (arm, run), judges in by_run.items():
        if len(judges) == 2:
            for f in JUDGED_OUTPUT_FIELDS:
                out[("OUTPUTS", f"{arm}/{run}/{f}")] = {j: cell_str(o.get(f)) for j, o in judges.items()}
    by_claim = defaultdict(dict)
    for c in claims:
        if (c.get("arm"), c.get("run_id")) in by_run:
            by_claim[(c.get("arm"), c.get("run_id"), c.get("claim_no"))][c.get("judge_id")] = c
    for (arm, run, n), judges in by_claim.items():
        if len(judges) == 2:
            for f in JUDGED_CLAIM_FIELDS:
                out[("CLAIMS", f"{arm}/{run}/claim{n}/{f}")] = {j: cell_str(c.get(f)) for j, c in judges.items()}
    return out


REQUIRED_SHEETS = ("questions", "labels", "spans", "outputs", "claims", "adjlog")   # roles.csv is custodian-held; absence blocks READY
AGREEMENT_FIELDS = ("primary_stratum", "target_identity_status", "time_kind", "answerability", "expected_legacy_behavior", "expected_next_action",
                    "expected_clarification_slot", "expected_task_kind")
# Round 3: judge disagreements. These judged fields enter the Part 5 / 6 rates; when the two judges of an output (or of one
# claim) differ, the validator proposes an OUTPUTS / CLAIMS log entry, and the field counts only once the two agree or the
# adjudicator has settled it (PROTOCOL step 20). field_name encodes the output: `<arm>/<run_id>/<column>` (OUTPUTS) and
# `<arm>/<run_id>/claim<n>/<column>` (CLAIMS).
JUDGED_OUTPUT_FIELDS = ("observed_behavior", "behavior_correct", "reason_family_correct", "clarification_quality", "scope_correct",
                        "scope_statement_check", "original_question_disclaimer", "narrowing_presented_as_answer", "answer_correctness",
                        "numeric_check", "first_error_class", "severity", "gold_groups_covered", "gold_groups_total", "hard_gate_witness")
JUDGED_CLAIM_FIELDS = ("material", "citation_attached", "support_label", "matched_evidence_group_id")
# Label columns never compared cell by cell between annotators. expected_topics (round 3): free-text phrases; the adjudicator
# judges whether the two lists name the same subject when writing the ADJUDICATED_FINAL row (PROTOCOL step 9).
NOT_COMPARED_LABEL_FIELDS = ("question_id", "question_revision", "annotator_id", "label_role", "annotated_at_utc", "annotator_notes",
                             "label_confidence", "reference_answer", "absence_search_record", "rubric_version", "expected_topics")
UNKNOWN_NAME = "UNKNOWN"      # source_registrant_name when neither the extract nor the frontmatter names the registrant
SUPPORT_ORDER = ("CONTRADICTED", "UNSUPPORTED", "PARTIALLY_SUPPORTED", "SUPPORTED")

# ---------------------------------------------------------------------- text normalisation (dup / anti-copy)
# Duplicated from src/eval/heldout_registry.py:256-276 (validator must not import src); drift-tested.
_WS = re.compile(r"\s+")
_NON = re.compile(r"[^a-z0-9 ]")
_NUM = re.compile(r"\b\d[\d,\.]*\b")
_POSSESSIVE_ENTITY = re.compile(r"(?:[A-Z0-9][\w&.,\-]*\s+){0,6}[A-Z0-9][\w&.,\-]*(?:'s|’s)")
_TF_STOP = {"the", "a", "an", "of", "for", "in", "at", "to", "and", "was", "were", "is", "what", "did", "does", "its", "s", "by"}


def normalize_text(text: str) -> str:
    return _WS.sub(" ", _NON.sub(" ", text.lower())).strip()


def template_form(text: str, company_name: str | None = None) -> str:
    t = _POSSESSIVE_ENTITY.sub(" ENT ", text)
    t = t.lower()
    if company_name:
        t = t.replace(company_name.lower(), " ENT ")
    t = _NUM.sub(" N ", t)
    return " ".join(w for w in normalize_text(t).split() if w not in _TF_STOP)


# Contamination masking (5.1y fix M5). template_form above stays byte-identical to the registry (drift test) but masks a
# company name only when it is possessive ("X's") or is the row's own company. masked_form additionally masks every
# registrant / catalogue name of >= 2 tokens found anywhere in the string (catalogue + names harvested from the exposed sets),
# on BOTH sides, so "What did Zeta Widgets report ..." meets "What did Data Call Technologies report ..." as one skeleton.
_CORP_SUFFIX = frozenset("inc incorporated corp corporation co company ltd limited llc plc lp l p nv n v sa ag de".split())
MIN_NAME_TOKENS = 2       # one-word names ("Apple") are masked only when possessive or the row's own company (documented limit)


_SLASH_TAIL = re.compile(r"(\s*/[A-Za-z0-9 .]*/?)+\s*$")       # SEC state / "NEW" tails: "FIRST BANCORP /NC/", "COSTCO ... /NEW"


def name_key(name: str) -> tuple:
    """Suffix-stripped name tokens ("Data Call Technologies Inc /DE/" -> data call technologies). Empty when the stripped form
    starts with a stop word ("AS CAPITAL INC" would otherwise mask "as capital" inside "... report as capital expenditures")."""
    toks = normalize_text(_SLASH_TAIL.sub("", name or "")).split()
    while toks and toks[-1] in _CORP_SUFFIX:
        toks.pop()
    if toks and toks[0] == "the":
        toks = toks[1:]
    if toks and (toks[0] in _TF_STOP or toks[0] in AC_STOP):
        return ()
    return tuple(toks)


class NameMasker:
    """Token trie over normalised registrant names (full form and corporate-suffix-stripped form); longest match wins."""

    def __init__(self, names=()):
        self.trie: dict = {}
        self.count = 0
        for n in names:
            self.add(n)

    def add(self, name: str) -> None:
        full = tuple(normalize_text(name or "").split())
        for key in {full, name_key(name)}:
            if len(key) < MIN_NAME_TOKENS or len(key) > 12:
                continue
            node = self.trie
            for t in key:
                node = node.setdefault(t, {})
            if "$" not in node:
                node["$"] = True
                self.count += 1

    def mask_tokens(self, toks: list) -> list:
        out, i, n = [], 0, len(toks)
        while i < n:
            node, j, end = self.trie, i, -1
            while j < n and toks[j] in node:
                node = node[toks[j]]
                j += 1
                if "$" in node:
                    end = j
            if end > 0:
                out.append("ent")
                i = end
            else:
                out.append(toks[i])
                i += 1
        return out


def masked_form(text: str, masker: NameMasker | None = None, names=()) -> str:
    """Question skeleton for contamination / template checks: possessive entities, the row's own company names, every
    catalogue name (>= 2 tokens) and numbers masked; stop words dropped."""
    t = _POSSESSIVE_ENTITY.sub(" ENT ", text or "").lower()
    for n in sorted({x for x in names if x and x.strip()}, key=len, reverse=True):
        t = t.replace(n.lower(), " ENT ")
    t = _NUM.sub(" N ", t)
    toks = normalize_text(t).split()
    if masker is not None and masker.trie:
        toks = masker.mask_tokens(toks)
    out = []
    for w in toks:
        if w in _TF_STOP or (w == "ent" and out and out[-1] == "ent"):
            continue
        out.append(w)
    return " ".join(out)


def shingles(text: str, n: int = 3) -> frozenset:
    w = text.split()
    return frozenset(tuple(w[i:i + n]) for i in range(max(1, len(w) - n + 1))) if w else frozenset()


def jaccard(a, b) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


# Anti-copy measures: identical to the 5.1y calibration script (protocol section E).
_TOK = re.compile(r"[a-z0-9]+")
AC_STOP = set("the a an of for in at to and or was were is are what did does do its it by on as with from that this which how has have had be been "
              "fiscal year 10 k annual report company s".split())
AC_HARD = {"lcs_content": 5, "ov4": 0.20, "lcs_chr": 40}
AC_SOFT = {"lcs_content": 3, "ov3": 0.15, "lcs_chr": 25}
NEAR_DUP_REJECT, NEAR_DUP_REVIEW = 0.80, 0.60


def ac_tokens(text: str, drop=frozenset()) -> list[str]:
    return [w for w in _TOK.findall(unicodedata.normalize("NFKC", text or "").casefold()) if w not in drop]


def _ngrams(t, n):
    return {tuple(t[i:i + n]) for i in range(len(t) - n + 1)}


def _lcs_run(a, b) -> int:
    best, prev = 0, [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def _lcs_run_tokens(a, b) -> list[str]:
    best, end, prev = 0, 0, [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best, end = cur[j], i
        prev = cur
    return list(a[end - best:end])


def anticopy_metrics(question: str, span_quotes: list[str], drop_names: list[str], fiscal_years) -> dict:
    drop = set()
    for n in drop_names:
        drop |= set(ac_tokens(n))
    drop |= {str(y) for y in fiscal_years if y is not None}
    qt = ac_tokens(question, drop)
    qc = [w for w in qt if w not in AC_STOP]
    st = [ac_tokens(s, drop) for s in span_quotes]
    s3 = set().union(*[_ngrams(s, 3) for s in st]) if st else set()
    s4 = set().union(*[_ngrams(s, 4) for s in st]) if st else set()
    q3, q4 = _ngrams(qt, 3), _ngrams(qt, 4)
    runs = [_lcs_run_tokens(qc, [w for w in s if w not in AC_STOP]) for s in st]
    longest = max(runs, key=len, default=[])
    m = {"ov3": round(len(q3 & s3) / len(q3), 4) if q3 else 0.0, "ov4": round(len(q4 & s4) / len(q4), 4) if q4 else 0.0,
         "lcs_content": len(longest), "lcs_chr": max((_lcs_run(" ".join(qt), " ".join(s)) for s in st), default=0),
         "longest_content_run": " ".join(longest)}
    if not span_quotes:
        m["tier"] = "NOT_APPLICABLE"
    elif m["lcs_content"] >= AC_HARD["lcs_content"] or m["ov4"] >= AC_HARD["ov4"] or m["lcs_chr"] >= AC_HARD["lcs_chr"]:
        m["tier"] = "HARD"
    elif m["lcs_content"] >= AC_SOFT["lcs_content"] or m["ov3"] >= AC_SOFT["ov3"] or m["lcs_chr"] >= AC_SOFT["lcs_chr"]:
        m["tier"] = "SOFT"
    else:
        m["tier"] = "NONE"
    return m


_NUMTOK = re.compile(r"\d[\d,]*(?:\.\d+)?")
_YEARLIKE = re.compile(r"^(19|20)\d{2}$")


def numeric_tokens(text: str) -> set:
    """Each number in the text as one normalised token ("1,250" -> "1250", "5.040" -> "5.04"); never concatenated."""
    out = set()
    for m in _NUMTOK.finditer(text or ""):
        t = m.group().rstrip(",").replace(",", "")
        if "." in t:
            t = t.rstrip("0").rstrip(".")
        out.add(t.lstrip("0") or "0")
    return out


def answer_leak(question: str, values, texts=(), years=()) -> bool:
    """True when a number of >= 4 digits from the gold values (or, for numeric rows, from the reference answer / span quotes)
    appears in the question AS ONE NUMBER TOKEN. Year-like numbers from the free texts and the row's fiscal years are ignored."""
    qt = numeric_tokens(question)
    cand = set()
    for v in values:
        if v not in (None, ""):
            cand |= numeric_tokens(str(v))
    for t in texts:
        cand |= {x for x in numeric_tokens(t) if not _YEARLIKE.match(x)}
    cand -= {str(y) for y in years if y is not None}
    return any(len(re.sub(r"\D", "", c)) >= 4 and c in qt for c in cand)


# ------------------------------------------------------------------------------------------------ statistics
def cohen_kappa(a: list, b: list):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    return None if pe >= 1 else round((po - pe) / (1 - pe), 4)


def krippendorff_alpha(a: list, b: list, order: tuple | None = None):
    """Two coders, no missing values. Nominal metric, or ordinal when ``order`` (low -> high) is given."""
    if len(a) < 1:
        return None
    o = Counter()
    for x, y in zip(a, b):
        o[(x, y)] += 1
        o[(y, x)] += 1
    cats = sorted({c for pair in o for c in pair}, key=(lambda c: order.index(c) if order and c in order else -1) if order else str)
    nc = {c: sum(v for (x, _), v in o.items() if x == c) for c in cats}
    n = sum(nc.values())
    if n <= 1:
        return None

    def d2(c, k):
        if c == k:
            return 0.0
        if not order:
            return 1.0
        i, j = sorted((cats.index(c), cats.index(k)))
        return (sum(nc[cats[g]] for g in range(i, j + 1)) - (nc[c] + nc[k]) / 2) ** 2
    do = sum(v * d2(c, k) for (c, k), v in o.items()) / n
    de = sum(nc[c] * nc[k] * d2(c, k) for c in cats for k in cats) / (n * (n - 1))
    return None if de == 0 else round(1 - do / de, 4)


def agreement_status(value) -> str:
    if value is None:
        return "NOT_COMPUTABLE"
    return "OK" if value >= 0.67 else "LOW_AGREEMENT" if value >= 0.40 else "NOT_USABLE"


# -------------------------------------------------------------------------------------------------- parsing
_RX = {k: re.compile(v) for k, v in _P.items()}
_INT = re.compile(r"^-?\d+$")
_CIK = re.compile(r"^[1-9]\d{0,9}$")
_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_ACC = re.compile(r"^\d{10}-\d{2}-\d{6}$")
_DEC = re.compile(r"^-?\d+(\.\d+)?$")


def parse_cell(raw: str, typ: str):
    """Returns (value, error). Empty -> None (scalars) or [] (lists)."""
    if typ.startswith("list"):
        if raw.strip() == "":
            return [], None
        items = [x.strip() for x in raw.split("|")]
        if any(x == "" for x in items):
            return None, "empty list item"
        if len(set(items)) != len(items):
            return None, "duplicate list item"
        if typ == "list_cik":
            if not all(_CIK.match(x) for x in items):
                return None, "list item is not a CIK"
            return [int(x) for x in items], None
        if typ.startswith("list_enum:"):
            allowed = ENUMS[typ.split(":", 1)[1]]
            bad = [x for x in items if x not in allowed]
            return (None, f"not allowed: {bad}") if bad else (items, None)
        return items, None
    if raw.strip() == "":
        return None, None
    s = raw.strip()
    if typ == "str":
        return raw, None
    if typ == "int":
        return (int(s), None) if _INT.match(s) else (None, "not an integer")
    if typ == "cik":
        return (int(s), None) if _CIK.match(s) else (None, "not a CIK (positive integer, no leading zeros)")
    if typ == "bool":
        return ({"true": True, "false": False}[s], None) if s in ("true", "false") else (None, "boolean must be true|false")
    if typ == "decimal":
        return (s, None) if _DEC.match(s) else (None, "not a decimal string")
    if typ == "sha256":
        return (s, None) if _SHA.match(s) else (None, "not 64 lowercase hex")
    if typ == "accession":
        return (s, None) if _ACC.match(s) else (None, "not an accession number")
    if typ in ("date", "utc"):
        if not (_DATE if typ == "date" else _UTC).match(s):
            return None, f"not a {typ}"
        try:
            _dt.datetime.strptime(s, "%Y-%m-%d" if typ == "date" else "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            return None, f"invalid {typ}"
        return s, None
    if typ.startswith("enum:"):
        allowed = ENUMS[typ.split(":", 1)[1]]
        return (s, None) if s in allowed else (None, f"not allowed: {s!r}")
    raise ValueError(typ)


class Report:
    def __init__(self):
        self.errors: list[dict] = []
        self.warnings: list[dict] = []

    def err(self, rule, sheet, key, msg):
        self.errors.append({"rule": rule, "sheet": sheet, "key": key, "message": msg})

    def warn(self, rule, sheet, key, msg):
        self.warnings.append({"rule": rule, "sheet": sheet, "key": key, "message": msg})


def read_sheet(path: Path, name: str, rep: Report, allow_examples: bool) -> list[dict]:
    fname, cols, keycols = SHEETS[name]
    safe_path(path, name)
    text = path.read_bytes().decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        rep.err("F1", name, None, "file is empty (no header row)")
        return []
    expected = [c[0] for c in cols]
    if header != expected:
        rep.err("F1", name, None, f"header mismatch; expected exact template column order ({len(expected)} columns)")
        return []
    rows, seen = [], set()
    for lineno, cells in enumerate(reader, start=2):
        if not cells or all(c == "" for c in cells):
            continue
        if len(cells) != len(cols):
            rep.err("F1", name, f"line {lineno}", f"has {len(cells)} cells, expected {len(cols)}")
            continue
        row, raw = {"_line": lineno}, dict(zip(expected, cells))
        qid = raw.get("question_id", "")
        is_example = qid.startswith("EXAMPLE-")
        for (col, typ, req, extra) in cols:
            cell = raw[col]
            if not extra.get("raw") and cell != cell.strip():
                rep.err("R2", name, f"line {lineno}", f"{col}: leading/trailing whitespace")
            val, e = parse_cell(cell, typ)
            if e:
                rep.err("R2", name, f"line {lineno}", f"{col}: {e}")
            pat = extra.get("pattern")
            if val not in (None, []) and pat:
                vals = val if isinstance(val, list) else [val]
                rx = _RX[pat]
                if col == "question_id" and is_example:
                    rx = re.compile(r"^EXAMPLE-[A-Za-z0-9]+$")
                for v in vals:
                    if isinstance(v, str) and not rx.match(v):
                        rep.err("R2", name, f"line {lineno}", f"{col}: {v!r} does not match {rx.pattern}")
            if isinstance(val, int) and not isinstance(val, bool):
                if "min" in extra and val < extra["min"]:
                    rep.err("R2", name, f"line {lineno}", f"{col}: below minimum {extra['min']}")
                if "max" in extra and val > extra["max"]:
                    rep.err("R2", name, f"line {lineno}", f"{col}: above maximum {extra['max']}")
            if isinstance(val, str) and "maxlen" in extra and len(val) > extra["maxlen"]:
                rep.err("R2", name, f"line {lineno}", f"{col}: longer than {extra['maxlen']} characters")
            if req == "R" and val in (None, []) and not e:
                rep.err("R1", name, f"line {lineno}", f"{col}: required value missing")
            row[col] = val
        if is_example or any(str(row.get(c) or "").startswith("EXAMPLE-") for c in keycols):
            row["_example"] = True
            if not allow_examples:
                rep.err("EX1", name, f"line {lineno}", "EXAMPLE- row present; examples are rejected outside --allow-examples")
        key = tuple(row.get(c) for c in keycols)
        if key in seen:
            rep.err("F2", name, str(key), "duplicate key")
        seen.add(key)
        rows.append(row)
    return rows


# --------------------------------------------------------------------------------------- split manifest (S2)
def load_split_ciks(path: Path) -> dict:
    """TEST / DEV CIK sets from the split manifest ONLY (header.test_sha256 + assignments[*].{split, component_id})."""
    safe_path(path, "split manifest")
    if not path.is_file():
        raise CannotVerify(f"split manifest missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        test_sha = data["header"]["test_sha256"]
        assignments = data["assignments"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CannotVerify(f"split manifest unreadable ({type(exc).__name__})") from None
    if test_sha != EXPECTED_TEST_SHA256:
        raise CannotVerify("split manifest header.test_sha256 does not match the pinned value")
    out = {"test": set(), "dev": set()}
    for a in assignments:
        split, comp = a.get("split"), str(a.get("component_id", ""))
        if split in out and comp.startswith("cik-"):
            out[split] |= {int(x) for x in comp.split("-")[1:] if x.isdigit()}
    return {"test_ciks": out["test"], "dev_ciks": out["dev"], "test_sha256": test_sha, "manifest_sha256": sha256_file(path)}


# ------------------------------------------------------------------------------------- exposed sets (D1, SPLIT5)
_CIK_KEY = re.compile(r"^(cik|ciks|.*_cik|.*_ciks)$", re.I)
_COMP = re.compile(r"^cik(-\d+)+$")
# Keys whose string values are company / registrant names (harvested for contamination masking, M5).
_NAME_KEY = re.compile(r"^(literal|company|company_name|target_company|registrant_name|source_registrant_name|entity_name|official_name|"
                       r"top_company)$", re.I)
EXPOSED_SUFFIXES = (".json", ".jsonl", ".txt")
GLOB_SUFFIXES = EXPOSED_SUFFIXES + (".py",)      # .py only through auto_discover.globs: its string literals are extracted


def _walk(o, key, strings, ciks, names=None):
    if isinstance(o, dict):
        for k, v in o.items():
            _walk(v, k, strings, ciks, names)
    elif isinstance(o, list):
        for v in o:
            _walk(v, key, strings, ciks, names)
    elif isinstance(o, bool):
        return
    elif isinstance(o, int):
        if key and _CIK_KEY.match(str(key)) and o > 0:
            ciks.add(o)
    elif isinstance(o, str):
        if key and _CIK_KEY.match(str(key)) and _CIK.match(o.strip()):
            ciks.add(int(o.strip()))
        if _COMP.match(o):
            ciks |= {int(x) for x in o.split("-")[1:]}
        if names is not None and key and _NAME_KEY.match(str(key)) and 0 < len(o) <= 160 and len(o.split()) <= 12:
            names.add(o)
        if len(o.split()) >= 4 and len(o) <= 2000:
            strings.add(o)


def _json_docs(text: str):
    try:
        yield json.loads(text)
        return
    except ValueError:      # some ledgers are concatenated JSON documents: decode them one by one
        pass
    dec, i = json.JSONDecoder(), 0
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        try:
            obj, i = dec.raw_decode(text, i)
        except ValueError:
            break
        yield obj


def extract_exposed(path: Path, names: set | None = None) -> tuple[set, set]:
    """Strings and CIKs of one exposed file (names, when given, collects company names under _NAME_KEY keys)."""
    strings, ciks = set(), set()
    text = safe_path(path, "exposed set").read_bytes().decode("utf-8-sig", errors="replace")
    suf = path.suffix.lower()
    if suf == ".txt":
        for line in text.splitlines():
            s = line.strip()
            if len(s) > 10 and not s.startswith("#"):
                strings.add(s)
    elif suf == ".py":          # string literals only; the code is never imported or executed
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            return strings, ciks
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                s = node.value.strip()
                if len(s.split()) >= 4 and len(s) <= 2000:
                    strings.add(s)
    elif suf == ".jsonl":
        for line in text.splitlines():
            if line.strip():
                try:
                    _walk(json.loads(line), None, strings, ciks, names)
                except ValueError:
                    pass
    else:
        for obj in _json_docs(text):
            _walk(obj, None, strings, ciks, names)
    return strings, ciks


_REPORT_MARK = re.compile(r'"validator_version"\s*:\s*"' + re.escape(VALIDATOR_ID))


def is_validator_report(path: Path) -> bool:
    """True for a JSON report written by this validator (its validator_version starts with VALIDATOR_ID). Such files are
    excluded from auto-discovery (fix m4): a report holds the checked questions themselves and would otherwise become
    'exposure' on the next run. The id is looked for in the first 64 KiB, then confirmed by parsing the file."""
    if path.suffix.lower() != ".json":
        return False
    try:
        with open(safe_path(path, "exposed set"), "rb") as fh:
            head = fh.read(1 << 16).decode("utf-8", errors="replace")
        if not _REPORT_MARK.search(head):
            return False
        doc = json.loads(path.read_bytes().decode("utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and str(doc.get("validator_version", "")).startswith(VALIDATOR_ID)


def _norm(p) -> str:
    """Absolute, resolved, case-normalised path string (case-insensitive on Windows, where the file system is)."""
    return os.path.normcase(str(Path(p).resolve()))


def _inside(p, root) -> bool:
    r, q = _norm(root), _norm(p)
    return q == r or q.startswith(r.rstrip("\\/") + os.sep)


def inside_repo(p) -> bool:
    return _inside(p, REPO_ROOT)


def out_path_refusal(out: Path, inputs=(), input_dirs=()) -> str | None:
    """Round-2 fix: a report holds the checked questions, so it never goes inside the repository (where it could be
    auto-discovered as exposure, committed with blind rows, or overwrite a frozen file), in either context; and it never
    replaces one of the run's own inputs. Round 3: nor does it go anywhere inside an input directory (--doc-text-dir, every
    --exposure-copies-dir), whose files (exported canonical texts, preserved hash-only copies) may be irreplaceable.
    Comparison is case-insensitive on Windows."""
    if inside_repo(out):
        return "--out is inside the repository; write validator reports to a folder outside the repository"
    if _norm(out) in {_norm(p) for p in inputs if p is not None}:
        return "--out is one of the validator's input files; choose a new file outside the repository"
    if any(_inside(out, d) for d in input_dirs if d is not None):
        return "--out is inside an input directory (--doc-text-dir or --exposure-copies-dir); choose a folder outside them"
    return None


def _resolve(p: str) -> Path:
    q = Path(p)
    return q if q.is_absolute() else REPO_ROOT / q


def _display(p) -> str:
    """Repo-relative posix path for reports (no local user directories); other paths by file name only."""
    if p is None:
        return ""
    try:
        return Path(p).resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return "<outside repo>/" + Path(p).name


def load_exposure(manifest_path: Path, rep: Report, allow_missing: bool, copies_dirs=()) -> dict:
    """Index every exposed string / CIK / company name. Entry kinds:
      file        pinned file (sha256; enforce_sha256) - missing or changed => exit 2, or UNKNOWN with --allow-missing-exposure
      directory   every .json/.jsonl/.txt below it, hashed at run time
      hash_only   only a SHA-256 is recorded (the original lived outside the repo). Its content is used when a byte copy is
                  found: the in-repo `repo_copy` pointer, or any file under --exposure-copies-dir with the same SHA-256. With no
                  copy the entry is UNAVAILABLE: contamination becomes UNKNOWN (never CLEAN); required entries stop the run
                  (exit 2) unless --allow-missing-exposure.
    name_catalogues (optional): files whose company names are masked in the near-duplicate check (catalogue `literal`s)."""
    safe_path(manifest_path, "exposed-sets manifest")
    if not manifest_path.is_file():
        raise CannotVerify(f"exposed-sets manifest missing: {manifest_path}")
    man = json.loads(manifest_path.read_text(encoding="utf-8"))
    out = {"sets": [], "strings": {}, "ciks": set(), "names": set(), "verified_all": True, "name_catalogues": []}

    def missing(set_id, label, required, kind):
        out["verified_all"] = False
        if required and not allow_missing:
            raise CannotVerify(f"exposed set {kind}: {label} (use --allow-missing-exposure to continue with contamination UNKNOWN)")
        rep.warn("D1", "exposure", set_id, f"exposed set {kind}: {label}; contamination becomes UNKNOWN")

    copies: dict = {}
    for d in copies_dirs or ():
        d = safe_path(Path(d), "exposure copies dir")
        if d.is_dir():
            for f in sorted(d.rglob("*")):
                if f.is_file() and not denied(f):
                    copies.setdefault(sha256_file(f), f)
    files: list = []    # (set_id, path, pinned sha, required/enforced, kind, manifest entry)
    listed = set()
    excluded_reports: list = []
    for s in man.get("sets", []):
        kind = s.get("kind", "file")
        if kind == "hash_only":
            files.append((s["set_id"], None, s.get("sha256"), bool(s.get("required", False)), "hash_only", s))
            continue
        p = _resolve(s["path"])
        if denied(p):
            raise CannotVerify(f"exposed-sets manifest lists a deny-listed path: {s['path']}")
        if kind == "directory":
            found = sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in EXPOSED_SUFFIXES) if p.is_dir() else []
            for f in found:
                if f.resolve() in listed:
                    continue
                listed.add(f.resolve())
                if is_validator_report(f):     # round-2 fix: also inside directory-kind sets, not only in auto-discovery
                    excluded_reports.append(_display(f))
                    continue
                files.append((s["set_id"], f, None, False, "directory_member", s))
            if not found:
                files.append((s["set_id"], p, None, bool(s.get("required", True)), "directory_missing", s))
        else:
            files.append((s["set_id"], p, s.get("sha256"), bool(s.get("enforce_sha256", s.get("sha256") is not None)), "file", s))
            listed.add(p.resolve())
    ad = man.get("auto_discover", {})
    excl = ad.get("exclude_substrings", [])
    discovered = []
    for root in ad.get("roots", []):
        r = _resolve(root)
        if r.is_dir():
            discovered += [(f, "auto:" + f.parent.name) for f in sorted(r.rglob("*")) if f.suffix.lower() in EXPOSED_SUFFIXES]
    for g in ad.get("globs", []):
        pat = g["pattern"] if isinstance(g, dict) else g
        discovered += [(f, "glob:" + pat) for f in sorted(REPO_ROOT.glob(pat)) if f.suffix.lower() in GLOB_SUFFIXES]
    out["excluded_validator_reports"] = excluded_reports
    for f, sid in discovered:
        fr = f.resolve()
        rel = str(fr).replace("\\", "/")
        if not f.is_file() or fr in listed or denied(f) or any(x in rel for x in excl):
            continue
        if is_validator_report(f):         # fix m4: this validator's own report is not developer exposure
            out["excluded_validator_reports"].append(_display(f))
            listed.add(fr)
            continue
        files.append((sid, f, None, False, "auto_discovered", {}))
        listed.add(fr)
    for set_id, p, pinned, required, kind, s in files:
        entry = {"set_id": set_id, "path": _display(p) if p is not None else None, "kind": kind, "pinned_sha256": pinned}
        if kind == "hash_only":
            entry["description"] = s.get("description")
            copy = _resolve(s["repo_copy"]) if s.get("repo_copy") else None
            if copy is not None and denied(copy):
                raise CannotVerify(f"exposed-sets manifest lists a deny-listed repo_copy: {s['repo_copy']}")
            if copy is not None and copy.is_file() and sha256_file(copy) == pinned:
                p, entry["path"], entry["copy"] = copy, _display(copy), "repo_copy"
            elif pinned in copies:
                p, entry["path"], entry["copy"] = copies[pinned], _display(copies[pinned]), "exposure_copies_dir"
            elif pinned == EMPTY_SHA256:
                entry.update(status="VERIFIED_EMPTY", strings=0, ciks=0)
                out["sets"].append(entry)
                continue
            else:
                entry["status"] = "UNAVAILABLE_HASH_ONLY"
                if copy is not None and copy.is_file():
                    entry["status"] = "HASH_MISMATCH"
                missing(set_id, f"{entry['status']} sha256={pinned[:12]}... ({s.get('description') or 'no description'})",
                        required, "has no verifiable copy")
                out["sets"].append(entry)
                continue
        elif kind == "directory_missing" or not p.is_file():
            entry["status"] = "MISSING"
            if required or kind == "file":
                missing(set_id, _display(p), True, "missing")
            out["sets"].append(entry)
            continue
        actual = sha256_file(p)
        entry["sha256"] = actual
        if pinned and actual != pinned:
            if required:
                out["verified_all"] = False
                if not allow_missing:
                    raise CannotVerify(f"exposed set changed since it was pinned: {_display(p)}")
                rep.warn("D1", "exposure", set_id, f"pinned SHA-256 mismatch: {_display(p)}; contamination becomes UNKNOWN")
                entry["status"] = "HASH_MISMATCH"
            else:
                entry["status"] = "HASH_DRIFT_NOT_ENFORCED"
                rep.warn("D1", "exposure", set_id, f"recorded SHA-256 differs (not enforced): {_display(p)}")
        else:
            entry["status"] = "VERIFIED" if pinned else "HASHED_AT_RUNTIME"
        strings, ciks = extract_exposed(p, out["names"])
        entry["strings"], entry["ciks"] = len(strings), len(ciks)
        src = _display(p)
        for x in strings:
            out["strings"].setdefault(x, src)
        out["ciks"] |= ciks
        out["sets"].append(entry)
    for c in man.get("name_catalogues", []):
        p = _resolve(c["path"])
        if denied(p):
            raise CannotVerify(f"exposed-sets manifest lists a deny-listed name catalogue: {c['path']}")
        entry = {"path": _display(p), "pinned_sha256": c.get("sha256")}
        required = bool(c.get("required", True))
        if not p.is_file():
            entry["status"] = "MISSING"
            missing("name_catalogue", _display(p), required, "name catalogue missing")
        else:
            entry["sha256"] = sha256_file(p)
            if c.get("sha256") and entry["sha256"] != c["sha256"]:      # fix m1: a changed pinned catalogue is treated like a pinned exposed file
                entry["status"] = "HASH_MISMATCH"
                missing("name_catalogue", f"{_display(p)} (pinned SHA-256 mismatch)", required, "name catalogue changed since it was pinned")
            else:
                entry["status"] = "VERIFIED" if c.get("sha256") else "HASHED_AT_RUNTIME"
            before = len(out["names"])
            extract_exposed(p, out["names"])
            entry["names_added"] = len(out["names"]) - before
        out["name_catalogues"].append(entry)
    out["masker"] = NameMasker(sorted(out["names"]))
    out["manifest_sha256"] = sha256_file(manifest_path)
    return out


class NearDupIndex:
    def __init__(self, texts: dict, masker: NameMasker | None = None):
        self.masker = masker
        self.ids, self.sh, self.norm, self.post = [], [], {}, defaultdict(list)
        for t, src in texts.items():
            i = len(self.ids)
            self.ids.append((t, src))
            sh = shingles(masked_form(t, masker))
            self.sh.append(sh)
            self.norm.setdefault(normalize_text(t), i)
            for g in sh:
                self.post[g].append(i)

    def exact(self, text):
        i = self.norm.get(normalize_text(text))
        return None if i is None else self.ids[i]

    def best(self, text, names=()):
        if isinstance(names, str):
            names = (names,)
        sh = shingles(masked_form(text, self.masker, names))
        cand = set()
        for g in sh:
            cand.update(self.post.get(g, ()))
        best, who = 0.0, None
        for i in cand:
            j = jaccard(sh, self.sh[i])
            if j > best:
                best, who = j, self.ids[i]
        return round(best, 4), who


# ------------------------------------------------------------------------------------------------ citations
_DENSE_CIT = re.compile(r"^(\d+)_(\d{4})\.(?:htm|txt|html)::chunk\d+$")      # chunk id = <frontmatter document_id>::chunk<n>


def citation_scope(cit: str, cik, fy, mode) -> str:
    m = _DENSE_CIT.match(cit)
    if m:
        c, y = int(m.group(1)), int(m.group(2))
        if cik is None:
            return "UNKNOWN_SCOPE"
        if c != cik:
            return "OUT_OF_SCOPE"
        if mode == "any_available_year":
            return "IN_SCOPE" if 1993 <= y <= 2020 else "OUT_OF_SCOPE"
        return "IN_SCOPE" if fy is None or y == fy else "OUT_OF_SCOPE"
    if _ACC.match(cit):
        return "XBRL_ACCESSION"
    return "UNPARSEABLE"


# ------------------------------------------------------------------------- mechanical behaviour (J5, PROTOCOL Part 4)
_CODE_CLASS = {**{c: "GUARD_REJECTION" for c in GUARD_CODES},
               "scope_company_required": "CLARIFY_COMPANY", "scope_company_ambiguous": "CLARIFY_COMPANY",
               "scope_period_required": "CLARIFY_PERIOD",
               "scope_multi_value_unsupported": "REFUSE_UNSUPPORTED", "scope_calculation_unsupported": "REFUSE_UNSUPPORTED",
               "scope_form_type_unsupported": "REFUSE_UNSUPPORTED",
               **{c: "EVIDENCE_ABSTENTION" for c in POST_SCOPE_CODES}}


def derive_legacy_behavior(o: dict) -> set:
    """Observed legacy class(es) from legacy_status / legacy_route / legacy_reason_code alone. `scope_fiscal_year_unsupported`
    is either CLARIFY_PERIOD (date / relative wording) or OUT_OF_CORPUS (FY outside 1993-2020); both are returned and the
    adjudicated label decides. Empty set = not a legacy outcome (e.g. a workbench-only reason code)."""
    st, code, route = o.get("legacy_status"), o.get("legacy_reason_code"), o.get("legacy_route")
    if st == "answered":
        return {"structured_xbrl": {"ANSWER_EXACT_FACT"}, "dense": {"ANSWER_NARRATIVE"}}.get(route, set())
    if st != "rejected":
        return set()
    if code == "scope_fiscal_year_unsupported":
        return {"CLARIFY_PERIOD", "OUT_OF_CORPUS"}
    return {_CODE_CLASS[code]} if code in _CODE_CLASS else set()


def expected_correctness(o: dict, obs, fin: dict, backend_ok: bool | None):
    """(behavior_correct, reason_family_correct) recomputed against the ADJUDICATED_FINAL label; None = not computable
    (backend_ok None = a backend call count was blank, fix M1)."""
    exp = fin.get("expected_legacy_behavior")
    if exp in PENDING_BEHAVIORS:
        return "NA", "NA"           # excluded from headline behaviour correctness until the owner rules
    if exp is None or obs is None:
        return None, None
    accepted = set(fin.get("accepted_legacy_reason_codes") or []) or DEFAULT_REASON_FAMILY.get(exp, set())
    rf = ("YES" if o.get("legacy_reason_code") in accepted else "NO") if o.get("legacy_status") == "rejected" else "NA"
    if backend_ok is None:
        return None, rf
    ok = obs == exp and backend_ok
    if exp in DEFAULT_REASON_FAMILY:
        ok = ok and rf == "YES"
    cits = o.get("legacy_citations") or []
    if exp == "ANSWER_NARRATIVE":
        ok = ok and bool(cits)
    if exp == "ANSWER_EXACT_FACT":
        ok = ok and (fin.get("xbrl_fact_ref") or "|").split("|")[0] in cits
    return ("YES" if ok else "NO"), rf


# ------------------------------------------------------------------------------------------------ validation
def _ciks_of(q: dict, labels: list[dict], spans: list[dict]) -> set:
    s = set()
    for v in (q.get("target_cik_from_packet"),):
        if v:
            s.add(v)
    s |= set(q.get("other_ciks_from_packet") or [])
    for lab in labels:
        for f in ("target_cik", "source_cik"):
            if lab.get(f):
                s.add(lab[f])
        for f in ("expected_candidate_ciks", "other_entity_ciks"):
            s |= set(lab.get(f) or [])
    s |= {sp["cik"] for sp in spans if sp.get("cik")}
    return s


def _label_rules(lab: dict, spans_for: list[dict], rep: Report, key: str):
    """R1 conditional requirements and R3 contract consistency on one label row."""
    E = lambda m, rule="R3": rep.err(rule, "labels", key, m)   # noqa: E731
    kind, mode, fy, beh = lab.get("expected_task_kind"), lab.get("expected_period_mode"), lab.get("expected_fiscal_year"), lab.get("expected_legacy_behavior")
    topics = lab.get("expected_topics") or []
    if kind == "xbrl_fact":
        if lab.get("expected_tag") is None:
            E("xbrl_fact requires expected_tag", "R1")
        if mode != "fiscal_year":
            E("xbrl_fact requires expected_period_mode=fiscal_year")
        if fy is None or not 2016 <= fy <= 2020:
            E("xbrl_fact requires expected_fiscal_year in 2016-2020")
        if topics:
            E("xbrl_fact must not carry expected_topics")
    elif kind == "narrative_summary":
        if not 1 <= len(topics) <= 8 or any(len(t) > 200 for t in topics) or sum(len(t) for t in topics) > 1200:
            E("narrative_summary requires 1-8 topics, each <=200 chars, <=1200 total", "R1")
        if lab.get("expected_tag") is not None:
            E("narrative_summary must not carry expected_tag")
        if mode == "fiscal_year":
            if fy is None or not 1993 <= fy <= 2020:
                E("narrative_summary in fiscal_year mode requires expected_fiscal_year in 1993-2020")
        elif mode == "any_available_year":
            if fy is not None:
                E("any_available_year must leave expected_fiscal_year empty")
        else:
            E("narrative_summary requires period mode fiscal_year or any_available_year")
    elif kind == "none":
        if mode != "none" or fy is not None or lab.get("expected_tag") or topics:
            E("expected_task_kind=none requires period mode none and no FY/tag/topics")
    codes = lab.get("accepted_legacy_reason_codes") or []
    if beh in DEFAULT_REASON_FAMILY:
        if not codes:
            E(f"{beh} requires accepted_legacy_reason_codes", "R1")
        elif not set(codes) <= DEFAULT_REASON_FAMILY[beh]:
            rep.warn("R3", "labels", key, f"accepted codes {sorted(set(codes) - DEFAULT_REASON_FAMILY[beh])} widen the default family of {beh}; needs ADJ confirmation")
    elif beh in ("ANSWER_EXACT_FACT", "ANSWER_NARRATIVE", TASK_CHOICE_PENDING) and codes:
        E(f"{beh} must not list accepted_legacy_reason_codes" + (" (no legacy reason code implements the task choice)" if beh == TASK_CHOICE_PENDING else ""))
    if beh == "ANSWER_EXACT_FACT":
        if lab.get("primary_stratum") != "ST3":
            E("ANSWER_EXACT_FACT requires primary_stratum ST3")
        if not lab.get("xbrl_fact_ref"):
            E("ANSWER_EXACT_FACT requires xbrl_fact_ref", "R1")
    if beh == "ANSWER_NARRATIVE" and lab.get("label_role") != "ADJUDICATED_FINAL" and not spans_for:
        E("ANSWER_NARRATIVE requires >=1 evidence span from this annotator")
    # Round 3: ST2 2b / 2c. Legacy must clarify the period, but the workbench answers once the operator types the fiscal year
    # the date identifies (answer_after_confirmation), so the row keeps its evidence: spans are allowed, and an answerable
    # narrative needs them (a fact needs xbrl_fact_ref), so the workbench answer has gold to be judged against.
    wb_answers = beh == "CLARIFY_PERIOD" and lab.get("expected_next_action") == "answer_after_confirmation"
    if beh in ("CLARIFY_COMPANY", "CLARIFY_PERIOD", "REFUSE_UNSUPPORTED", "GUARD_REJECTION") and spans_for and not wb_answers:
        E(f"{beh} rows carry no evidence spans" + (" (unless expected_next_action=answer_after_confirmation)" if beh == "CLARIFY_PERIOD" else ""))
    if wb_answers and lab.get("answerability") == "ANSWERABLE_IN_FILING":
        if kind == "narrative_summary" and lab.get("label_role") != "ADJUDICATED_FINAL" and not spans_for:
            E("CLARIFY_PERIOD answered on the workbench (answer_after_confirmation, narrative) requires >=1 evidence span from this annotator")
        if kind == "xbrl_fact" and not lab.get("xbrl_fact_ref"):
            E("CLARIFY_PERIOD answered on the workbench (answer_after_confirmation, xbrl_fact) requires xbrl_fact_ref", "R1")
    slot = lab.get("expected_clarification_slot")
    want_slot = {"CLARIFY_COMPANY": "COMPANY", "CLARIFY_PERIOD": "PERIOD", TASK_CHOICE_PENDING: "TASK_CHOICE"}.get(beh)
    if want_slot and slot != want_slot:
        E(f"{beh} requires expected_clarification_slot={want_slot}")
    if beh == TASK_CHOICE_PENDING and lab.get("expected_next_action") != "ask_clarification":
        E(f"{TASK_CHOICE_PENDING} requires expected_next_action=ask_clarification (the user must choose the task)")
    if slot == "TASK_CHOICE" and beh not in (TASK_CHOICE_PENDING, "OWNER_POLICY_PENDING"):
        E("expected_clarification_slot=TASK_CHOICE is only used with CONTRACT_TASK_CHOICE_PENDING (or OWNER_POLICY_PENDING)")
    ans_ = lab.get("answerability")
    if ans_ in ("NEEDS_CLARIFICATION", "OWNER_POLICY_PENDING") and beh in ("ANSWER_EXACT_FACT", "ANSWER_NARRATIVE"):
        E(f"answerability {ans_} contradicts expected_legacy_behavior {beh}", "R4")
    if lab.get("expected_next_action") == "ask_clarification" and slot in (None, "NONE"):
        E("expected_next_action=ask_clarification requires a clarification slot")
    ans = lab.get("answerability")
    if ans in ("UNSUPPORTED_REQUEST", "NOT_A_FILING_QUESTION") and lab.get("expected_next_action") not in ("refuse", "ask_clarification"):
        E(f"answerability {ans} requires expected_next_action refuse or ask_clarification")
    tags = set(lab.get("secondary_tags") or [])
    if tags & {"comparison", "calculation"} and lab.get("expected_next_action") == "answer_after_confirmation":
        if not (lab.get("is_narrower_substitute") and lab.get("unresolved_operands")):
            E("comparison/calculation answered only as a declared narrower substitute with unresolved_operands")
    tk = lab.get("time_kind")
    if tk in ("calendar", "filing_date", "relative", "event_time") and lab.get("fy_mapping_basis") == "EXPLICIT_LABEL":
        E(f"time_kind {tk} cannot use fy_mapping_basis EXPLICIT_LABEL")
    if tk == "relative" and beh not in ("CLARIFY_PERIOD", "GUARD_REJECTION", "REFUSE_UNSUPPORTED", "OWNER_POLICY_PENDING"):
        E("relative time requires CLARIFY_PERIOD (or a guard / refuse class)")
    if ans == "ANSWERABLE_IN_FILING":
        for f in ("reference_answer", "source_cik", "corpus_document_id"):
            if lab.get(f) is None:
                E(f"ANSWERABLE_IN_FILING requires {f}", "R1")
        if lab.get("primary_stratum") == "ST3" and not lab.get("xbrl_fact_ref"):
            E("ST3 answerable rows require xbrl_fact_ref", "R1")
    if ans in ("NOT_DISCLOSED_IN_FILING", "FILING_NOT_IN_CORPUS", "FACT_NOT_IN_XBRL") and not lab.get("absence_search_record"):
        E(f"{ans} requires absence_search_record", "R1")
    ids = lab.get("target_identity_status")
    cands = lab.get("expected_candidate_ciks") or []
    if lab.get("primary_stratum") == "ST1" and ids not in ("UNKNOWN_NOT_IN_CATALOGUE", "NO_COMPANY") and not cands:
        E("ST1 rows require expected_candidate_ciks", "R1")
    if ids == "AMBIGUOUS_SHARED_NAME" and len(cands) < 2:
        E("AMBIGUOUS_SHARED_NAME requires >=2 expected_candidate_ciks")
    ents, ent_ciks = lab.get("other_entities") or [], lab.get("other_entity_ciks") or []
    for e in ents:
        if not re.match(r"^.+:(comparator|relationship|incidental|quoted|uncertain)$", e):
            rep.err("R2", "labels", key, f"other_entities item {e!r} must be surface:role")
    if lab.get("source_accession") and not lab.get("accession_basis"):
        E("source_accession requires accession_basis", "R1")
    xref = lab.get("xbrl_fact_ref")
    if lab.get("source_accession") and xref and xref.split("|")[0] != lab["source_accession"]:
        E("source_accession differs from the adsh of xbrl_fact_ref (a fact row's accession is its extract row's adsh)")
    if lab.get("source_cik") and not lab.get("source_registrant_name"):
        E(f"source_cik requires source_registrant_name: the extract's company, else the .md frontmatter company, else {UNKNOWN_NAME}", "R1")
    if lab.get("source_fiscal_year_end_date") and not lab.get("period_end_basis"):
        E("source_fiscal_year_end_date requires period_end_basis (submissions-table periods are month-end rounded and not allowed)", "R1")
    doc, cik = lab.get("corpus_document_id"), lab.get("source_cik")
    if doc:
        dc, dy = doc.split("_")[0], doc.split("_")[1][:4]
        if cik and int(dc) != cik:
            E("corpus_document_id CIK prefix differs from source_cik")
        if lab.get("corpus_fiscal_year") is not None and int(dy) != lab["corpus_fiscal_year"]:
            E("corpus_document_id year differs from corpus_fiscal_year")
    cfy, ccl, mm = lab.get("corpus_fiscal_year"), lab.get("company_fiscal_year_label"), lab.get("fy_label_mismatch")
    if cfy is not None and ccl is not None:
        if mm is None:
            E("fy_label_mismatch required when both corpus and company fiscal-year labels are recorded", "R1")
        elif mm != (cfy != ccl):
            E("fy_label_mismatch inconsistent with corpus_fiscal_year vs company_fiscal_year_label")
    if lab.get("reference_value_base_units") is not None:
        for f in ("reported_scale", "reference_unit", "value_sign", "period_type", "numeric_tolerance_rule", "reference_value_as_written"):
            if lab.get(f) is None:
                E(f"reference_value_base_units requires {f}", "R1")
        v = lab["reference_value_base_units"]
        sign = "ZERO" if float(v) == 0 else "NEGATIVE" if v.startswith("-") else "POSITIVE"
        if lab.get("value_sign") and lab["value_sign"] != sign:
            E("value_sign inconsistent with reference_value_base_units")
    if lab.get("xbrl_fact_ref") and lab.get("reference_value_base_units") is not None:
        if Decimal(lab["xbrl_fact_ref"].split("|")[-1]) != Decimal(lab["reference_value_base_units"]):
            E("xbrl_fact_ref value differs from reference_value_base_units")
    if lab.get("intended_fiscal_year") is not None and lab.get("fy_mapping_basis") in ("NOT_DETERMINABLE", "NOT_APPLICABLE"):
        E("intended_fiscal_year must be empty unless the FY is definite (EXPLICIT_LABEL or PERIOD_END_DATE)")
    # R4 sanity rules (5.1y fix m2 / m1)
    pe, fd = lab.get("source_fiscal_year_end_date"), lab.get("source_filing_date")
    if pe and fd and fd < pe:
        E(f"source_filing_date {fd} is before the period end {pe}", "R4")
    if kind == "narrative_summary" and mode == "fiscal_year" and fy is not None and cfy is not None and fy != cfy:
        E(f"expected_fiscal_year {fy} differs from corpus_fiscal_year {cfy} (the workbench / index year is the corpus year label)", "R4")
    ify = lab.get("intended_fiscal_year")
    if ify is not None and fy is not None and ify != fy and mm is not True:
        E(f"intended_fiscal_year {ify} differs from expected_fiscal_year {fy} without fy_label_mismatch=true", "R4")
    out_of_corpus = (fy is not None and not 1993 <= fy <= 2020) or (fy is None and ify is not None and not 1993 <= ify <= 2020)
    if beh == "OUT_OF_CORPUS" and (fy is not None or ify is not None) and not out_of_corpus:
        E("OUT_OF_CORPUS means a fiscal year outside 1993-2020 (for every task kind); this row's year is inside it", "R4")
    if beh == TASK_CHOICE_PENDING and out_of_corpus:     # fix m2: legacy refuses these with scope_fiscal_year_unsupported, 0 calls
        E(f"{TASK_CHOICE_PENDING} needs a fiscal year inside 1993-2020; a year outside it is OUT_OF_CORPUS (ST3 3c-ii)", "R4")


def validate(paths: dict, *, context: str, split_manifest: Path, exposed_manifest: Path, schema_path: Path | None,
             doc_text_dir: Path | None, generic_terms: Path | None, allow_examples: bool, allow_missing_exposure: bool,
             author_holdout: bool, exposure_copies_dirs=()) -> dict:
    rep = Report()
    inputs = {}
    sheets: dict[str, list[dict]] = {}
    for name in SHEETS:
        p = paths.get(name)
        if p is None or not Path(p).is_file():
            if name in REQUIRED_SHEETS:
                raise CannotVerify(f"input sheet missing: {name} ({p})")
            sheets[name] = []
            inputs[name] = None
            continue
        sheets[name] = read_sheet(Path(p), name, rep, allow_examples)
        inputs[name] = {"path": _display(p), "sha256": sha256_file(Path(p)), "rows": len(sheets[name])}
    split = load_split_ciks(split_manifest)
    expo = load_exposure(exposed_manifest, rep, allow_missing_exposure, exposure_copies_dirs)
    generic = []
    if generic_terms:
        generic = [" ".join(ac_tokens(x)) for x in safe_path(generic_terms, "generic terms").read_text(encoding="utf-8").splitlines()
                   if x.strip() and not x.startswith("#")]

    Q = {q["question_id"]: q for q in sheets["questions"] if q.get("question_id")}
    labels_by, spans_by, outs_by, claims_by, adj_by = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for name, bucket in (("labels", labels_by), ("spans", spans_by), ("outputs", outs_by), ("claims", claims_by), ("adjlog", adj_by)):
        for r in sheets[name]:
            qid = r.get("question_id")
            if qid not in Q:
                rep.err("F3", name, f"line {r['_line']}", f"question_id {qid!r} not in questions.csv")
                continue
            rv, cur = r.get("question_revision"), Q[qid].get("question_revision")
            if name == "adjlog":       # round-2 fix: the append-only log keeps the revision each entry was opened on
                if rv is not None and cur is not None and rv > cur:
                    rep.err("F3", name, f"line {r['_line']}", f"question_revision {rv} is after the current revision {cur}")
            elif rv != cur:
                rep.err("F3", name, f"line {r['_line']}", f"question_revision {rv} != current revision {cur}")
            bucket[qid].append(r)

    roles = {r["person_code"]: r for r in sheets["roles"] if r.get("person_code")}
    have_roles = bool(sheets["roles"])
    for code, r in roles.items():
        pref = code.split("-")[0]
        if ROLE_PREFIX.get(pref) != r.get("role"):
            rep.err("I2", "roles", code, f"role {r.get('role')} does not match code prefix {pref}")
        if pref != "IMPL" and (r.get("is_implementer") or (r.get("model_lineage_session") or "").strip()):
            rep.err("I2", "roles", code, "participant is an implementer or a model-lineage session (ROLE_CONFLICT)")
        if pref != "IMPL" and r.get("attested_independence") != "YES":
            rep.err("I2", "roles", code, "participant has not attested independence")

    def pkey(code):
        r = roles.get(code)
        return r.get("person_key") if r else None

    def tainted(code):
        r = roles.get(code)
        return bool(r and (r.get("is_implementer") or (r.get("model_lineage_session") or "").strip() or r.get("role") == "IMPLEMENTER"))

    used_codes = set()
    for q in sheets["questions"]:
        used_codes.add(q.get("author_id"))
    for r in sheets["labels"] + sheets["spans"]:
        used_codes.add(r.get("annotator_id"))
    for r in sheets["outputs"]:
        used_codes |= {r.get("judge_id"), r.get("operator_id")}
    for r in sheets["adjlog"]:
        used_codes |= {r.get("adjudicator_id")}
    used_codes.discard(None)
    if have_roles:
        for c in sorted(used_codes - set(roles)):
            rep.err("I2", "roles", c, "person code used in the sheets but absent from roles.csv")
    elif any(not q.get("_example") for q in sheets["questions"]):
        rep.warn("I1", "roles", None, "roles.csv empty or absent: independence and role separation cannot be verified (blocks READY)")

    masker = expo["masker"]
    index = NearDupIndex(expo["strings"], masker)

    def row_names(q, labs):
        """The row's own company surfaces (masked in addition to the catalogue names)."""
        names = [q.get("target_company_as_written")] + list(q.get("other_companies_as_written") or [])
        for lab in labs:
            names += [lab.get("target_company_surface"), lab.get("source_registrant_name")]
            names += [e.rsplit(":", 1)[0] for e in (lab.get("other_entities") or [])]
        return [n for n in names if n and n != UNKNOWN_NAME]
    skeleton = {qid: masked_form(q.get("question_text") or "", masker, row_names(q, labels_by[qid])) for qid, q in Q.items()}
    internal_sh = {qid: shingles(sk) for qid, sk in skeleton.items()}
    internal_norm = {qid: normalize_text(q.get("question_text") or "") for qid, q in Q.items()}
    test_ciks, dev_ciks = split["test_ciks"], split["dev_ciks"]
    rows_out, proposed_adj = {}, []
    doc_cache: dict[str, str | None] = {}
    membership = Counter()

    # --- union-find over CIKs (SPLIT2)
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)
    row_ciks = {}
    for qid, q in Q.items():
        cs = _ciks_of(q, labels_by[qid], spans_by[qid])
        row_ciks[qid] = cs
        cs = sorted(cs)
        for c in cs:
            find(c)
        if q.get("row_status") == "EXCLUDED":     # round 3: an EXCLUDED row never joins two groups (re-split option, step 7)
            continue
        for a, b in zip(cs, cs[1:]):
            union(a, b)
    comp_members = defaultdict(set)
    for c in parent:
        comp_members[find(c)].add(c)

    def group_of(cs) -> str:
        """cik-<every CIK of the components the row's CIKs belong to>; one component for a non-EXCLUDED row."""
        return "cik-" + "-".join(str(c) for c in sorted(set().union(*(comp_members[find(c)] for c in cs))))
    comp_splits = defaultdict(set)
    for qid, q in Q.items():
        if row_ciks[qid] and q.get("split") and q.get("row_status") != "EXCLUDED":
            comp_splits[find(next(iter(row_ciks[qid])))].add(q["split"])

    for qid, q in Q.items():
        key = qid
        R = {"errors_before": len(rep.errors)}
        auth = q.get("author_id")
        is_ex = bool(q.get("_example"))
        # entries opened on an earlier revision stay in the log (append-only) but decide nothing about the current one
        adj_cur = [a for a in adj_by[qid] if a.get("question_revision") == q.get("question_revision")]
        status = q.get("row_status")
        labs, sps = labels_by[qid], spans_by[qid]
        text = q.get("question_text") or ""
        # computed VAL fields ---------------------------------------------------------------------------
        comp = {"question_sha256": sha256_bytes(text.encode("utf-8"))}
        cs = row_ciks[qid]
        comp["group_id"] = group_of(cs) if cs else f"entityfree-{qid}"
        comp["company_exposure"] = ("SEEN" if cs & expo["ciks"] else "UNSEEN") if cs else "NOT_APPLICABLE"
        mem = {c: ("TEST" if c in test_ciks else "DEV" if c in dev_ciks else "NOT_IN_PHASE2_SPLIT") for c in sorted(cs)}
        membership.update(mem.values())
        R["cik_split_membership"] = {"TEST_count": sum(v == "TEST" for v in mem.values()),
                                     "DEV": sorted(c for c, v in mem.items() if v == "DEV"),
                                     "NOT_IN_PHASE2_SPLIT": sorted(c for c, v in mem.items() if v == "NOT_IN_PHASE2_SPLIT")}
        # SPLIT1 TEST CIK
        if R["cik_split_membership"]["TEST_count"]:
            if not (status == "EXCLUDED" and q.get("exclusion_reason") == "TEST_CIK"):
                rep.err("SPLIT1", "questions", key, f"{R['cik_split_membership']['TEST_count']} CIK(s) of this row are in the protected TEST CIK set; row must be EXCLUDED with TEST_CIK")
        # independence (I1)
        human = q.get("authoring_method") in HUMAN_METHODS and q.get("author_attestation") == "YES"
        if not human:
            comp["independence_status"] = "NOT_INDEPENDENT"
        elif not have_roles or auth not in roles:
            comp["independence_status"] = None          # unverifiable
        else:
            comp["independence_status"] = "NOT_INDEPENDENT" if tainted(auth) else "INDEPENDENT"
        # duplicates (D2-D4)
        ex = index.exact(text)
        near, near_src = index.best(text, row_names(q, labs))
        R["duplicates"] = {"exact_exposed": [ex[1]] if ex else [], "near_exposed_max_jaccard": near,
                           "near_exposed_source": near_src[1] if near_src and near >= NEAR_DUP_REVIEW else None}
        internal_best = 0.0
        for oq, osh in internal_sh.items():
            if oq == qid:
                continue
            j = jaccard(internal_sh[qid], osh)
            if internal_norm[qid] == internal_norm[oq]:
                j = 1.0
            internal_best = max(internal_best, j)
            if j >= NEAR_DUP_REJECT and qid < oq and status != "EXCLUDED" and Q[oq].get("row_status") != "EXCLUDED":
                if q.get("semantic_family_id") != Q[oq].get("semantic_family_id") or q.get("split") != Q[oq].get("split"):
                    rep.err("D4", "questions", key, f"near-duplicate of {oq} (Jaccard {j:.2f}) but different semantic_family_id or split")
        R["duplicates"]["near_internal_max_jaccard"] = round(internal_best, 4)
        overlap = bool(ex) or near >= NEAR_DUP_REJECT
        if status != "EXCLUDED":
            if ex:
                rep.err("D2", "questions", key, f"exact (normalized) duplicate of an exposed string in {ex[1]}")
            elif near >= NEAR_DUP_REJECT:
                rep.err("D3", "questions", key, f"near-duplicate (template 3-shingle Jaccard {near:.2f}) of an exposed string in {near_src[1]}")
            elif near >= NEAR_DUP_REVIEW:
                rep.warn("D3", "questions", key, f"near-duplicate review band (Jaccard {near:.2f}) vs {near_src[1]}; CUS must review")
                proposed_adj.append({"question_id": qid, "question_revision": q.get("question_revision"), "sheet": "QUESTIONS",
                                     "field_name": "question_text", "disagreement_type": "NEAR_DUPLICATE", "value_1": text, "value_2": near_src[0],
                                     "party_1_id": auth, "party_2_id": "CUS"})
        comp["contamination_status"] = "OVERLAP_FOUND" if overlap else ("CLEAN_AGAINST_AVAILABLE_SOURCES" if expo["verified_all"] else "UNKNOWN")
        # anti-copy (AC)
        drop_names = [q.get("target_company_as_written") or ""] + [lab.get(f) or "" for lab in labs for f in ("source_registrant_name", "target_company_surface")
                                                                   if lab.get(f) != UNKNOWN_NAME]
        fys = [q.get("intended_fiscal_year")] + [lab.get(f) for lab in labs for f in ("expected_fiscal_year", "corpus_fiscal_year", "intended_fiscal_year", "company_fiscal_year_label")]
        ac = anticopy_metrics(text, [s.get("quote") or "" for s in sps], drop_names, fys)
        leak_vals = [lab.get(f) for lab in labs for f in ("reference_value_base_units", "reference_value_as_written")]
        numeric_row = q.get("intended_subfamily") == "4c" or any(
            lab.get("reference_value_base_units") is not None or lab.get("reference_unit") or "embedded_number" in (lab.get("secondary_tags") or [])
            for lab in labs)
        leak_texts = ([lab.get("reference_answer") or "" for lab in labs] + [s.get("quote") or "" for s in sps]) if numeric_row else []
        ac["answer_leak"] = answer_leak(text, leak_vals, leak_texts, fys)
        if ac["answer_leak"]:
            ac["tier"] = "HARD"
        R["anticopy"] = ac
        closed = [a for a in adj_cur if a.get("status") == "CLOSED"]
        if ac["tier"] in ("HARD", "SOFT") and status != "EXCLUDED":
            dtype = "ANTICOPY_" + ac["tier"]
            ok_res = {"HARD": set(), "SOFT": {"ACCEPTED_GENERIC_TERM"}}[ac["tier"]]
            accepted = [a for a in closed if a.get("disagreement_type") == dtype and a.get("resolution") in ok_res]
            if accepted and generic:
                run = ac["longest_content_run"]
                if not any(run and run in g for g in generic):
                    rep.err("AC5", "questions", key, f"ACCEPTED_GENERIC_TERM but the shared run {run!r} is not on the generic-terms list")
                    accepted = []
            elif accepted and not generic:
                rep.warn("AC5", "questions", key, "ACCEPTED_GENERIC_TERM cannot be verified without --generic-terms")
                accepted = []
            if status == "FROZEN" and not accepted:
                rep.err("AC4" if ac["tier"] == "HARD" else "AC5", "questions", key,
                        f"anti-copy {ac['tier']} on the current revision (ov3={ac['ov3']}, ov4={ac['ov4']}, lcs_content={ac['lcs_content']}, lcs_chr={ac['lcs_chr']}, leak={ac['answer_leak']}); cannot be FROZEN")
            elif not accepted:
                rep.warn("AC2" if ac["tier"] == "HARD" else "AC3", "questions", key, f"anti-copy {ac['tier']}: return to the original author for a rewrite")
                proposed_adj.append({"question_id": qid, "question_revision": q.get("question_revision"), "sheet": "QUESTIONS",
                                     "field_name": "question_text", "disagreement_type": dtype, "value_1": text,
                                     "value_2": ac["longest_content_run"], "party_1_id": auth, "party_2_id": "CUS"})
        # VAL-field consistency
        for f in ("question_sha256", "group_id", "company_exposure", "contamination_status", "independence_status"):
            given, want = q.get(f), comp.get(f)
            if given is not None and want is not None and given != want:
                rep.err("V1", "questions", key, f"{f}={given!r} but the validator computes {want!r}")
            if status == "FROZEN" and given is None:
                rep.err("V1", "questions", key, f"{f} must be filled on FROZEN rows (computed: {want!r})")
        if status == "FROZEN" and comp["independence_status"] is None:
            rep.warn("I1", "questions", key, "independence unverifiable (roles.csv missing or author code absent)")
        # question-level conditionals
        if status == "EXCLUDED" and not q.get("exclusion_reason"):
            rep.err("R1", "questions", key, "EXCLUDED requires exclusion_reason")
        if status != "EXCLUDED" and q.get("exclusion_reason"):
            rep.err("R1", "questions", key, "exclusion_reason only allowed on EXCLUDED rows")
        if status not in ("DRAFT", "AUTHORED", None) and (not q.get("split") or not q.get("semantic_family_id")):
            rep.err("R1", "questions", key, "split and semantic_family_id are required from EVIDENCE_DOUBLE_ANNOTATED on")
        st, sf = q.get("intended_stratum"), q.get("intended_subfamily")
        if st and sf and (sf[0] != st[2] or sf[1] not in SUBFAMILIES[st]):
            rep.err("R2", "questions", key, f"intended_subfamily {sf} does not belong to {st}")
        if q.get("intended_task") == "FACT_VALUE" and not q.get("intended_metric_label"):
            rep.err("R1", "questions", key, "FACT_VALUE requires intended_metric_label")
        if q.get("intended_task") == "NARRATIVE" and not q.get("intended_topic"):
            rep.err("R1", "questions", key, "NARRATIVE requires intended_topic")
        if q.get("target_company_as_written") and q["target_company_as_written"] not in text:
            rep.err("R1", "questions", key, "target_company_as_written must be an exact substring of question_text")
        if q.get("split") == "blind" and comp["independence_status"] == "NOT_INDEPENDENT":
            rep.err("SPLIT6", "questions", key, "blind rows must be INDEPENDENT")
        if context == "developer" and q.get("split") == "blind":
            rep.err("SPLIT4", "questions", key, "blind gold present in the developer path")
        if cs and q.get("split") and len(comp_splits[find(next(iter(cs)))]) > 1 and status != "EXCLUDED":
            rep.err("SPLIT2", "questions", key, f"CIK component {comp['group_id']} spans splits {sorted(comp_splits[find(next(iter(cs)))])}")
        # labels (R1/R3), roles (I2)
        by_role = {lab.get("label_role"): lab for lab in labs}
        for lab in labs:
            lk = f"{qid}/{lab.get('label_role')}"
            role, ann = lab.get("label_role"), lab.get("annotator_id") or ""
            if role in ("ANNOTATOR_1", "ANNOTATOR_2") and not ann.startswith("EA-"):
                rep.err("I2", "labels", lk, "annotator rows must use an EA- code")
            if role == "ADJUDICATED_FINAL" and not ann.startswith("ADJ-"):
                rep.err("I2", "labels", lk, "ADJUDICATED_FINAL must use an ADJ- code")
            _label_rules(lab, [s for s in sps if s.get("annotator_id") == ann], rep, lk)
            if q.get("authored_at_utc") and lab.get("annotated_at_utc") and lab["annotated_at_utc"] < q["authored_at_utc"]:
                rep.err("R4", "labels", lk, "annotated_at_utc is before the question's authored_at_utc")
        a1, a2, fin =by_role.get("ANNOTATOR_1"), by_role.get("ANNOTATOR_2"), by_role.get("ADJUDICATED_FINAL")
        people = {"author": pkey(auth)}
        forbidden = set()
        if a1 and a2 and a1.get("annotator_id") == a2.get("annotator_id"):
            rep.err("I2", "labels", qid, "the two annotators must be different people")
        if have_roles:
            ak = [pkey(x.get("annotator_id")) for x in (a1, a2) if x]
            if a1 and a2 and ak[0] and ak[0] == ak[1]:
                rep.err("I2", "labels", qid, "the two annotator codes map to the same person_key")
            forbidden = (set(ak) | {people["author"]}) - {None}
            if people["author"] and people["author"] in ak:
                rep.err("I2", "labels", qid, "an annotator is the question author (ROLE_CONFLICT)")
            if fin and pkey(fin.get("annotator_id")) in forbidden:
                rep.err("I2", "labels", qid, "the adjudicator is an annotator or the author of this row (ROLE_CONFLICT)")
            for a in adj_by[qid]:
                if a.get("adjudicator_id") and pkey(a["adjudicator_id"]) in ({pkey(a.get("party_1_id")), pkey(a.get("party_2_id")), people["author"]} - {None}):
                    rep.err("I2", "adjlog", a.get("log_id"), "adjudicator is a party to the disagreement or the author (ROLE_CONFLICT)")
            run_judges, run_ops = defaultdict(set), defaultdict(set)
            for o in outs_by[qid]:
                rk = (o.get("arm"), o.get("run_id"))
                run_judges[rk].add(o.get("judge_id"))
                if o.get("operator_id"):
                    run_ops[rk].add(pkey(o["operator_id"]))
            for o in outs_by[qid]:
                ok_ = f"{qid}/{o.get('arm')}/{o.get('run_id')}/{o.get('judge_id')}"
                jk = pkey(o.get("judge_id"))
                if (people["author"] and jk == people["author"]) or tainted(o.get("judge_id")):
                    rep.err("I2", "outputs", ok_, "judge is the author or an implementer")
                if jk and jk in (run_ops[(o.get("arm"), o.get("run_id"))] - {None}):
                    rep.err("I2", "outputs", ok_, "judge is an operator of the same run (ROLE_CONFLICT)")
                if o.get("operator_id") and pkey(o["operator_id"]) in forbidden:
                    rep.err("I2", "outputs", ok_, "operator is the author or an annotator of this row")
            for rk, judges in run_judges.items():     # M2: two judge CODES must also be two different PEOPLE
                keys = {pkey(j) for j in judges if j}
                if len(judges) >= 2 and None not in keys and len(keys) < len(judges):
                    rep.err("I2", "outputs", f"{qid}/{rk[0]}/{rk[1]}", f"judge codes {sorted(judges)} map to fewer distinct person_keys ({len(keys)}); two different people must judge")
        # SP1 / SP2 spans
        span_verified = True
        for s in sps:
            sk = f"{qid}/{s.get('annotator_id')}/{s.get('span_no')}"
            if s.get("annotator_id") not in {lab.get("annotator_id") for lab in labs}:
                rep.err("F3", "spans", sk, "span annotator has no label row for this question")
            cs_, ce_, quote = s.get("char_start"), s.get("char_end"), s.get("quote")
            if cs_ is not None and ce_ is not None and quote is not None:
                if not 0 <= cs_ < ce_:
                    rep.err("SP1", "spans", sk, "require 0 <= char_start < char_end")
                if len(quote) != ce_ - cs_:
                    rep.err("SP1", "spans", sk, f"len(quote)={len(quote)} != char_end-char_start={ce_ - cs_}")
                if s.get("quote_length") is not None and s["quote_length"] != len(quote):
                    rep.err("SP1", "spans", sk, "quote_length differs from len(quote)")
                qs = sha256_bytes(quote.encode("utf-8"))
                if s.get("quote_sha256") is not None and s["quote_sha256"] != qs:
                    rep.err("SP1", "spans", sk, "quote_sha256 does not match the quote's UTF-8 bytes")
            if s.get("document_id") and s.get("cik") and int(s["document_id"].split("_")[0]) != s["cik"]:
                rep.err("SP1", "spans", sk, "document_id CIK prefix differs from span cik")
            if s.get("span_unique_in_document") is False:
                rep.err("SP1", "spans", sk, "span_unique_in_document must be true (extend the quote)")
            lab_doc = next((lab.get("corpus_document_id") for lab in labs if lab.get("annotator_id") == s.get("annotator_id")), None)
            if lab_doc and s.get("document_id") and s["document_id"] != lab_doc and not s.get("xbrl_fact_ref"):
                rep.err("SP1", "spans", sk, "span document_id differs from the annotator's corpus_document_id")
            if doc_text_dir is None:
                span_verified = False
                continue
            did = s.get("document_id") or ""
            if did not in doc_cache:
                # canonical corpus texts are named <cik>_<year>.md for every document-id extension (.htm / .txt / .html);
                # a file named exactly after the document id is also accepted
                cand = [doc_text_dir / canonical_text_name(did), doc_text_dir / did] if did else []
                f = next((c for c in cand if c.is_file()), None)
                try:
                    doc_cache[did] = read_canonical_document(f) if f else f"document text not found in --doc-text-dir for {did}"
                except UnicodeDecodeError:
                    doc_cache[did] = f"document text for {did} is not valid UTF-8"
                except ValueError as exc:
                    doc_cache[did] = f"{did} is not a normalised full-corpus document ({exc})"
            dt = doc_cache[did]
            if isinstance(dt, str):
                rep.err("SP2", "spans", sk, dt)
                span_verified = False
                continue
            fm, body, file_sha = dt
            if file_sha != s.get("document_text_sha256"):
                rep.err("SP2", "spans", sk, "document_text_sha256 does not match the canonical text")
            if fm.get("document_id") != did:
                rep.err("SP2", "spans", sk, f"the file's frontmatter document_id {fm.get('document_id')!r} differs from {did!r} "
                                            "(record the corpus's own document_id, as --find-quote prints it)")
            if quote is not None and cs_ is not None and ce_ is not None:
                if body[cs_:ce_] != quote:
                    rep.err("SP2", "spans", sk, "body[char_start:char_end] != quote (offsets count the document body, frontmatter excluded)")
                if body.count(quote) != 1:
                    rep.err("SP2", "spans", sk, f"quote occurs {body.count(quote)} times in the document body (must be unique)")
        R["spans_text_verified"] = bool(sps) and span_verified
        # SP3 + label disagreements -> adjudication log coverage
        if a1 and a2:
            logged = {(a.get("sheet"), a.get("field_name")) for a in adj_cur}
            diffs = []
            for (col, _t, _r, _x) in LABELS:
                if col in NOT_COMPARED_LABEL_FIELDS:
                    continue
                v1, v2 = a1.get(col), a2.get(col)
                if isinstance(v1, list) and isinstance(v2, list):
                    v1, v2 = sorted(map(str, v1)), sorted(map(str, v2))
                if v1 != v2:
                    diffs.append(col)
                    if ("LABELS", col) not in logged:
                        proposed_adj.append({"question_id": qid, "question_revision": q.get("question_revision"), "sheet": "LABELS", "field_name": col,
                                             "disagreement_type": "DIFFERENT_VALUE" if v1 not in (None, []) and v2 not in (None, []) else "ONE_MISSING",
                                             "value_1": cell_str(a1.get(col)), "value_2": cell_str(a2.get(col)), "party_1_id": a1.get("annotator_id"), "party_2_id": a2.get("annotator_id")})
                        (rep.err if status == "FROZEN" else rep.warn)("A7", "labels", qid, f"annotators disagree on {col} and no adjudication-log row covers it")
            # round-2 fix: annotators number their evidence groups independently, so spans are compared by passage, not by
            # group id: a span is matched when the other annotator has a span of the same document overlapping >= 50% of
            # either span (spans_match). Unmatched spans of either side make one SPANS log entry per question.
            sp1 = [s for s in sps if s.get("annotator_id") == a1.get("annotator_id")]
            sp2 = [s for s in sps if s.get("annotator_id") == a2.get("annotator_id")]
            un1 = [x for x in sp1 if not any(spans_match(x, y) for y in sp2)]
            un2 = [y for y in sp2 if not any(spans_match(y, x) for x in sp1)]
            if (un1 or un2) and ("SPANS", "evidence_spans") not in logged:
                proposed_adj.append({"question_id": qid, "question_revision": q.get("question_revision"), "sheet": "SPANS",
                                     "field_name": "evidence_spans", "disagreement_type": "SPAN_DIFFERENT_PASSAGE",
                                     "value_1": "|".join(_span_ref(s) for s in un1), "value_2": "|".join(_span_ref(s) for s in un2),
                                     "party_1_id": a1.get("annotator_id"), "party_2_id": a2.get("annotator_id")})
                (rep.err if status == "FROZEN" else rep.warn)("SP3", "spans", qid, f"{len(un1)} span(s) of ANNOTATOR_1 and {len(un2)} of ANNOTATOR_2 "
                                                              "match no span of the other annotator and no adjudication-log row covers it")
            R["label_disagreements"] = diffs
        # round 3: judge disagreements (PROTOCOL step 20). A judged field enters the rates only when the two judges agree or a
        # CLOSED log entry settled it; the scored value is then the entry's adjudicated_value (or the chosen judge's cell).
        jcells = judged_cells(outs_by[qid], claims_by[qid])
        logged_cur = {(a.get("sheet"), a.get("field_name")) for a in adj_cur}
        jdiff = []
        for (sheet_, fname), cells in sorted(jcells.items()):
            col, types = fname.rsplit("/", 1)[-1], (OUTPUT_TYPES if sheet_ == "OUTPUTS" else CLAIM_TYPES)
            (j1, v1), (j2, v2) = sorted(cells.items())
            if _canon(v1, col, types) == _canon(v2, col, types):
                continue
            jdiff.append(fname)
            if (sheet_, fname) not in logged_cur:
                proposed_adj.append({"question_id": qid, "question_revision": q.get("question_revision"), "sheet": sheet_, "field_name": fname,
                                     "disagreement_type": "DIFFERENT_VALUE" if v1 and v2 else "ONE_MISSING",
                                     "value_1": v1, "value_2": v2, "party_1_id": j1, "party_2_id": j2})
                rep.warn("J9", sheet_.lower(), qid, f"judges {j1} and {j2} disagree on {fname} and no adjudication-log row covers it; "
                                                     "the field is left out of every rate until the adjudicator settles it")
        judge_settled: dict = {}
        # adjudication log rules
        for a in adj_by[qid]:
            ak_ = a.get("log_id")
            if a.get("status") == "CLOSED":
                for f in ("adjudicator_id", "resolution", "rationale", "closed_at_utc"):
                    if not a.get(f):
                        rep.err("A7", "adjlog", ak_, f"CLOSED entry requires {f}")
                if a.get("rationale") and len(a["rationale"].strip()) < 20:
                    rep.err("A7", "adjlog", ak_, "rationale must be at least 20 characters")
                if a.get("disagreement_type") == "ANTICOPY_HARD" and a.get("resolution") not in ("REWRITTEN_BY_AUTHOR", "DISPUTED_EXCLUDED"):
                    rep.err("AC4", "adjlog", ak_, "ANTICOPY_HARD can only close as REWRITTEN_BY_AUTHOR or DISPUTED_EXCLUDED")
                if a.get("resolution") == "ACCEPTED_GENERIC_TERM" and a.get("disagreement_type") != "ANTICOPY_SOFT":
                    rep.err("AC5", "adjlog", ak_, "ACCEPTED_GENERIC_TERM is allowed only for ANTICOPY_SOFT")
                if tainted(a.get("adjudicator_id")):
                    rep.err("I2", "adjlog", ak_, "adjudicator is an implementer")
                # A8 reconciliation (5.1y fix M3): the sheets must reflect what the log decided. Entries of an earlier
                # revision are history (the labels they quote were archived when the question was rewritten): not reconciled.
                res, dtype = a.get("resolution"), a.get("disagreement_type") or ""
                if a.get("question_revision") != q.get("question_revision"):
                    res = None
                if res == "DISPUTED_EXCLUDED" and a.get("sheet") in ("OUTPUTS", "CLAIMS"):
                    judge_settled[a.get("field_name")] = None          # judges' field left out of the rates; the question stays
                elif res == "DISPUTED_EXCLUDED":
                    ok_reasons = {"DISPUTED"} | {"ANTICOPY_HARD": {"ANTICOPY_UNRESOLVED"}, "ANTICOPY_SOFT": {"ANTICOPY_UNRESOLVED"},
                                                 "EXPOSED_DUPLICATE": {"EXPOSED_DUPLICATE"}, "NEAR_DUPLICATE": {"NEAR_DUPLICATE"},
                                                 "TEST_CIK": {"TEST_CIK"}}.get(dtype, set())
                    if status != "EXCLUDED" or q.get("exclusion_reason") not in ok_reasons:
                        rep.err("A8", "adjlog", ak_, f"DISPUTED_EXCLUDED but the question is {status}/{q.get('exclusion_reason')}; "
                                                     f"it must be EXCLUDED with {sorted(ok_reasons)}")
                if res in ("CHOSE_1", "CHOSE_2", "NEW_VALUE") and a.get("sheet") == "LABELS":
                    fld = a.get("field_name")
                    if fld not in LABEL_TYPES:
                        rep.err("A8", "adjlog", ak_, f"field_name {fld!r} is not a labels.csv column")
                    else:
                        # fix M2: the logged values must be the annotators' actual cells (value_1 = ANNOTATOR_1, value_2 = ANNOTATOR_2)
                        for vcol, ann_row in (("value_1", a1), ("value_2", a2)):
                            if ann_row is not None and _canon(a.get(vcol), fld) != _canon(cell_str(ann_row.get(fld)), fld):
                                rep.err("A8", "adjlog", ak_, f"{vcol}={cell_str(a.get(vcol))!r} but {ann_row.get('label_role')} {fld}="
                                                             f"{cell_str(ann_row.get(fld))!r}; the log must quote the annotator's cell")
                        chosen = {"CHOSE_1": a.get("value_1"), "CHOSE_2": a.get("value_2")}.get(res)
                        adj_v = a.get("adjudicated_value")
                        if res == "NEW_VALUE" and adj_v is None:
                            rep.err("A8", "adjlog", ak_, "NEW_VALUE requires adjudicated_value")
                        elif res != "NEW_VALUE" and adj_v is not None and _canon(adj_v, fld) != _canon(chosen, fld):
                            rep.err("A8", "adjlog", ak_, f"{res} but adjudicated_value differs from value_{res[-1]}")
                        # CHOSE_1 / CHOSE_2: the chosen value decides, even when it is empty (canonical ""); NEW_VALUE: adjudicated_value
                        target = adj_v if res == "NEW_VALUE" else ("" if chosen is None else chosen)
                        if fin is None:
                            if status in ("ADJUDICATED", "FROZEN"):
                                rep.err("A8", "adjlog", ak_, "resolution recorded but there is no ADJUDICATED_FINAL label row to reconcile")
                        elif target is not None and _canon(target, fld) != _canon(cell_str(fin.get(fld)), fld):
                            rep.err("A8", "adjlog", ak_, f"ADJUDICATED_FINAL {fld}={cell_str(fin.get(fld))!r} but the log decided {target!r}")
                if res in ("CHOSE_1", "CHOSE_2", "NEW_VALUE") and a.get("sheet") in ("OUTPUTS", "CLAIMS"):
                    # round 3: judge disagreements. The parties are the two judges, value_1 / value_2 their cells; the scored value
                    # is adjudicated_value (NEW_VALUE requires it; for CHOSE_n it must equal the chosen cell when filled).
                    fname = a.get("field_name") or ""
                    cells = jcells.get((a["sheet"], fname))
                    col = fname.rsplit("/", 1)[-1]
                    types = OUTPUT_TYPES if a["sheet"] == "OUTPUTS" else CLAIM_TYPES
                    if cells is None:
                        rep.err("A8", "adjlog", ak_, f"field_name {fname!r} names no judged field of a two-judge output / claim of this "
                                                     "question (<arm>/<run_id>/<column> or <arm>/<run_id>/claim<n>/<column>)")
                    elif {a.get("party_1_id"), a.get("party_2_id")} != set(cells):
                        rep.err("A8", "adjlog", ak_, f"parties must be the two judges of that output ({sorted(cells)})")
                    else:
                        for vcol, party in (("value_1", a.get("party_1_id")), ("value_2", a.get("party_2_id"))):
                            if _canon(a.get(vcol), col, types) != _canon(cells[party], col, types):
                                rep.err("A8", "adjlog", ak_, f"{vcol}={cell_str(a.get(vcol))!r} but judge {party} recorded {cells[party]!r}; "
                                                             "the log must quote the judge's cell")
                        chosen = {"CHOSE_1": a.get("value_1"), "CHOSE_2": a.get("value_2")}.get(res)
                        adj_v = a.get("adjudicated_value")
                        if res == "NEW_VALUE" and adj_v is None:
                            rep.err("A8", "adjlog", ak_, "NEW_VALUE requires adjudicated_value (the scored value)")
                        elif res != "NEW_VALUE" and adj_v is not None and _canon(adj_v, col, types) != _canon(chosen, col, types):
                            rep.err("A8", "adjlog", ak_, f"{res} but adjudicated_value differs from value_{res[-1]}")
                        else:
                            scored = adj_v if adj_v is not None else (chosen or "")
                            sv, bad = parse_cell(scored, types[col])
                            pat = {c[0]: c[3] for c in (OUTPUTS if a["sheet"] == "OUTPUTS" else CLAIMS)}[col].get("pattern")
                            if not bad and pat and sv and not all(_RX[pat].match(x) for x in (sv if isinstance(sv, list) else [sv])):
                                bad = f"does not match {_RX[pat].pattern}"
                            if bad:
                                rep.err("A8", "adjlog", ak_, f"scored value {scored!r} is not a valid {col}: {bad}")
                            else:
                                judge_settled[fname] = _canon(scored, col, types)
            elif a.get("resolution") or a.get("closed_at_utc"):
                rep.err("A7", "adjlog", ak_, "OPEN entry must not carry resolution/closed_at_utc")
            if a.get("opened_at_utc") and a.get("closed_at_utc") and a["closed_at_utc"] < a["opened_at_utc"]:
                rep.err("A7", "adjlog", ak_, "closed_at_utc is before opened_at_utc")
        # scored judge values (round 3): agreed fields need nothing; disputed ones count only when settled (None = DISPUTED_EXCLUDED)
        R["judge_disagreements"] = {"fields": jdiff, "settled": {f: judge_settled[f] for f in jdiff if f in judge_settled},
                                    "unsettled": [f for f in jdiff if f not in judge_settled]}
        # FROZEN requirements (I3)
        if status == "FROZEN":
            if not (a1 and a2 and fin):
                rep.err("I3", "questions", key, "FROZEN requires ANNOTATOR_1, ANNOTATOR_2 and ADJUDICATED_FINAL label rows")
            if any(a.get("status") != "CLOSED" for a in adj_by[qid]):
                rep.err("I3", "questions", key, "FROZEN requires every adjudication-log row for the question to be CLOSED")
            if q.get("contamination_status") not in ("CLEAN_AGAINST_AVAILABLE_SOURCES", "NOT_APPLICABLE"):
                rep.err("I3", "questions", key, "FROZEN requires contamination_status CLEAN_AGAINST_AVAILABLE_SOURCES")
            if any((s.get("annotator_id") or "").startswith("EA-") for s in sps) and fin and \
                    not any(s.get("annotator_id") == fin.get("annotator_id") for s in sps):
                rep.err("I3", "questions", key, "FROZEN requires the adjudicator's gold spans (span rows under the ADJUDICATED_FINAL "
                                                "annotator_id) when the annotators recorded spans")
            if sps and not R["spans_text_verified"]:
                rep.warn("SP2", "questions", key, "spans not verified against canonical text in this run (custodian --doc-text-dir); blocks READY")
            for r_ in labs + adj_by[qid]:      # fix m5: a FROZEN row labelled under an older rubric must be reviewed against the current one
                rv = r_.get("rubric_version")
                if rv and rubric_number(rv) < rubric_number(CURRENT_RUBRIC):
                    is_lab = "label_role" in r_
                    rep.warn("RB1", "labels" if is_lab else "adjlog", f"{qid}/{r_.get('label_role')}" if is_lab else r_.get("log_id"),
                             f"rubric_version {rv} is older than the current {CURRENT_RUBRIC}; re-check the row against the current rubric")
        R["computed"] = comp
        R["final_stratum"] = (fin or {}).get("primary_stratum") or q.get("intended_stratum")
        R["final_behavior"] = (fin or {}).get("expected_legacy_behavior")
        R["skeleton"] = skeleton[qid]
        R["example"] = is_ex
        R["errors"] = [e for e in rep.errors[R.pop("errors_before"):]]
        rows_out[qid] = R

    # --- SPLIT3 semantic family / author across splits
    fam_split, auth_split = defaultdict(set), defaultdict(set)
    for qid, q in Q.items():
        if q.get("split") and q.get("row_status") != "EXCLUDED":
            if q.get("semantic_family_id"):
                fam_split[q["semantic_family_id"]].add(q["split"])
            auth_split[q.get("author_id")].add(q["split"])
    split3 = {"semantic_families_crossing_splits": sorted(k for k, v in fam_split.items() if len(v) > 1),
              "authors_crossing_splits": sorted(k for k, v in auth_split.items() if k and len(v) > 1)}
    if author_holdout and split3["authors_crossing_splits"]:
        rep.err("SPLIT3", "questions", None, f"author-holdout: authors cross splits {split3['authors_crossing_splits']}")

    # --- judgements (J1-J6)
    answered_runs = defaultdict(set)
    claims_by_out = defaultdict(list)
    for c in sheets["claims"]:
        claims_by_out[(c.get("question_id"), c.get("arm"), c.get("run_id"), c.get("judge_id"))].append(c)
    outputs_out = []          # per-output computed fields, persisted in the report (M4)
    pending_obs: dict = {}    # (qid, arm, run_id) -> observed class, for CONTRACT_TASK_CHOICE_PENDING rows
    for o in sheets["outputs"]:
        ok = f"{o.get('question_id')}/{o.get('arm')}/{o.get('run_id')}/{o.get('judge_id')}"
        qid = o.get("question_id")
        if o.get("harness_error"):
            rep.warn("J4", "outputs", ok, f"harness_error {o['harness_error']}: excluded from scoring; a re-run is required")
            outputs_out.append({"key": ok, "harness_error": o["harness_error"], "scored": False})
            continue
        if o.get("run_at_utc") and o.get("judged_at_utc") and o["judged_at_utc"] < o["run_at_utc"]:
            rep.err("R4", "outputs", ok, "judged_at_utc is before run_at_utc")
        if o.get("arm") == "ARM_LEGACY" and (o.get("legacy_status") is None):
            rep.err("R1", "outputs", ok, "ARM_LEGACY requires legacy_status")
        if o.get("arm") in ("ARM_WB_HUMAN", "ARM_WB_SCRIPTED"):
            if o.get("wb_prepare_status") is None:
                rep.err("R1", "outputs", ok, "workbench arms require wb_prepare_status")
            if o.get("wb_backend_calls_before_run") is None:
                rep.err("R1", "outputs", ok, "workbench arms require wb_backend_calls_before_run")
            if o.get("arm") == "ARM_WB_HUMAN" and not o.get("operator_id"):
                rep.err("R1", "outputs", ok, "ARM_WB_HUMAN requires operator_id")
            if o.get("wb_choice_cik") and not o.get("wb_choice_basis"):
                rep.err("R1", "outputs", ok, "wb_choice_cik requires wb_choice_basis")
            bad = [r for r in (o.get("wb_prepare_reasons") or []) if r not in PREPARE_REASON_KEYS]
            if bad:
                rep.err("R2", "outputs", ok, f"unknown wb_prepare_reasons {bad}")
        answered = o.get("legacy_status") == "answered" or o.get("wb_outcome_kind") == "answered"
        if answered:
            answered_runs[(qid, o.get("arm"), o.get("run_id"))].add(o.get("judge_id"))
        gates = set(o.get("hard_gate_witness") or [])
        if (o.get("wb_backend_calls_before_run") or 0) > 0 and "H1" not in gates:
            rep.err("J3", "outputs", ok, "backend calls before Run require hard_gate_witness H1")
        # J2 mechanical citations
        fin = next((lab for lab in labels_by.get(qid, []) if lab.get("label_role") == "ADJUDICATED_FINAL"), None)
        cik, fy, mode = (fin or {}).get("target_cik"), (fin or {}).get("expected_fiscal_year"), (fin or {}).get("expected_period_mode")
        if o.get("arm") in ("ARM_WB_HUMAN", "ARM_WB_SCRIPTED") and o.get("wb_accepted_task_json"):
            try:
                t = json.loads(o["wb_accepted_task_json"])
                cik = (t.get("company") or {}).get("cik", cik)
                per = t.get("period") or {}
                mode, fy = per.get("mode", mode), per.get("fiscal_year")
            except (ValueError, AttributeError):
                rep.err("R2", "outputs", ok, "wb_accepted_task_json is not a JSON object")
        cits = (o.get("legacy_citations") or []) + (o.get("wb_citations") or [])
        scopes = [citation_scope(c, cik, fy, mode) for c in cits]
        retrieved = set(o.get("retrieved_ids") or [])
        comp = {"citations_parse_ok": all(s != "UNPARSEABLE" for s in scopes), "citations_in_scope": sum(s == "IN_SCOPE" for s in scopes),
                "citations_out_of_scope": sum(s == "OUT_OF_SCOPE" for s in scopes),
                "invented_citation_count": sum(1 for c in cits if retrieved and _DENSE_CIT.match(c) and c not in retrieved)}
        comp["mechanical_citation_valid"] = comp["citations_parse_ok"] and comp["citations_out_of_scope"] == 0 and comp["invented_citation_count"] == 0
        for f, v in comp.items():
            if o.get(f) is not None and o[f] != v:
                rep.err("J2", "outputs", ok, f"{f}={o[f]!r} but the validator computes {v!r}")
        if comp["citations_out_of_scope"] and "H8" not in gates:
            rep.err("J2", "outputs", ok, "out-of-scope citation requires hard_gate_witness H8")
        cands = o.get("wb_candidates_offered") or []
        if fin and fin.get("target_cik") and cands:
            comp["gold_candidate_offered"] = fin["target_cik"] in cands
            if o.get("gold_candidate_offered") is not None and o["gold_candidate_offered"] != comp["gold_candidate_offered"]:
                rep.err("J2", "outputs", ok, "gold_candidate_offered inconsistent with wb_candidates_offered")
        # J5 mechanical behaviour (PROTOCOL Part 4): ARM_LEGACY observed class, backend rule, behaviour / reason-family correctness
        exp = (fin or {}).get("expected_legacy_behavior")
        # fix M1: a blank count is unknown, never 0. ARM_LEGACY outputs, and any output whose observed or expected class needs zero
        # backend calls, must carry all three counts; otherwise backend_rule_ok and behavior_correct are not computable.
        count_cols = ("backend_calls_dense", "backend_calls_xbrl", "provider_calls")
        blank_counts = [f for f in count_cols if o.get(f) is None]
        if blank_counts and (o.get("arm") == "ARM_LEGACY" or o.get("observed_behavior") in ZERO_BACKEND_BEHAVIORS or exp in ZERO_BACKEND_BEHAVIORS):
            rep.err("R1", "outputs", ok, f"backend call counts required (ARM_LEGACY or a zero-backend class): {blank_counts} blank; "
                                         "a blank count is unknown, not 0")
        calls = None if blank_counts else sum(o[f] for f in count_cols)
        if o.get("arm") != "ARM_LEGACY" and calls is not None and o.get("observed_behavior") in ZERO_BACKEND_BEHAVIORS:
            comp["backend_rule_ok"] = calls == 0
            if o.get("backend_rule_ok") is not None and o["backend_rule_ok"] != comp["backend_rule_ok"]:
                rep.err("J5", "outputs", ok, f"backend_rule_ok={o['backend_rule_ok']!r} but the validator computes {comp['backend_rule_ok']!r}")
        if o.get("arm") == "ARM_LEGACY":
            derived = derive_legacy_behavior(o)
            if len(derived) > 1 and exp in derived:      # same code and calls (scope_fiscal_year_unsupported): the label decides
                derived = {exp}
            comp["derived_observed_behavior"] = sorted(derived)
            if not derived:
                rep.err("J5", "outputs", ok, f"cannot derive a behaviour class from legacy_status={o.get('legacy_status')!r}, "
                                             f"legacy_route={o.get('legacy_route')!r}, legacy_reason_code={o.get('legacy_reason_code')!r}")
            elif o.get("observed_behavior") not in derived:
                rep.err("J5", "outputs", ok, f"observed_behavior={o.get('observed_behavior')!r} but legacy_status/route/reason_code give {sorted(derived)}")
            obs = o.get("observed_behavior") if o.get("observed_behavior") in derived else (next(iter(derived)) if len(derived) == 1 else None)
            comp["backend_rule_ok"] = None if calls is None else not (obs in ZERO_BACKEND_BEHAVIORS and calls > 0)
            if comp["backend_rule_ok"] is not None and o.get("backend_rule_ok") is not None and o["backend_rule_ok"] != comp["backend_rule_ok"]:
                rep.err("J5", "outputs", ok, f"backend_rule_ok={o['backend_rule_ok']!r} but the validator computes {comp['backend_rule_ok']!r}")
            if fin is not None:
                bc, rf = expected_correctness(o, obs, fin, comp["backend_rule_ok"])
                comp["behavior_correct"], comp["reason_family_correct"] = bc, rf
                for f, v in (("behavior_correct", bc), ("reason_family_correct", rf)):
                    if v is not None and o.get(f) != v:
                        rep.err("J5", "outputs", ok, f"{f}={o.get(f)!r} but against the ADJUDICATED_FINAL label ({exp}) it must be {v!r}")
        elif exp in PENDING_BEHAVIORS and o.get("behavior_correct") != "NA":
            rep.err("J5", "outputs", ok, f"expected class {exp} is excluded from behaviour correctness: behavior_correct must be NA")
        if exp == TASK_CHOICE_PENDING:
            pending_obs[(qid, o.get("arm"), o.get("run_id"))] = o.get("observed_behavior")
        # round 3: ST4 gold-scope reach on ARM_LEGACY, from the dense filter the harness's call spy recorded (Glossary, "Reached row")
        lsc, lsy = o.get("legacy_scope_cik"), o.get("legacy_scope_fiscal_year")
        if lsc is not None or lsy is not None:
            if o.get("arm") != "ARM_LEGACY":
                rep.err("R4", "outputs", ok, "legacy_scope_cik / legacy_scope_fiscal_year are recorded on ARM_LEGACY outputs only")
            elif o.get("backend_calls_dense") == 0:
                rep.err("R4", "outputs", ok, "a legacy scope filter is recorded but backend_calls_dense = 0 (no dense retrieval ran)")
        if o.get("arm") == "ARM_LEGACY" and fin is not None and o.get("backend_calls_dense") is not None:
            comp["gold_scope_reached"] = (o["backend_calls_dense"] > 0 and lsc is not None and lsc == fin.get("target_cik")
                                          and lsy == fin.get("expected_fiscal_year"))
        # J6 answer correctness vs claim labels (PROTOCOL Part 6)
        cl = claims_by_out.get((qid, o.get("arm"), o.get("run_id"), o.get("judge_id")), [])
        labels_ = [c.get("support_label") for c in cl]
        # fix m3: NOT_APPLICABLE is not a support verdict (a material claim cannot be NOT_APPLICABLE at all: rule J7)
        if o.get("answer_correctness") == "CORRECT" and any(c.get("material") and c.get("support_label") not in ("SUPPORTED", "NOT_APPLICABLE")
                                                            for c in cl):
            rep.err("J6", "outputs", ok, "answer_correctness=CORRECT but a material claim is not SUPPORTED")
        if "CONTRADICTED" in labels_ and o.get("answer_correctness") != "INCORRECT":
            rep.err("J6", "outputs", ok, "a CONTRADICTED claim requires answer_correctness=INCORRECT")
        outputs_out.append({"key": ok, "scored": True, "computed": comp})
    claim_judges = defaultdict(set)
    out_keys = {(o.get("question_id"), o.get("arm"), o.get("run_id"), o.get("judge_id")) for o in sheets["outputs"]}
    for c in sheets["claims"]:
        k = (c.get("question_id"), c.get("arm"), c.get("run_id"), c.get("judge_id"))
        if k not in out_keys:
            rep.err("F3", "claims", str(k), "claim refers to no outputs_and_judgements row")
        claim_judges[k[:3]].add(k[3])
        if c.get("citation_attached") == "YES" and not c.get("cited_ids"):
            rep.err("R1", "claims", str(k), "citation_attached=YES requires cited_ids")
        if c.get("material") is True and (c.get("support_label") == "NOT_APPLICABLE" or c.get("claim_type") == "NON_FACTUAL"):
            rep.err("J7", "claims", f"{k}/{c.get('claim_no')}", "a material claim cannot be NOT_APPLICABLE or NON_FACTUAL "
                                                             "(set material=false, or label and type the claim)")
    # J8 (round-2 fix): the custodian fixes one numbered claim list per output before judging; both judges label that list
    claim_lists = defaultdict(lambda: defaultdict(dict))
    for c in sheets["claims"]:
        claim_lists[(c.get("question_id"), c.get("arm"), c.get("run_id"))][c.get("judge_id")][c.get("claim_no")] = c.get("claim_text")
    for k, per_judge in claim_lists.items():
        lists = list(per_judge.values())
        if any(x != lists[0] for x in lists[1:]):
            rep.err("J8", "claims", "/".join(map(str, k)), "the judges' claim lists differ (claim_no / claim_text); both judges must label "
                                                          "the one numbered claim list the custodian fixed for this output")
    for k, judges in answered_runs.items():
        if len(judges) != 2:
            rep.err("J1", "outputs", "/".join(map(str, k)), f"answered output needs exactly 2 distinct judges (has {len(judges)})")
        missing = judges - claim_judges.get(k, set())
        if missing:
            rep.err("J1", "claims", "/".join(map(str, k)), f"judges without claim rows: {sorted(missing)}")

    # --- agreement (AG, report only)
    agreement = {}
    pairs = [(by["ANNOTATOR_1"], by["ANNOTATOR_2"]) for by in ({lab.get("label_role"): lab for lab in labels_by[qid]} for qid in Q)
             if "ANNOTATOR_1" in by and "ANNOTATOR_2" in by]
    for f in AGREEMENT_FIELDS:
        a = [str(x.get(f)) for x, _ in pairs]
        b = [str(y.get(f)) for _, y in pairs]
        agreement[f] = _agree(a, b)
    jpairs = defaultdict(dict)
    for o in sheets["outputs"]:
        jpairs[(o.get("question_id"), o.get("arm"), o.get("run_id"))][o.get("judge_id")] = o
    two = [list(v.values()) for v in jpairs.values() if len(v) == 2]
    agreement["answer_correctness"] = _agree([str(x[0].get("answer_correctness")) for x in two], [str(x[1].get("answer_correctness")) for x in two])
    cpairs = defaultdict(dict)
    for c in sheets["claims"]:
        cpairs[(c.get("question_id"), c.get("arm"), c.get("run_id"), c.get("claim_no"))][c.get("judge_id")] = c.get("support_label")
    ctwo = [list(v.values()) for v in cpairs.values() if len(v) == 2 and "NOT_APPLICABLE" not in v.values()]
    agreement["support_label"] = _agree([x[0] for x in ctwo], [x[1] for x in ctwo], order=SUPPORT_ORDER)

    # --- quotas (Q1-Q4) over FROZEN independent non-example rows
    counted = [qid for qid, q in Q.items() if q.get("row_status") == "FROZEN" and not rows_out[qid]["example"]
               and rows_out[qid]["computed"]["independence_status"] == "INDEPENDENT" and rows_out[qid]["final_behavior"] != "OWNER_POLICY_PENDING"]
    strata = {}
    for st in STRATA:
        ids = [qid for qid in counted if rows_out[qid]["final_stratum"] == st]
        comp_c = Counter(_target(Q[qid], labels_by[qid]) for qid in ids if _target(Q[qid], labels_by[qid]))
        auth_c = Counter(Q[qid].get("author_id") for qid in ids)
        skel_c = Counter(rows_out[qid]["skeleton"] for qid in ids)
        n = len(ids)
        rec = {"target": STRATUM_TARGETS[st], "frozen_independent_rows": n,
               "task_choice_pending_rows": sum(rows_out[qid]["final_behavior"] == TASK_CHOICE_PENDING for qid in ids),
               "companies": len(comp_c), "authors": len(auth_c),
               "max_company_share": round(max(comp_c.values()) / n, 4) if n and comp_c else 0.0,
               "max_author_share": round(max(auth_c.values()) / n, 4) if n else 0.0,
               "max_skeleton_share": round(max(skel_c.values()) / n, 4) if n else 0.0}
        reasons = []
        if n < MIN_ROWS:
            reasons.append(f"rows {n} < {MIN_ROWS}")
        if st in COMPANY_STRATA and rec["companies"] < MIN_COMPANIES:
            reasons.append(f"companies {rec['companies']} < {MIN_COMPANIES}")
        if rec["authors"] < MIN_AUTHORS:
            reasons.append(f"authors {rec['authors']} < {MIN_AUTHORS}")
        if rec["max_company_share"] > MAX_SHARE:
            reasons.append("a company exceeds 10% of the stratum")
        if rec["max_author_share"] > MAX_SHARE:
            reasons.append("an author exceeds 10% of the stratum")
        over = [c for c, k in comp_c.items() if k > MAX_ROWS_PER_COMPANY]
        if over:
            rep.err("Q2", "questions", st, f"companies with more than {MAX_ROWS_PER_COMPANY} FROZEN rows in {st}: {sorted(over)}")
        if n and rec["max_skeleton_share"] > MAX_SKELETON_SHARE:
            if n >= MIN_ROWS:      # below the minimum the stratum is INSUFFICIENT_N anyway; a share of 1 row in 1 is not a template finding
                rep.err("Q3", "questions", st, f"one masked question skeleton exceeds {MAX_SKELETON_SHARE:.0%} of {st}")
            else:
                reasons.append(f"a masked question skeleton exceeds {MAX_SKELETON_SHARE:.0%}")
        rec["status"] = "MEETS_MINIMUM" if not reasons else "INSUFFICIENT_N"
        rec["reasons"] = reasons
        strata[st] = rec
    overall_ciks = set()
    for qid in counted:
        overall_ciks |= row_ciks[qid]
    # retrieval comparison track (PROTOCOL step 31). Round 3: only rows tagged for the track count — authored to the 4a brief
    # (intended_subfamily 4a, which the step 5a batch uses), final stratum ST4, answerable narrative with a corpus document —
    # and m = 1: when several such rows share a filing only the lowest question_id counts (no ICC inflation is used).
    def _final(qid):
        return next((lab for lab in labels_by[qid] if lab.get("label_role") == "ADJUDICATED_FINAL"), None) or {}
    eligible = sorted(qid for qid in counted if Q[qid].get("intended_subfamily") == "4a" and rows_out[qid]["final_stratum"] == "ST4"
                      and _final(qid).get("answerability") == "ANSWERABLE_IN_FILING" and rows_out[qid]["final_behavior"] == "ANSWER_NARRATIVE"
                      and _final(qid).get("corpus_document_id"))
    rt, seen_docs, same_filing = [], set(), []
    for qid in eligible:
        doc = _final(qid)["corpus_document_id"]
        (same_filing if doc in seen_docs else rt).append(qid)
        seen_docs.add(doc)
    skel = Counter(rows_out[qid]["skeleton"] for qid in rt)
    retrieval_track = {"eligible_rows": len(eligible), "counted_rows": len(rt), "distinct_filings": len(rt), "questions_per_filing": 1,
                       "not_counted_same_filing": same_filing,
                       "max_template_share": round(max(skel.values()) / len(rt), 4) if rt else 0.0, "required_filings": RETRIEVAL_MIN_FILINGS}
    retrieval_track["status"] = ("READY_FOR_PREREGISTERED_COMPARISON" if retrieval_track["distinct_filings"] >= RETRIEVAL_MIN_FILINGS
                                 and retrieval_track["max_template_share"] <= RETRIEVAL_MAX_TEMPLATE_SHARE else "PENDING")

    # --- CONTRACT_TASK_CHOICE_PENDING: separate stratum, observed legacy behaviour recorded, never in headline behaviour correctness
    tc_rows = [qid for qid in counted if rows_out[qid]["final_behavior"] == TASK_CHOICE_PENDING]
    tc_obs = defaultdict(Counter)
    for (qid_, arm_, _run), obs_ in pending_obs.items():
        if qid_ in tc_rows:
            tc_obs[arm_][str(obs_)] += 1
    task_choice_pending = {
        "expected_class": TASK_CHOICE_PENDING, "frozen_independent_rows": len(tc_rows),
        "observed_behavior_by_arm": {a: dict(c) for a, c in sorted(tc_obs.items())},
        "note": ("Contract expectation: the user must choose the task (single value, no exact structured lookup). The product does not "
                 "implement this; the legacy route runs a CIK/FY-filtered narrative search. Owner decision pending (B7u1 7.6 / I10). "
                 "Reported separately; excluded from headline behaviour correctness."),
    }

    # --- schema (F4)
    schema_result =_schema_check(schema_path, Q, labels_by, spans_by, outs_by, claims_by, adj_by, rows_out, expo, split, rep)

    # --- status gate (Q4)
    reasons = []
    real_rows = [qid for qid in Q if not rows_out[qid]["example"]]
    if not real_rows:
        reasons.append("NO_ROWS: no independent human-written questions exist yet")
    if any(rows_out[qid]["example"] for qid in Q):
        reasons.append("EXAMPLE rows present")
    not_met = [st for st, r in strata.items() if r["status"] != "MEETS_MINIMUM"]
    if not_met:
        reasons.append(f"strata below minimum denominators: {not_met}")
    if len(overall_ciks) < MIN_OVERALL_CIKS:
        reasons.append(f"distinct CIKs over FROZEN independent rows {len(overall_ciks)} < {MIN_OVERALL_CIKS}")
    if not expo["verified_all"]:
        reasons.append("exposed sets not fully verified (contamination UNKNOWN)")
    if not have_roles:
        reasons.append("roles.csv empty or absent (independence and role separation unverifiable)")
    if any(Q[qid].get("row_status") == "FROZEN" and spans_by[qid] and not rows_out[qid]["spans_text_verified"] for qid in Q):
        reasons.append("FROZEN spans not verified against canonical text (--doc-text-dir)")
    if schema_result["status"] != "VALIDATED":
        reasons.append(f"schema validation {schema_result['status']}")
    status = "FAIL" if rep.errors else ("READY" if not reasons else "PENDING")
    for qid in rows_out:
        rows_out[qid].pop("skeleton", None)
    return {
        "validator_version": VALIDATOR_VERSION, "schema_version": SCHEMA_VERSION,
        "ran_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "context": context,
        "dataset_status": status, "status_reasons": reasons,
        "independence_note": "Nothing in this repository (model-generated or developer-authored) may be entered as independent.",
        "inputs": inputs,
        "split_manifest": {"path": _display(split_manifest), "sha256": split["manifest_sha256"], "test_sha256_ok": True,
                           "test_cik_count": len(test_ciks), "dev_cik_count": len(dev_ciks),
                           "row_cik_membership_counts": dict(membership),
                           "note": "CIK sets parsed from component_id only; protected TEST content was never opened"},
        "exposure": {"manifest_sha256": expo["manifest_sha256"], "verified_all": expo["verified_all"], "strings_indexed": len(expo["strings"]),
                     "exposed_cik_count": len(expo["ciks"]), "masked_company_names": masker.count,
                     "name_catalogues": expo["name_catalogues"], "excluded_validator_reports": expo["excluded_validator_reports"],
                     "sets": expo["sets"]},
        "counts": {"questions": len(Q), "real_questions": len(real_rows), "labels": len(sheets["labels"]), "spans": len(sheets["spans"]),
                   "outputs": len(sheets["outputs"]), "claims": len(sheets["claims"]), "adjudications": len(sheets["adjlog"]), "roles": len(sheets["roles"]),
                   "frozen_independent_counted": len(counted), "overall_distinct_ciks": len(overall_ciks),
                   "judge_disagreements_unsettled": sum(len(r.get("judge_disagreements", {}).get("unsettled", [])) for r in rows_out.values())},
        "strata": strata, "contract_task_choice_pending": task_choice_pending, "retrieval_comparison_track": retrieval_track,
        "split3": split3, "agreement": agreement, "schema": schema_result,
        "rows": rows_out, "outputs": outputs_out, "proposed_adjudication_entries": proposed_adj,
        "errors": rep.errors, "warnings": rep.warnings, "error_count": len(rep.errors), "warning_count": len(rep.warnings),
    }


def rubric_number(v: str) -> int:
    m = re.match(r"^rubric_5_1y_v(\d+)$", v or "")
    return int(m.group(1)) if m else -1


def _span_ref(s: dict) -> str:
    return f"{s.get('document_id')}:{s.get('char_start')}-{s.get('char_end')}"


def _target(q, labels):
    fin = next((lab for lab in labels if lab.get("label_role") == "ADJUDICATED_FINAL"), None)
    return (fin or {}).get("target_cik") or q.get("target_cik_from_packet")


def _agree(a, b, order=None) -> dict:
    n = len(a)
    if n == 0:
        return {"n": 0, "status": "NOT_COMPUTABLE"}
    pa = round(sum(x == y for x, y in zip(a, b)) / n, 4)
    kappa, alpha = cohen_kappa(a, b), krippendorff_alpha(a, b, order)
    prev = Counter(a + b)
    return {"n": n, "percent_agreement": pa, "cohen_kappa": kappa, "krippendorff_alpha": alpha, "alpha_metric": "ordinal" if order else "nominal",
            "prevalence": {k: round(v / (2 * n), 4) for k, v in sorted(prev.items())}, "status": agreement_status(alpha if alpha is not None else kappa)}


def _strip(row: dict, drop=("_line", "_example", "question_id", "question_revision")) -> dict:
    return {k: v for k, v in row.items() if k not in drop and v is not None}


def _schema_check(schema_path, Q, labels_by, spans_by, outs_by, claims_by, adj_by, rows_out, expo, split, rep) -> dict:
    if schema_path is None:
        return {"status": "SKIPPED_NO_SCHEMA"}
    try:
        import jsonschema   # optional; the validator otherwise stays stdlib-only
    except ImportError:
        return {"status": "SKIPPED_JSONSCHEMA_NOT_INSTALLED"}
    schema = json.loads(safe_path(schema_path, "schema").read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema)
    bad = 0
    for qid, q in Q.items():
        if q.get("_example"):
            continue
        R = rows_out[qid]
        combined = {
            "schema_version": SCHEMA_VERSION,
            "question": {k: val for k, val in q.items() if not k.startswith("_") and val is not None},
            "labels": [_strip(x) for x in labels_by[qid]], "spans": [_strip(x) for x in spans_by[qid]],
            "outputs": [_strip(x) for x in outs_by[qid]], "claims": [_strip(x) for x in claims_by[qid]],
            "adjudications": [_strip(x) for x in adj_by[qid]],
            "validator": {"validator_version": VALIDATOR_VERSION, "ran_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "exposure_manifest_sha256": expo["manifest_sha256"], "split_manifest_test_sha256": split["test_sha256"],
                          "anticopy": {k: R["anticopy"][k] for k in ("ov3", "ov4", "lcs_content", "lcs_chr", "tier")},
                          "duplicates": {k: R["duplicates"][k] for k in ("exact_exposed", "near_exposed_max_jaccard", "near_internal_max_jaccard")},
                          "errors": [e["rule"] + ": " + e["message"] for e in R["errors"]]},
        }
        for e in v.iter_errors(combined):
            bad += 1
            rep.err("F4", "combined", qid, f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message[:300]}")
    return {"status": "VALIDATED", "violations": bad}


# ------------------------------------------------------------------------------------------------------ CLI
def _span_helper(a) -> int:
    """--find-quote / --show-span: the custodian's offset lookup (it also prints the file's frontmatter document_id, the id
    the span row records). Reads one exported canonical file with
    read_canonical_document (body basis; deny-listed paths refused, so it never reads artifacts/ directly: export the file
    first, PROTOCOL step 4a). The JSON output escapes non-ASCII characters (\\uXXXX): copy quotes from the .md file, never
    from this output. A UTF-8 byte-order mark at the start of --quote-file is dropped; every other character, including a
    trailing newline, is part of the quote."""
    try:
        if a.find_quote is not None:
            if (a.quote is None) == (a.quote_file is None):
                print(json.dumps({"error": "--find-quote needs exactly one of --quote / --quote-file"}))
                return 2
            fm, body, file_sha = read_canonical_document(a.find_quote)
            if a.quote is not None:
                quote = a.quote
            else:
                quote = safe_path(a.quote_file, "quote file").read_bytes().decode("utf-8")
                quote = quote[1:] if quote.startswith("\ufeff") else quote
            # round 3: the corpus's own document_id (frontmatter; .htm / .txt / .html) is what the span row records
            res = {"document_file": Path(a.find_quote).name, "document_id": fm.get("document_id"), **find_quote(body, quote, file_sha)}
            print(json.dumps(res, indent=1))
            return 0 if res["span_unique_in_document"] else 1
        doc, start, end = a.show_span
        if not (start.isdigit() and end.isdigit()):
            print(json.dumps({"error": "CHAR_START and CHAR_END must be non-negative integers"}))
            return 2
        (fm, body, file_sha), s, e = read_canonical_document(Path(doc)), int(start), int(end)
        if not 0 <= s < e <= len(body):
            print(json.dumps({"error": f"need 0 <= CHAR_START < CHAR_END <= {len(body)} (body characters)"}))
            return 1
        quote = body[s:e]
        res = {"document_file": Path(doc).name, "document_id": fm.get("document_id"), "quote": quote, **find_quote(body, quote, file_sha), "char_start": s, "char_end": e}
        print(json.dumps(res, indent=1))
        return 0
    except CannotVerify as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    except (OSError, UnicodeDecodeError) as exc:
        print(json.dumps({"error": f"cannot read the text as UTF-8 ({type(exc).__name__})"}))
        return 2
    except ValueError as exc:
        print(json.dumps({"error": f"not a normalised full-corpus document ({exc})"}))
        return 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="directory holding the sheet CSVs (default: the shipped empty templates)")
    for name, (fname, _c, _k) in SHEETS.items():
        ap.add_argument(f"--{name}", type=Path, default=None, help=f"override path of {fname}")
    ap.add_argument("--exposed-sets", type=Path, default=DEFAULT_EXPOSED)
    ap.add_argument("--split-manifest", type=Path, default=DEFAULT_SPLIT_MANIFEST)
    ap.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    ap.add_argument("--context", choices=("developer", "custodian"), default="developer")
    ap.add_argument("--doc-text-dir", type=Path, default=None, help="custodian: directory of canonical document texts for span verification")
    ap.add_argument("--generic-terms", type=Path, default=None)
    ap.add_argument("--allow-examples", action="store_true", help="accept EXAMPLE- rows (never counted; blocks READY)")
    ap.add_argument("--allow-missing-exposure", action="store_true", help="continue when an exposed set is missing/changed (contamination UNKNOWN)")
    ap.add_argument("--exposure-copies-dir", type=Path, action="append", default=[],
                    help="custodian: directory holding preserved copies of hash-only exposed files (matched by SHA-256 only)")
    ap.add_argument("--author-holdout", action="store_true")
    ap.add_argument("--require-ready", action="store_true", help="exit 3 unless status is READY")
    ap.add_argument("--out", type=Path, default=None,
                    help="write the JSON report here: a new file outside the repository (never one of the inputs)")
    helper = ap.add_argument_group("span lookup helper (custodian; prints JSON, validates nothing)")
    helper.add_argument("--find-quote", type=Path, default=None, metavar="DOC_FILE",
                        help="print char_start/char_end, occurrences and SHA-256s of --quote / --quote-file in this canonical text "
                             "(exit 0 when the quote occurs exactly once, else 1)")
    helper.add_argument("--quote", default=None, help="the verbatim quote for --find-quote (used exactly as given)")
    helper.add_argument("--quote-file", type=Path, default=None,
                        help="UTF-8 file holding exactly the quote; a trailing newline is part of the quote, a leading BOM is dropped")
    helper.add_argument("--show-span", nargs=3, default=None, metavar=("DOC_FILE", "CHAR_START", "CHAR_END"),
                        help="print text[CHAR_START:CHAR_END] of a canonical text with its SHA-256s and uniqueness")
    a = ap.parse_args(argv)
    if a.find_quote is not None or a.show_span is not None:
        return _span_helper(a)
    paths = {name: (getattr(a, name) or (a.data_dir / fname)) for name, (fname, _c, _k) in SHEETS.items()}
    try:
        for p in list(paths.values()) + [a.exposed_sets, a.split_manifest, a.schema] + [x for x in (a.doc_text_dir, a.generic_terms, a.out) if x] + list(a.exposure_copies_dir):
            safe_path(p, "input/output")
        if a.context == "custodian":        # round-2 fix: blind sheets never live inside the repository
            for name, p in paths.items():
                if inside_repo(p):
                    raise CannotVerify(f"custodian context: the {name} sheet is inside the repository; keep the custodian's "
                                       "sheets in a folder outside the repository (--data-dir)")
        if a.out is not None:
            inputs = list(paths.values()) + [a.exposed_sets, a.split_manifest, a.schema, a.generic_terms]
            why = out_path_refusal(a.out, inputs, [a.doc_text_dir] + list(a.exposure_copies_dir))
            if why:
                raise CannotVerify(why)
        report = validate(paths, context=a.context, split_manifest=a.split_manifest, exposed_manifest=a.exposed_sets, schema_path=a.schema,
                          doc_text_dir=a.doc_text_dir, generic_terms=a.generic_terms, allow_examples=a.allow_examples,
                          allow_missing_exposure=a.allow_missing_exposure, author_holdout=a.author_holdout,
                          exposure_copies_dirs=a.exposure_copies_dir)
    except CannotVerify as exc:
        print(json.dumps({"dataset_status": "CANNOT_VERIFY", "error": str(exc), "exit_code": 2}))
        return 2
    code = 1 if report["errors"] else 0
    if code == 0 and a.require_ready and report["dataset_status"] != "READY":
        code = 3
    report["exit_code"] = code
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, indent=1, sort_keys=False, default=sorted), encoding="utf-8")
    print(json.dumps({"dataset_status": report["dataset_status"], "status_reasons": report["status_reasons"], "errors": report["error_count"],
                      "warnings": report["warning_count"], "questions": report["counts"]["questions"],
                      "exposed_strings_indexed": report["exposure"]["strings_indexed"], "exit_code": code}, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())

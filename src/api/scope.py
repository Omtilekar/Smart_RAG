"""Group 3 Task 3.2 (Gate B) - live scope policy for the dense route.

Thin adapter over `src.router.understanding`: runs the deterministic
extractor on the (already input-guarded) question and decides whether the
production retriever gets a `cik`/`fiscal_year` pre-filter, or whether the
request is refused with a stable reason code. It never rewrites the
question, never retries unfiltered, and never builds a predicate string -
only validated ints leave this module.

Policy (corpus is 10-K only; only `cik` and `fiscal_year` are indexed):
  single CIK (+ explicit in-window FY)  -> filter
  no CIK / year-only                    -> refuse `scope_company_required`
                                           (unless ALLOW_UNSCOPED_DENSE_SEARCH)
  ambiguous company / unknown CIK       -> refuse `scope_company_ambiguous`
  >=2 companies or >=2 fiscal years     -> refuse `scope_multi_value_unsupported`
  FY outside 1993-2020                  -> refuse `scope_fiscal_year_unsupported`
  form other than 10-K / unrecognized   -> refuse `scope_form_type_unsupported`
Dev mode (BGE dev index, no scalar indexes, small): pass-through, unfiltered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
import unicodedata
from functools import lru_cache

from src.api.calculation_intent import calculation_request
from src.api.comparison_guard import comparison_reasons
from src.api.identity_boundary import boundary_violation, safe_vocabulary
from src.api.period_intent import classify_period, relative_period_request, unsupported_form_shorthand
from src.router.understanding import (
    AMBIGUOUS, MULTI_VALUE, SCOPED, UNSUPPORTED_YEAR,
    QueryUnderstandingExtractor, propose_retrieval_filter,
    mask_company_names, normalize_query,
)

# EDGAR-CORPUS span of the production index (project_plan/PHASE4_FULL_CORPUS_NORMALIZATION.md).
# Distinct from the 2016-2020 XBRL window, which only governs structured facts.
DENSE_CORPUS_FISCAL_YEAR_WINDOW = (1993, 2020)
SUPPORTED_FORM_TYPES = frozenset({"10-K"})
_FORM_AMBIGUITIES = {"unrecognized_form_type", "multiple_form_types"}
_COMPANY_AMBIGUITIES = {"ambiguous_company_name", "overlapping_company_mentions", "unknown_cik"}

_NON_FISCAL_YEAR_AMBIGUITIES = {"calendar_date_not_fiscal_year", "unresolvable_two_digit_year"}

REASON_COMPANY_REQUIRED = "scope_company_required"
REASON_COMPANY_AMBIGUOUS = "scope_company_ambiguous"
REASON_MULTI_VALUE = "scope_multi_value_unsupported"
REASON_YEAR_UNSUPPORTED = "scope_fiscal_year_unsupported"
REASON_FORM_UNSUPPORTED = "scope_form_type_unsupported"
# 5.1w: a derived calculation (ratio / margin / return / growth / arithmetic) is not a supported task (product contract Q04).
REASON_CALCULATION_UNSUPPORTED = "scope_calculation_unsupported"
# 5.1w: an XBRL-fact question with no period at all must ask for one (contract I6: no default period), never run a CIK-only search.
REASON_PERIOD_REQUIRED = "scope_period_required"
SCOPE_REASON_CODES = (REASON_COMPANY_REQUIRED, REASON_COMPANY_AMBIGUOUS, REASON_MULTI_VALUE,
                      REASON_YEAR_UNSUPPORTED, REASON_FORM_UNSUPPORTED, REASON_CALCULATION_UNSUPPORTED,
                      REASON_PERIOD_REQUIRED)

ACTION_FILTER = "filter"
ACTION_REFUSE = "refuse"
ACTION_PASSTHROUGH = "passthrough"


@dataclass(frozen=True)
class ScopeDecision:
    action: str
    filters: dict = field(default_factory=dict)
    reason_code: str | None = None
    label: str = ""  # low-cardinality, safe to log: no company/user text


def _refuse(code: str) -> ScopeDecision:
    return ScopeDecision(ACTION_REFUSE, reason_code=code, label=f"refused_{code}")


class ScopePolicy:
    def __init__(self, extractor: QueryUnderstandingExtractor | None, *, filtering_supported: bool,
                 allow_unscoped: bool = False):
        if filtering_supported and extractor is None:
            raise ValueError("a filtering-capable retriever requires a query-understanding extractor")
        self._extractor = extractor
        self.filtering_supported = filtering_supported
        self.allow_unscoped = allow_unscoped
        # one extraction per question even though service calls precheck() and decide()
        self._analyze = lru_cache(maxsize=256)(self._analyze_uncached)
        self._safe = safe_vocabulary()
        if extractor is not None:
            label_tokens = {t for k in (*getattr(extractor, "_labels", {}), *getattr(extractor, "_disabled", {})) for t in k.split()}
            self._safe = safe_vocabulary(label_tokens)

    def _analyze_uncached(self, question: str):
        question = normalize_query(question)
        u = self._extractor.extract(question)
        years = set(u.fiscal_years) | set(u.filing_years) | set(u.unqualified_years)
        reasons = comparison_reasons(question, name_keys=self._extractor.name_keys,
                                     max_name_tokens=self._extractor.max_name_tokens,
                                     years=years, explicit_fiscal_years=u.fiscal_years)
        return u, reasons

    def understanding(self, question: str):
        """The one authoritative, cached extraction for this question (None in dev pass-through mode)."""
        return self._analyze(question)[0] if self.filtering_supported else None

    def _name_year_values(self, covered: set, question: str) -> frozenset:
        """Year values that sit inside a recognised company name (e.g. "... 2019-1 Trust") and are not periods."""
        import unicodedata
        norm = unicodedata.normalize("NFKC", question)
        out = set()
        for idx, m in enumerate(re.finditer(r"[^\W_]+", norm)):
            if idx in covered and re.fullmatch(r"(?:19|20)\d{2}", m.group()):
                out.add(int(m.group()))
        return frozenset(out)

    def precheck(self, question: str) -> ScopeDecision | None:
        """Refusals that must hold for EVERY route (structured XBRL and dense):
        ambiguous / shared-name / unknown-CIK companies, and comparison or
        multi-entity / multi-period requests. None = no objection (route-specific
        checks still apply). Dev pass-through mode never refuses."""
        if not self.filtering_supported:
            return None
        question = normalize_query(question)
        u, reasons = self._analyze(question)
        if any(a.code in _COMPANY_AMBIGUITIES for a in u.ambiguities):
            return _refuse(REASON_COMPANY_AMBIGUOUS)
        if any(r != "unrecognized_coordinated_entity" for r in reasons) or len(u.resolved_ciks) > 1 or len(u.fiscal_years) > 1:
            return _refuse(REASON_MULTI_VALUE)
        # 5.1w: after the multi-value refusal (a calculation across periods/companies keeps that reason), before both routes.
        if calculation_request(question):
            return _refuse(REASON_CALCULATION_UNSUPPORTED)
        # Both routes serve 10-K evidence only (XBRL facts are 10-K-eligible; the index is 10-K),
        # so a 10-Q/8-K/10-K/A/10-KT question must not be answered from a 10-K fact either.
        if (u.form_type is not None and u.form_type not in SUPPORTED_FORM_TYPES) or unsupported_form_shorthand(question, name_keys=[m.name for m in u.company_mentions]) \
                or any(a.code in _FORM_AMBIGUITIES for a in u.ambiguities):
            return _refuse(REASON_FORM_UNSUPPORTED)
        # B7c: an explicit calendar / filing / bare year is not a fiscal year. It must never fall through to
        # the structured route (as a fiscal year) or to a CIK-only dense search (mixed-year evidence).
        violation, covered = boundary_violation(question, [m.name for m in u.company_mentions], self._safe)
        if not classify_period(question, u, name_covered_years=self._name_year_values(covered, question)).supported:
            return _refuse(REASON_YEAR_UNSUPPORTED)
        if reasons:
            return _refuse(REASON_MULTI_VALUE if u.resolved_ciks else REASON_COMPANY_REQUIRED)
        if violation:
            return _refuse(REASON_COMPANY_AMBIGUOUS)
        return None

    def decide(self, question: str) -> ScopeDecision:
        if not self.filtering_supported:
            return ScopeDecision(ACTION_PASSTHROUGH, label="passthrough_unfiltered_retriever")
        early = self.precheck(question)
        if early is not None:
            return early
        u, _reasons = self._analyze(question)
        # the form-type refusal already ran in precheck()
        proposal = propose_retrieval_filter(u, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW)
        if proposal.status == AMBIGUOUS:
            return _refuse(REASON_COMPANY_AMBIGUOUS)
        if proposal.status == MULTI_VALUE:
            return _refuse(REASON_MULTI_VALUE)
        if proposal.status == UNSUPPORTED_YEAR:
            return _refuse(REASON_YEAR_UNSUPPORTED)
        if proposal.status == SCOPED and proposal.cik is not None:
            if proposal.fiscal_year is None and u.xbrl_concepts and not (u.fiscal_years or u.filing_years or u.unqualified_years):
                return _refuse(REASON_PERIOD_REQUIRED)
            if proposal.fiscal_year is None:
                # 5.1x (contract Q05): relative-time wording ("lately", "latest", "over the past couple of years") names a period
                # the service never infers, so it must not become a company-only, any-year search.
                masked = mask_company_names(normalize_query(question).casefold(), [m.name for m in u.company_mentions])
                if relative_period_request(masked):
                    return _refuse(REASON_YEAR_UNSUPPORTED)
            label = "filtered_cik_fy" if proposal.fiscal_year is not None else "filtered_cik"
            return ScopeDecision(ACTION_FILTER, filters=proposal.retriever_kwargs(), label=label)
        # UNSCOPED, or year-only (still an unbounded multi-company scan)
        if self.allow_unscoped:
            return ScopeDecision(ACTION_FILTER if proposal.status == SCOPED else ACTION_PASSTHROUGH,
                                 filters=proposal.retriever_kwargs(), label="unscoped_opt_in")
        return _refuse(REASON_COMPANY_REQUIRED)


__all__ = [
    "ScopePolicy", "ScopeDecision", "DENSE_CORPUS_FISCAL_YEAR_WINDOW", "SCOPE_REASON_CODES", "SUPPORTED_FORM_TYPES",
    "ACTION_FILTER", "ACTION_REFUSE", "ACTION_PASSTHROUGH",
    "REASON_COMPANY_REQUIRED", "REASON_COMPANY_AMBIGUOUS", "REASON_MULTI_VALUE",
    "REASON_YEAR_UNSUPPORTED", "REASON_FORM_UNSUPPORTED", "REASON_CALCULATION_UNSUPPORTED", "REASON_PERIOD_REQUIRED",
]

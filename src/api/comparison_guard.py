"""Group 3 Task 4.B6 - conservative comparison / multi-entity / multi-period
guard. Pure and deterministic (no I/O, no model).

It runs after the input guard and BEFORE either the structured-XBRL or the
dense route is chosen, so a question that asks about more than one company or
period can never be answered as a single-company question - including the
case the CIK count alone cannot see: one recognised company plus a second,
unrecognised one ("Compare Microsoft and Apple").

Bias: when in doubt, REFUSE (the caller maps a hit to the existing
`scope_multi_value_unsupported` code). No fan-out is implemented.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Collection

_CUES: tuple[tuple[str, re.Pattern], ...] = tuple((name, re.compile(rx, re.IGNORECASE)) for name, rx in (
    ("compare", r"\bcompar(?:e|es|ed|ing|ison|isons|ative|atively)\b"),
    ("versus", r"\b(?:versus|vs)\b\.?"),
    ("against", r"\bagainst\b"),
    ("between_and", r"\bbetween\b[^.?!]{0,80}\band\b"),
    ("relative_to", r"\brelative\s+to\b"),
    ("difference", r"\bdifferences?\b"),
    ("side_by_side", r"\bside[\s-]*by[\s-]*side\b"),
    ("across", r"\bacross\b[^.?!]{0,30}\b(?:compan\w*|firms?|issuers?|registrants?|years?|periods?|filings?|both|two|several|multiple|all)\b"),
    ("both_of", r"\b(?:both|each\s+of|all\s+of)\b[^.?!]{0,40}\bcompan"),
    ("which_company", r"\bwhich\s+(?:company|companies|firm|one)\b"),
    ("than", r"\b(?:higher|lower|greater|less|more|fewer|better|worse|larger|smaller)\s+than\b"),
    ("year_over_year", r"\b(?:year[\s-]*over[\s-]*year|yoy)\b"),
))
_COORDINATORS = frozenset({"and", "&", "or", "vs", "vs.", "versus", "with", "against", "plus", ",", "/"})
# capitalised words that are NOT company-like when they sit next to a coordinator
_NOT_ENTITY = frozenset(w.casefold() for w in (
    "The", "A", "An", "Its", "Their", "Item", "Items", "Risk", "Risks", "Factors", "Management", "Form", "Annual", "Report",
    "Fiscal", "Year", "FY", "Business", "Legal", "Proceedings", "Properties", "Financial", "Statements", "Revenue", "Net",
    "Total", "Operating", "Cash", "What", "How", "Why", "Which", "When", "Where", "Who", "Please", "Describe", "Explain",
    "Summarize", "Summary", "Discussion", "Analysis", "Results", "Operations", "Competition", "Cybersecurity", "Liquidity",
    "Capital", "Resources", "Income", "Assets", "Liabilities", "Equity", "Earnings", "Basic", "Diluted", "EPS", "Section",
    "Part", "Notes", "Note", "Exhibit", "Q", "Inc", "Corp", "Co", "Ltd", "LLC", "Plc", "SEC", "GAAP", "Chief", "Executive",
))
_WORD_RE = re.compile(r"[^\W_][\w&.'’\-]*|[,&/]")
_NON_ALNUM = re.compile(r"[\W_]+")


def _tokens(word: str) -> list[str]:
    return _NON_ALNUM.sub(" ", unicodedata.normalize("NFKC", word).casefold()).split()


def _covered_words(words: list[str], name_keys: Collection[str], max_tokens: int) -> set[int]:
    flat, owner = [], []
    for wi, w in enumerate(words):
        for t in _tokens(w):
            flat.append(t)
            owner.append(wi)
    covered: set[int] = set()
    for n in range(1, min(max_tokens, len(flat)) + 1):
        for i in range(len(flat) - n + 1):
            if " ".join(flat[i:i + n]) in name_keys:
                covered.update(owner[i:i + n])
    return covered


def _entity_like(word: str) -> bool:
    core = word.strip(".,;:()'’\"")
    return (len(core) >= 2 and core[0].isupper() and core[0].isalpha() and not any(c.isdigit() for c in core)
            and core.casefold() not in _NOT_ENTITY)


def comparison_reasons(question: str, *, name_keys: Collection[str] = (), max_name_tokens: int = 1,
                       years: Collection[int] = (), explicit_fiscal_years: Collection[int] = ()) -> tuple[str, ...]:
    """Reasons (rule ids) why the question looks multi-entity / multi-period; empty = none found.
    `years` = every distinct year mentioned in any role (fiscal, filing, bare);
    `explicit_fiscal_years` = those marked as fiscal years."""
    reasons: list[str] = []
    for name, rx in _CUES:
        if rx.search(question):
            reasons.append(f"cue:{name}")
    if len(set(years)) > 1:
        reasons.append("multiple_distinct_years")
    words = _WORD_RE.findall(question)
    if name_keys:
        covered = _covered_words(words, name_keys, max_name_tokens)
        for i, w in enumerate(words):
            if w.casefold() not in _COORDINATORS or i == 0 or i + 1 >= len(words):
                continue
            left, right = i - 1, i + 1
            if (left in covered) != (right in covered):
                other = words[right] if left in covered else words[left]
                other_idx = right if left in covered else left
                if other_idx not in covered and _entity_like(other):
                    reasons.append("unrecognized_coordinated_entity")
                    break
    return tuple(dict.fromkeys(reasons))


__all__ = ["comparison_reasons"]

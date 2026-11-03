"""Group 3 Task 4.B7u2 - entity catalogue provenance and separate coverage (OFFLINE).

Pure and side-effect free: callers pass the official (name, cik, fiscal_year) rows,
the legacy alias registry doc and any coverage evidence they loaded. Nothing under
src/api, src/generation or src/retrieval imports this module; it authorizes
nothing. `suggest` returns candidates for a human to confirm - validators and the
executor stay authoritative.

Design rules
------------
* Reuses `aliases.normalize_key` / `compute_checksum` / `load_registry`; the
  catalogue is a new, versioned proposal and never replaces the frozen registry.
* An alias keeps its full CIK candidate SET. A shared name is never collapsed.
* Only an alias that carries official provenance, a non-empty CIK set, no
  collision/quarantine flag and >= MIN_INDEPENDENT_REVIEWERS distinct reviewers
  may appear in a user-facing suggestion. Tickers, brands, subsidiaries and
  parents get no CIK unless evidence names one; a familiar name is never evidence.
* Dense-index membership and XBRL membership are separate, three-valued
  (present | absent | unverified). "absent" needs a COMPLETE enumeration; a
  partial list can only say "present" or "unverified". An entity missing from
  the XBRL submissions is therefore never reported as absent from the dense index.
* Dates are explicit: observed filing-year ranges are labelled as observed, and
  effective dates are "unknown" unless a source stated them.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from src.router.aliases import (
    MAX_NAME_TOKENS, MIN_ALIAS_KEY_CHARS, AliasRegistryError, compute_checksum, load_registry, normalize_key,
)

CATALOGUE_FORMAT = "group3-entity-catalogue"
CATALOGUE_VERSION = 1
MIN_INDEPENDENT_REVIEWERS = 2
DEVELOPER_REVIEWER = "developer-session (not independent)"
ALIAS_TYPES = frozenset({
    "official_name", "former_legal_name", "legal_name_variant", "verified_short_name",
    "present_ticker", "brand", "subsidiary", "parent",
})
# Types whose CIK may never be inferred from a familiar or SEC-style name.
EVIDENCE_ONLY_TYPES = frozenset({"present_ticker", "brand", "subsidiary", "parent"})
STATUSES = ("reviewed", "proposed", "quarantined")
COVERAGE_STATES = ("present", "absent", "unverified")
# Ordinary English words that are also registrant short names. Deliberately small:
# it only escalates risk, the independent review decides.
COMMON_WORDS = frozenset({
    "apple", "target", "visa", "gap", "oracle", "amazon", "tesla", "chevron", "nike", "adobe", "meta", "intel",
    "ford", "square", "box", "block", "match", "best", "general", "national", "american", "united", "first",
    "capital", "global", "energy", "health", "delta", "alpha", "summit", "pioneer", "frontier", "sun", "sunrise",
})


class CatalogueError(ValueError):
    """Catalogue input or invariant violation. Always fatal."""


@dataclass(frozen=True)
class Coverage:
    dense: str = "unverified"
    xbrl_submissions: str = "unverified"
    xbrl_facts: str = "unverified"
    dense_evidence: str = "no dense enumeration read"
    xbrl_evidence: str = "no XBRL read"

    def __post_init__(self):
        for f in (self.dense, self.xbrl_submissions, self.xbrl_facts):
            if f not in COVERAGE_STATES:
                raise CatalogueError(f"invalid coverage state {f!r}")


@dataclass(frozen=True)
class CatalogueAlias:
    literal: str
    key: str
    ciks: tuple[int, ...]            # full candidate set; () for evidence-less aliases
    alias_type: str
    status: str                      # reviewed | proposed | quarantined
    provenance: Mapping
    snapshot_date: str
    effective_from: str | None = None   # None == explicit "unknown"
    effective_to: str | None = None
    dates_status: str = "unknown"       # unknown | observed_filing_fy_range | stated
    observed_fy_range: tuple[int, int] | None = None
    reviewers: tuple[str, ...] = ()
    collision_risk: str = "none"        # none | shared_name | contained_in_other_registrant | equals_other_official_name
    common_word_risk: bool = False
    notes: tuple[str, ...] = ()

    def __hash__(self):
        return hash((self.key, self.ciks, self.alias_type))

    @property
    def independent_review_count(self) -> int:
        return len({r.strip().casefold() for r in self.reviewers
                    if r and r.strip() and r.strip().casefold() != DEVELOPER_REVIEWER.casefold()})

    @property
    def user_facing_ok(self) -> bool:
        return (self.status == "reviewed" and bool(self.ciks) and self.collision_risk == "none"
                and not self.common_word_risk and self.independent_review_count >= MIN_INDEPENDENT_REVIEWERS)

    def as_dict(self) -> dict:
        return {
            "literal": self.literal, "key": self.key, "ciks": list(self.ciks), "alias_type": self.alias_type,
            "status": self.status, "provenance": dict(self.provenance), "snapshot_date": self.snapshot_date,
            "effective_from": self.effective_from, "effective_to": self.effective_to, "dates_status": self.dates_status,
            "observed_fy_range": list(self.observed_fy_range) if self.observed_fy_range else None,
            "reviewers": list(self.reviewers), "collision_risk": self.collision_risk,
            "common_word_risk": self.common_word_risk, "notes": list(self.notes),
        }


@dataclass(frozen=True)
class Suggestion:
    status: str                         # none | candidates | conflicting
    candidates: tuple[int, ...] = ()
    reasons: tuple[str, ...] = ()
    matched: tuple[str, ...] = ()
    coverage: Mapping = field(default_factory=dict)   # cik -> Coverage
    authorizes_execution: bool = False  # always False: a suggestion is never an execution grant


@dataclass(frozen=True)
class Catalogue:
    version: int
    snapshot_date: str
    source: Mapping
    aliases: tuple[CatalogueAlias, ...]
    coverage: Mapping                   # cik -> Coverage
    checksum: str

    def as_doc(self) -> dict:
        body = [a.as_dict() for a in self.aliases]
        return {
            "format": CATALOGUE_FORMAT, "version": self.version, "snapshot_date": self.snapshot_date,
            "source": dict(self.source), "checksum": self.checksum, "aliases": body,
            "coverage": {str(c): {"dense": v.dense, "xbrl_submissions": v.xbrl_submissions, "xbrl_facts": v.xbrl_facts,
                                   "dense_evidence": v.dense_evidence, "xbrl_evidence": v.xbrl_evidence}
                         for c, v in sorted(self.coverage.items())},
        }


def _checksum(aliases: Iterable[CatalogueAlias], coverage: Mapping) -> str:
    body = [a.as_dict() for a in aliases]
    cov = {str(c): [v.dense, v.xbrl_submissions, v.xbrl_facts] for c, v in sorted(coverage.items())}
    return hashlib.sha256(json.dumps([body, cov], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def _word_risk(key: str) -> bool:
    return key in COMMON_WORDS


def build_coverage(ciks: Iterable[int], *, xbrl_submission_ciks: Iterable[int] | None = None,
                   xbrl_fact_ciks: Iterable[int] | None = None, xbrl_complete: bool = False,
                   dense_present: Mapping[int, str] | Iterable[int] | None = None, dense_complete: bool = False) -> dict:
    """Per-CIK coverage. `absent` is only ever produced from a COMPLETE enumeration;
    with a partial one, a miss stays `unverified`. Dense and XBRL never feed each other."""
    sub = None if xbrl_submission_ciks is None else frozenset(int(c) for c in xbrl_submission_ciks)
    fact = None if xbrl_fact_ciks is None else frozenset(int(c) for c in xbrl_fact_ciks)
    dense = None if dense_present is None else frozenset(int(c) for c in dense_present)

    def state(pop, cik, complete):
        if pop is None:
            return "unverified"
        if cik in pop:
            return "present"
        return "absent" if complete else "unverified"

    out = {}
    for cik in sorted({int(c) for c in ciks}):
        out[cik] = Coverage(
            dense=state(dense, cik, dense_complete),
            xbrl_submissions=state(sub, cik, xbrl_complete),
            xbrl_facts=state(fact, cik, xbrl_complete),
            dense_evidence=("no dense enumeration read" if dense is None else
                            ("complete dense enumeration" if dense_complete else "partial dense enumeration")),
            xbrl_evidence=("no XBRL read" if sub is None else ("complete XBRL enumeration" if xbrl_complete else "partial XBRL read")),
        )
    return out


def build_catalogue(official_rows: Iterable[tuple[str, int, int | None]], *, snapshot_date: str, source: Mapping,
                    legacy_registry_doc: Mapping | None = None, independent_reviews: Mapping[str, Iterable[str]] | None = None,
                    quarantined_seeds: Iterable[Mapping] = (), coverage: Mapping | None = None) -> Catalogue:
    """official_rows: (registrant name, cik, fiscal_year-or-None) from the frozen submissions table.

    Output is invariant to the order of every input. `independent_reviews` maps a
    normalized alias key to reviewer ids who adjudicated it INDEPENDENTLY of the
    developer session; the legacy developer review alone never reaches the threshold."""
    snapshot_date = str(snapshot_date)
    reviews = {normalize_key(k): tuple(sorted({r.strip().casefold() for r in v if r and r.strip()}))
               for k, v in (independent_reviews or {}).items()}
    by_key: dict[str, set[int]] = defaultdict(set)
    literal: dict[tuple[str, int], str] = {}
    fy: dict[tuple[str, int], list[int]] = defaultdict(list)
    for name, cik, year in official_rows:
        if not name or not str(name).strip():
            continue
        key, cik = normalize_key(name), int(cik)
        if not key:
            continue
        by_key[key].add(cik)
        literal[(key, cik)] = min(literal.get((key, cik), name), name)
        if year is not None:
            fy[(key, cik)].append(int(year))
    cik_names: dict[int, set[str]] = defaultdict(set)
    for (key, cik) in literal:
        cik_names[cik].add(key)
    latest_year = {c: max((max(fy[(k, c)]) for k in ks if fy.get((k, c))), default=None) for c, ks in cik_names.items()}

    aliases: list[CatalogueAlias] = []
    for key in sorted(by_key):
        ciks = tuple(sorted(by_key[key]))
        for cik in ciks:
            years = fy.get((key, cik))
            rng = (min(years), max(years)) if years else None
            current = rng is not None and rng[1] == latest_year.get(cik)
            atype = "official_name" if current or len(cik_names[cik]) == 1 else "former_legal_name"
            aliases.append(CatalogueAlias(
                literal=literal[(key, cik)], key=key, ciks=ciks, alias_type=atype, status="proposed",
                provenance={"source_kind": source.get("source_kind", "unknown"), "artifact": source.get("artifact", ""),
                            "table": source.get("table", ""), "lookup": {"cik": cik, "name": literal[(key, cik)]}},
                snapshot_date=snapshot_date, dates_status="observed_filing_fy_range" if rng else "unknown",
                observed_fy_range=rng, collision_risk="shared_name" if len(ciks) > 1 else "none",
                common_word_risk=_word_risk(key),
                notes=("effective dates unknown; range is the filing fiscal years in which the name was observed",),
            ))

    # Legacy approved aliases: development material, not independent truth.
    legacy_keys: set[str] = set()
    if legacy_registry_doc is not None:
        reg = load_registry(legacy_registry_doc)
        canonical_legacy = compute_checksum(sorted(legacy_registry_doc["approved"], key=lambda r: r["key"]))  # order-canonical
        for e in reg.entries:
            legacy_keys.add(e.key)
            risks = [c for k, cs in by_key.items() if f" {e.key} " in f" {k} " and (cs - {e.cik}) for c in cs]
            if e.key in by_key:
                risk = "equals_other_official_name"
            elif risks:
                risk = "contained_in_other_registrant"
            else:
                risk = "none"
            if e.cik not in {c for cs in by_key.values() for c in cs}:
                raise AliasRegistryError(f"legacy alias {e.alias!r} names CIK {e.cik} absent from the official rows")
            indep = reviews.get(e.key, ())
            revs = (DEVELOPER_REVIEWER,) + indep
            status = "reviewed" if len({r.casefold() for r in indep}) >= MIN_INDEPENDENT_REVIEWERS and risk == "none" else "proposed"
            aliases.append(CatalogueAlias(
                literal=e.alias, key=e.key, ciks=(e.cik,), alias_type=e.alias_type, status=status,
                provenance={**dict(e.provenance), "legacy_registry_checksum": canonical_legacy},
                snapshot_date=snapshot_date, reviewers=tuple(sorted(set(revs))),
                collision_risk=risk, common_word_risk=_word_risk(e.key),
                notes=("legacy B5 development material; developer review is not independent adjudication",),
            ))

    # Disputed/pending/rejected seeds stay quarantined with NO CIK: a familiar name is not evidence.
    for s in quarantined_seeds:
        alias, atype = s["alias"], s.get("alias_type", "brand")
        key = normalize_key(alias)
        if not key:
            continue
        atype = atype if atype in ALIAS_TYPES else "brand"
        aliases.append(CatalogueAlias(
            literal=alias, key=key, ciks=(), alias_type=atype, status="quarantined",
            provenance={"source_kind": "legacy_b5_seed", "claimed_canonical_name": s.get("canonical_name"),
                        "reason": s.get("reviewer_reason") or "; ".join(s.get("review", {}).get("failed_gates", []))},
            snapshot_date=snapshot_date, common_word_risk=_word_risk(key),
            collision_risk="contained_in_other_registrant" if s.get("review", {}).get("failed_gates") else "none",
            notes=("quarantined: no CIK assigned; claimed target is unverified text, not evidence",),
        ))

    aliases.sort(key=lambda a: (a.key, a.ciks, a.alias_type, a.status, a.literal))
    seen = set()
    for a in aliases:
        ident = (a.key, a.ciks, a.alias_type, a.status, json.dumps(a.provenance.get("lookup"), sort_keys=True))
        if ident in seen:
            raise CatalogueError(f"duplicate catalogue alias {ident!r}")
        seen.add(ident)
        if a.alias_type not in ALIAS_TYPES or a.status not in STATUSES:
            raise CatalogueError(f"invalid type/status on {a.literal!r}")
        if a.alias_type in EVIDENCE_ONLY_TYPES and a.ciks and a.status == "reviewed" and not a.provenance.get("lookup"):
            raise CatalogueError(f"{a.alias_type} alias {a.literal!r} has a CIK without evidence")
        if len(a.key) < MIN_ALIAS_KEY_CHARS and a.status == "reviewed":
            raise CatalogueError(f"reviewed alias {a.literal!r} too short")
        if len(a.key.split()) > MAX_NAME_TOKENS:
            raise CatalogueError(f"alias {a.literal!r} too long")

    cov = dict(coverage) if coverage is not None else build_coverage({c for cs in by_key.values() for c in cs})
    return Catalogue(CATALOGUE_VERSION, snapshot_date, dict(source), tuple(aliases), cov, _checksum(aliases, cov))


class CatalogueIndex:
    """Lookup over a Catalogue. Candidate-only: `authorizes_execution` is always False."""

    def __init__(self, catalogue: Catalogue):
        self.catalogue = catalogue
        self._by_key: dict[str, list[CatalogueAlias]] = defaultdict(list)
        for a in catalogue.aliases:
            self._by_key[a.key].append(a)
        self._max = max([len(k.split()) for k in self._by_key] or [1])

    def lookup(self, name: str) -> tuple[CatalogueAlias, ...]:
        return tuple(self._by_key.get(normalize_key(name), ()))

    def coverage(self, cik: int) -> Coverage:
        return self.catalogue.coverage.get(int(cik), Coverage())

    def suggest(self, name: str, *, stated_cik: int | None = None) -> Suggestion:
        """Exact normalized-name lookup only (no fuzzy matching). Unknown/legacy entities
        return `none` with reason `unknown_entity` - never "absent from the index"."""
        hits = self.lookup(name)
        if not hits:
            return Suggestion("none", reasons=("unknown_entity",))
        usable = [a for a in hits if a.status != "quarantined" and a.ciks]
        if not usable:
            return Suggestion("none", reasons=("quarantined_alias_only",), matched=tuple(sorted({a.literal for a in hits})))
        ciks = tuple(sorted({c for a in usable for c in a.ciks}))
        reasons = []
        if len(ciks) > 1:
            reasons.append("shared_name_multiple_ciks")
        if any(a.common_word_risk for a in usable):
            reasons.append("common_word_risk")
        if any(a.collision_risk not in ("none", "shared_name") for a in usable):
            reasons.append("collision_risk")
        if not any(a.user_facing_ok for a in usable):
            reasons.append("not_independently_adjudicated")
        if any(a.dates_status == "unknown" or a.effective_from is None for a in usable):
            reasons.append("effective_dates_unknown")
        cov = {c: self.coverage(c) for c in ciks}
        if stated_cik is not None and int(stated_cik) not in ciks:
            return Suggestion("conflicting", ciks, tuple(reasons) + ("cik_disagrees_with_name",),
                              tuple(sorted({a.literal for a in usable})), cov)
        return Suggestion("candidates", ciks, tuple(reasons), tuple(sorted({a.literal for a in usable})), cov)


__all__ = [
    "CATALOGUE_FORMAT", "CATALOGUE_VERSION", "MIN_INDEPENDENT_REVIEWERS", "ALIAS_TYPES", "CatalogueError", "Coverage",
    "CatalogueAlias", "Suggestion", "Catalogue", "CatalogueIndex", "build_catalogue", "build_coverage", "compute_checksum",
]

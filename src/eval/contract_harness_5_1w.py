"""Task 5.1w - contract arm through the ACTUAL legacy execution path (`src.api.service.handle_query`).

Dependencies are built by the same functions `build_production_dependencies()` uses (production gazetteer
from the read-only XBRL DuckDB, frozen tag registry, `ScopePolicy` + `QueryUnderstandingExtractor` with the
dense corpus window, R2 `ConceptResolver` per settings). Only the two backends are replaced by spies:
  * `SpyXbrlIndex` wraps the real read-only `XbrlFactIndex` and counts every `lookup()`;
  * `SpyGenerator` stands in for `MinimalGenerator`: it counts every `answer()` (= one dense retrieval and,
    in production, possibly one provider call) and returns the no-evidence abstention, so nothing is
    retrieved or generated.
Backend calls are therefore measured where they would happen, not inferred from a policy re-implementation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class _NoEvidence:
    answer: str
    citations: list = field(default_factory=list)


class SpyGenerator:
    def __init__(self):
        from src.generation.minimal import NO_EVIDENCE_ABSTENTION_MESSAGE
        self._message = NO_EVIDENCE_ABSTENTION_MESSAGE
        self.calls: list[dict] = []

    def answer(self, question, retrieval_filters=None, **kwargs):
        self.calls.append({"filters": dict(retrieval_filters or {}), "kwargs": sorted(kwargs)})
        return _NoEvidence(answer=self._message)


class SpyXbrlIndex:
    def __init__(self, real):
        self._real = real
        self.calls: list[dict] = []

    def lookup(self, **kwargs):
        self.calls.append(dict(kwargs))
        return self._real.lookup(**kwargs)


@dataclass
class ContractRuntime:
    settings: Any
    gazetteer: Any
    registry: Any
    xbrl_index: Any
    scope_policy: Any
    concept_resolver: Any
    con: Any

    def close(self):
        self.con.close()

    def run(self, question: str) -> dict:
        from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW
        from src.api.service import handle_query
        from src.eval.scoring_5_1w import behavior_from_outcome
        gen, xbrl = SpyGenerator(), SpyXbrlIndex(self.xbrl_index)
        outcome = handle_query(question, max_length=self.settings.input_guard_max_length, generator=gen,
                               gazetteer=self.gazetteer, registry=self.registry, xbrl_index=xbrl,
                               scope_policy=self.scope_policy, concept_resolver=self.concept_resolver)
        try:
            understanding = self.scope_policy.understanding(question)
        except Exception:  # noqa: BLE001 - diagnostics only
            understanding = None
        calls = len(gen.calls) + len(xbrl.calls)
        return {"status": outcome.status, "reason_code": outcome.reason_code, "scope": outcome.scope, "route": outcome.route,
                "dense_calls": len(gen.calls), "xbrl_calls": len(xbrl.calls), "backend_calls": calls,
                "dense_filters": [c["filters"] for c in gen.calls],
                "behavior": behavior_from_outcome(outcome, understanding, backend_calls=calls,
                                                  corpus_min_year=DENSE_CORPUS_FISCAL_YEAR_WINDOW[0])}


def build_contract_runtime(settings=None) -> ContractRuntime:
    import duckdb
    from src.api.dependencies import build_production_gazetteer
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.config import get_settings
    from src.eval.tag_registry import get_registry
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor
    from src.sql.xbrl_lookup import XbrlFactIndex
    from src.storage import get_storage
    settings = settings or get_settings()
    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    registry = get_registry()
    gazetteer = build_production_gazetteer(con)
    policy = ScopePolicy(QueryUnderstandingExtractor(gazetteer, registry, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW),
                         filtering_supported=True, allow_unscoped=settings.allow_unscoped_dense_search)
    resolver = ConceptResolver(registry) if settings.concept_matching_r2 else None
    return ContractRuntime(settings=settings, gazetteer=gazetteer, registry=registry,
                           xbrl_index=XbrlFactIndex(con, registry.supported_tags()), scope_policy=policy,
                           concept_resolver=resolver, con=con)


__all__ = ["SpyGenerator", "SpyXbrlIndex", "ContractRuntime", "build_contract_runtime"]

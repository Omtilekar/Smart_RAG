"""Task 5.1w - adopted in-filter ranking for scoped (CIK + fiscal-year) production retrieval.

Selected by the pre-registered DEV comparison in reports/rag_quality_retrieval_ablation_5_1w/
(variant `bm25_clean`): when, and only when, BOTH a CIK and a fiscal-year filter are applied,
  1. the question is reduced to its topic words (`scope_cleaned_query`: the filtered company's
     names, the form label and the fiscal-year phrase are removed - the filter already enforces them);
  2. the complete (CIK, FY) slice is fetched with the unchanged pre-filtered exact-cosine search on
     that cleaned query (the scope filter is never relaxed; every chunk carries the requested CIK/FY);
  3. the slice is re-ranked by Okapi BM25 (fixed textbook parameters); ties keep the dense order.
Unfiltered and CIK-only requests are passed to the wrapped retriever unchanged (not evaluated).
Results are the wrapped retriever's own result objects with `rank` renumbered; `score`/`distance`
keep their dense meaning. Rollback: setting FILTERED_RANKING=dense.
"""

from __future__ import annotations

import dataclasses
from collections import defaultdict
from typing import Callable, Iterable

from src.retrieval.lexical import LEXICAL_VERSION, bm25_scores, rank_order
from src.retrieval.query_scope import QUERY_CLEANUP_VERSION, company_name_variants, scope_cleaned_query

RANKING_DENSE = "dense"
RANKING_BM25_CLEAN = "bm25_clean"
FILTERED_RANKINGS = (RANKING_DENSE, RANKING_BM25_CLEAN)
SLICE_LIMIT = 4096
FILTERED_RANKING_IDENTITY = {"filtered_ranking": RANKING_BM25_CLEAN, "query_cleanup": QUERY_CLEANUP_VERSION,
                             "lexical": LEXICAL_VERSION, "slice_limit": SLICE_LIMIT, "applies_to": "cik_and_fiscal_year_filter"}


def load_registrant_names(xbrl_db_path) -> dict[int, tuple[str, ...]]:
    """cik -> every registered name (same read-only `submissions` source as the production gazetteer)."""
    import duckdb
    con = duckdb.connect(str(xbrl_db_path), read_only=True)
    try:
        names: dict[int, set] = defaultdict(set)
        for cik, name in con.execute("SELECT DISTINCT cik, name FROM submissions WHERE name IS NOT NULL").fetchall():
            if isinstance(name, str) and name.strip():
                names[int(cik)].add(name)
    finally:
        con.close()
    return {cik: tuple(sorted(v)) for cik, v in names.items()}


def lazy_registrant_names(db_path_fn: Callable[[], object]) -> Callable[[int], tuple[str, ...]]:
    """`names_for_cik` that loads the name table once, on first use (thread-safe), from `db_path_fn()`."""
    import threading
    lock, cache = threading.Lock(), {}

    def names_for_cik(cik: int) -> tuple[str, ...]:
        if "names" not in cache:
            with lock:
                if "names" not in cache:
                    cache["names"] = load_registrant_names(db_path_fn())
        return cache["names"].get(cik, ())
    return names_for_cik


class InFilterLexicalRetriever:
    """Drop-in `retrieve(question, k, *, cik=None, fiscal_year=None)` wrapper around ProductionDenseRetriever."""

    def __init__(self, base, *, names_for_cik: Callable[[int], Iterable[str]], slice_limit: int = SLICE_LIMIT):
        self._base = base
        self._names_for_cik = names_for_cik
        self._slice_limit = slice_limit
        self.last_ranking: str | None = None

    def __getattr__(self, name):
        # _spec/_model/_encode_fn/last_stats etc. stay those of the wrapped retriever (semantic cache, diagnostics)
        return getattr(self._base, name)

    def retrieve(self, question: str, k: int = 5, *, cik: int | None = None, fiscal_year: int | None = None):
        if cik is None or fiscal_year is None:
            self.last_ranking = RANKING_DENSE
            return self._base.retrieve(question, k, cik=cik, fiscal_year=fiscal_year)
        if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
            raise ValueError("k must be a positive int")
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty str")
        keys = company_name_variants(self._names_for_cik(cik) or ())
        clean = scope_cleaned_query(question, company_name_keys=keys, cik_filtered=True, fiscal_year_filtered=True)
        pool = self._base.retrieve(clean, self._slice_limit, cik=cik, fiscal_year=fiscal_year)
        if any(getattr(r, "cik", cik) != cik or getattr(r, "fiscal_year", fiscal_year) != fiscal_year for r in pool):
            raise RuntimeError("filtered retrieval returned a row outside the requested scope")
        if len(pool) >= self._slice_limit:
            # slice may be truncated: keep the scoped dense order rather than rank a partial slice lexically
            self.last_ranking = "dense_slice_limit_reached"
            ordered = pool
        else:
            self.last_ranking = RANKING_BM25_CLEAN
            ordered = [pool[i] for i in rank_order(bm25_scores(clean, [r.text for r in pool]))]
        return [dataclasses.replace(r, rank=pos) if dataclasses.is_dataclass(r) else r
                for pos, r in enumerate(ordered[:k], 1)]


__all__ = ["InFilterLexicalRetriever", "load_registrant_names", "lazy_registrant_names", "RANKING_DENSE", "RANKING_BM25_CLEAN",
           "FILTERED_RANKINGS", "SLICE_LIMIT", "FILTERED_RANKING_IDENTITY"]

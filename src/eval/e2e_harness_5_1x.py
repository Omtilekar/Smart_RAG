"""Task 5.1x - end-to-end DEV harness pieces: retrieval variants under a read-only session, and the explicit-confirmation
(workbench_v1) flow through the REAL app with the request boundary enforced and spied backends.

Variants reproduce the 5.1w ablation definitions exactly (src.retrieval.query_scope / lexical; pinned MiniLM cross-encoder
over the top-50). Every variant ranks only the requested (CIK, fiscal year) slice.
"""
from __future__ import annotations

import types
from dataclasses import dataclass, field

RERANK_POOL = 50
WORKBENCH_HOST = "127.0.0.1:8000"          # loopback host accepted by the request boundary (as in the B7u3/B7u4 tests)


def build_runtime_5_1x(settings=None):
    """The legacy-path runtime exactly as build_production_dependencies() constructs it. Spies replace only the generator
    and the XBRL index (see contract_harness_5_1w)."""
    import duckdb
    from src.api.dependencies import build_production_gazetteer
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.config import get_settings
    from src.eval.contract_harness_5_1w import ContractRuntime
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
    return ContractRuntime(settings=settings, gazetteer=gazetteer, registry=registry, xbrl_index=XbrlFactIndex(con, registry.supported_tags()),
                           scope_policy=policy, concept_resolver=resolver, con=con)


class RetrievalVariants:
    def __init__(self, session, names_for_cik, reranker=None):
        from src.retrieval.scoped_lexical import InFilterLexicalRetriever
        self.session = session
        self.names_for_cik = names_for_cik
        self.reranker = reranker
        self.adopted = InFilterLexicalRetriever(session.retriever, names_for_cik=names_for_cik)

    def clean(self, question, cik):
        from src.retrieval.query_scope import company_name_variants, scope_cleaned_query
        return scope_cleaned_query(question, company_name_keys=company_name_variants(self.names_for_cik(cik) or ()),
                                   cik_filtered=True, fiscal_year_filtered=True)

    def run(self, system: str, question: str, *, cik: int, fiscal_year: int, k: int = 10):
        import numpy as np
        from src.retrieval.lexical import bm25_scores, rank_order, rrf_order
        if system == "baseline_dense":
            return self.session.retriever.retrieve(question, k=k, cik=cik, fiscal_year=fiscal_year)
        if system == "adopted_bm25_clean":
            return self.adopted.retrieve(question, k, cik=cik, fiscal_year=fiscal_year)
        clean = self.clean(question, cik)
        if system == "dense_clean":
            return self.session.retriever.retrieve(clean, k=k, cik=cik, fiscal_year=fiscal_year)
        sl = self.session.filtered_slice(self.session.encode(clean), cik=cik, fiscal_year=fiscal_year)
        hybrid = [sl[i] for i in rrf_order(list(range(len(sl))), rank_order(bm25_scores(clean, [x.text for x in sl])))]
        if system == "hybrid_clean":
            return hybrid[:k]
        if system == "rerank_hybrid_clean":
            from src.rerank.cross_encoder import score_pairs, validate_scores
            pool = hybrid[:RERANK_POOL]
            scores = score_pairs(self.reranker, clean, [x.text for x in pool])
            validate_scores(scores, expected_count=len(pool))
            return [pool[i] for i in np.argsort(-scores, kind="stable")][:k]
        raise ValueError(f"unknown system {system}")


@dataclass
class _NoEvidence:
    answer: str
    citations: list = field(default_factory=list)


class QuestionSpyGenerator:
    """Records every dense call's text and filters; returns the no-evidence abstention (nothing retrieved or generated)."""

    def __init__(self):
        from src.generation.minimal import NO_EVIDENCE_ABSTENTION_MESSAGE
        self._msg = NO_EVIDENCE_ABSTENTION_MESSAGE
        self.calls: list[dict] = []

    def answer(self, question, retrieval_filters=None, **kwargs):
        self.calls.append({"question": question, "filters": dict(retrieval_filters or {})})
        return _NoEvidence(answer=self._msg)


class WorkbenchFlow:
    """The real app in opt-in `workbench_v1` mode: real gazetteer / registry / scope policy / concept resolver, the real
    read-only catalogue file, the request boundary ENFORCED; generator and XBRL index are spies."""

    # The request boundary allows 30 executions per minute per session (BoundaryConfig.exec_per_min). Run calls are paced
    # under that limit instead of retried (5.1x attempt 1 failed when Run #31 got HTTP 429 and the harness misread "no call").
    MIN_EXECUTE_INTERVAL_S = 2.1

    def __init__(self, runtime):
        from fastapi.testclient import TestClient
        self._last_execute = 0.0
        from src.api.app import create_app
        from src.eval.contract_harness_5_1w import SpyXbrlIndex
        self.gen = QuestionSpyGenerator()
        self.xbrl = SpyXbrlIndex(runtime.xbrl_index)
        deps = types.SimpleNamespace(generator=self.gen, gazetteer=runtime.gazetteer, registry=runtime.registry, xbrl_index=self.xbrl,
                                     scope_policy=runtime.scope_policy, concept_resolver=runtime.concept_resolver,
                                     status_snapshot=lambda: {"dependencies": {"spy": True}, "config": {"generation_provider": "none"}},
                                     close=lambda: None)
        app = create_app(dependencies=deps, query_contract="workbench_v1")
        self.client = TestClient(app, base_url=f"http://{WORKBENCH_HOST}", client=("127.0.0.1", 50000), raise_server_exceptions=False)
        self.client.headers.update({"Host": WORKBENCH_HOST})
        self.client.headers["X-Session-Token"] = self.client.post("/session").json()["token"]

    def backend_calls(self) -> int:
        return len(self.gen.calls) + len(self.xbrl.calls)

    def confirm_and_run(self, *, search: str, gold_cik: int, fiscal_year: int, topic: str, source_question: str) -> dict:
        before = self.backend_calls()
        found = self.client.get("/workbench/catalogue/search", params={"q": search}).json()
        cands = [c["cik"] for c in found.get("candidates", [])]
        out = {"search": search, "candidates": cands, "gold_offered": gold_cik in cands, "candidate_count": len(cands)}
        if gold_cik not in cands:
            out.update({"status": "no_gold_candidate", "backend_before_run": self.backend_calls() - before})
            return out
        task = {"company": {"cik": gold_cik, "name": None}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": fiscal_year},
                "task": {"kind": "narrative_summary", "topics": [topic]}}
        prep = self.client.post("/query/prepare", json={"source_question": source_question, "task": task})
        pj = prep.json()
        out["preview_status"] = pj.get("status")
        out["preview_reasons"] = pj.get("reasons")
        out["backend_before_run"] = self.backend_calls() - before
        if pj.get("status") != "ready":
            out["status"] = "preview_not_ready"
            return out
        import time
        wait = self.MIN_EXECUTE_INTERVAL_S - (time.monotonic() - self._last_execute)
        if wait > 0:
            time.sleep(wait)
        self._last_execute = time.monotonic()
        n0 = len(self.gen.calls)
        ex = self.client.post("/query/execute", json={"source_question": source_question, "task": task, "confirmation_digest": pj["confirmation_digest"]},
                              headers={"X-Plan-Id": prep.headers.get("x-plan-id", "")})
        calls = self.gen.calls[n0:]
        if ex.status_code != 200:
            out.update({"status": f"execute_http_{ex.status_code}", "http": ex.status_code, "run_calls": calls, "reaches_gold_scope": False,
                        "wrong_scope": False})
            return out
        out.update({"wrong_scope": bool(calls) and [c["filters"] for c in calls] != [{"cik": gold_cik, "fiscal_year": fiscal_year}]})
        out.update({"status": "executed", "http": ex.status_code, "execute_status": ex.json().get("status") if ex.headers.get("content-type", "").startswith("application/json") else None,
                    "run_calls": calls, "reaches_gold_scope": [c["filters"] for c in calls] == [{"cik": gold_cik, "fiscal_year": fiscal_year}]})
        return out


__all__ = ["RetrievalVariants", "QuestionSpyGenerator", "WorkbenchFlow", "RERANK_POOL"]

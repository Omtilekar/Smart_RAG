# Scoring rules 5.1x: end-to-end DEV validation

Additive to `eval_datasets/rag_quality_5_1w/scoring_rules_5_1w_v2.md`; passage matching is unchanged (v2 evidence groups). The frozen 5.1q v1 rules are still used for the original 5.1p labels wherever that comparison is meaningful.

## Arms (each reported separately, with its own denominators)
1. **Retrieval only.** Gold CIK and fiscal-year filters are supplied directly. Each question set is reported separately:
   - original questions (v3 labels with v2 rules, and original 5.1p labels with v1 rules);
   - reworded questions (`eval_datasets/rag_quality_reworded_5_1x`, same evidence, v3 labels with v2 rules).

   Systems compared:
   - `baseline_dense`, the dense rollback (`FILTERED_RANKING=dense`);
   - `adopted_bm25_clean`, the current default;
   - `dense_clean`;
   - `hybrid_clean`;
   - `rerank_hybrid_clean` (pinned MiniLM cross-encoder).

   Every returned chunk must carry the requested CIK and fiscal year; a violation aborts the run.
2. **Legacy `/query` end to end.** Each question goes through the real `src.api.service.handle_query`, with spies on the XBRL index and the generator.
   - A question **reaches scoped retrieval** when the spied generator call carries exactly the gold `{cik, fiscal_year}`.
   - For questions that reach the gold scope, the production default ranking is run **with the filter produced by the path**. That gives end-to-end Recall@5/10 and MRR over the questions that reached retrieval, and also over all questions in the set (a non-reached question counts as a miss). **Recall@5 is the primary end-to-end figure**, because the generator receives `RETRIEVAL_K = 5` chunks. Recall@10 is reported for comparison with the frozen rules.
   - A wrong-scope retrieval call stops the run (`RunError`).
   - A failed retrieval call is recorded per (question, system) and scored as a miss for that system only. It never removes the question from the other systems or arms. Every backend call from every arm counts toward the bound. **Any recorded failure makes the receipt FAILED**, with outputs still published.
   - MRR is reported at both 5 and 10.
   - Refusals and clarifications are reported by reason code.
3. **Explicit-confirmation workflow.** This covers every narrative question, in either set, that the legacy route does not send to the gold scope: unresolved names, refused dates, false comparisons and any other refusal. A simulated user:
   - searches the read-only workbench catalogue for the company. The search text is the name the legacy route recognised; otherwise the original-set name as written (fixed table); otherwise, for the reworded set, the official name as written in the question;
   - picks the gold registrant **only if it is offered**. The search never auto-selects;
   - types the explicit fiscal year and a topic. The topic is "number of employees" for workforce questions, or a fixed per-row topic;
   - runs Preview (`/query/prepare`) and Run (`/query/execute`) through the real app with the request boundary enforced.

   Reported:
   - whether the gold candidate was offered, and candidate counts;
   - backend calls before Run, which must be 0; any call is a hard failure (`RunError`);
   - whether Run reaches exactly the gold scope (any other scope is a hard failure);
   - passage metrics for the production ranking on the rendered task text.

   When the search offers several candidates, the row is flagged `user_choice_required`. The simulated gold choice is then an oracle, reported separately (`reaches_gold_scope_oracle_choice`) and never counted as resolution. The workbench executor also applies a dense evidence-year window that the direct retriever call used for scoring does not apply.
4. **Contract rows.** Same as 5.1w v2: behavior and reason family, spy-measured backend calls, with the unresolved F-014/F-015 excluded and reported.

## Not claimed
Labels, reworded questions, topics and the simulated user choices are developer-authored. Nothing here is independent, human-adjudicated or release evidence.

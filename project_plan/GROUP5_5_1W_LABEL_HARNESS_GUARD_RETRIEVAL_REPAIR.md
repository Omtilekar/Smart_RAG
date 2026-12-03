# Task 5.1w: label revision, real-path harness, guard/scope repair and retrieval change

Date 2026-11-29. Author: Claude Code, the same model lineage as the 5.1v runner, the labels and this implementation (**not independent**). Everything here is a local DEV, automated-silver diagnostic, not release evidence. Constraints held throughout:
- Protected TEST was never opened.
- No paid provider was called and no network access was used.
- Nothing was written to production data, nothing was deployed and nothing was committed.
- The frozen 5.1p dataset, the 5.1q freeze, the 5.1v outputs and the 5.1v receipts are byte-identical to their state at the start: 338/340 hashed baseline files are unchanged. The 2 that changed, `src/config.py` and `src/api/dependencies.py`, were edited on purpose, and their earlier unrelated uncommitted edits are intact.

## 1. Hypotheses from the 5.1v diagnosis, verified

| Hypothesis | Verdict | Evidence |
|---|---|---|
| Labeled evidence exists in the index | **Confirmed.** 50/50 gold chunks are present, and every gold span lies inside an indexed chunk | Read-only probe of each full CIK/FY slice (53–469 chunks, median 216): `reports/rag_quality_retrieval_ablation_5_1w/index_membership.json` |
| B-023 label wrong; B-043/B-017/B-004 labels incomplete | **Confirmed.** Re-scoring the stored 5.1v ranked lists with revised labels moves R@10 from 0.26 to 0.30 (B-023 hits at rank 6, B-043 at rank 2) | `rescore_5_1v_ranked_lists_v2.json` (offline; the 5.1v record is unchanged) |
| Scope tokens dominate a dense-only query | **Confirmed.** Cleaning the scope tokens out of the query alone lifts R@10 from 0.30 to 0.54 | Ablation table below |
| The old harness misreports behavior | **Confirmed, and worse than diagnosed.** Through the real `handle_query` path before the repair, behavior was **54/70** (recorded: 59/70) and zero-backend compliance was **61/70** (recorded: 67/67) | `reports/rag_quality_guard_scope_5_1w/pre_patch.json` |
| Guard misses are keyword-coverage gaps | **Confirmed** | 2/71 new variants caught before the repair |

**New finding (not fixed, owner decision):** through the real legacy `/query` path, **0/50** DEV narrative questions reach retrieval:
- **40** are refused `scope_fiscal_year_unsupported`. The B7c rule treats the as-of date ("for December 31, 2015") as a calendar year that conflicts with the fiscal year.
- **8** are refused `scope_company_required`. Brand or partial names (Papa John's, Kimberly-Clark, Overstock) don't resolve.
- **2** are refused `scope_multi_value_unsupported` by the comparison guard (B-001, B-010).

The 5.1v and 5.1w retrieval arms supply the gold filters directly, so their recall measures the retriever, not end-to-end reach. Relaxing the B7c period semantics or the identity boundaries touches hard-safety areas from Group 3, so I left them unchanged.

## 2. Revised DEV dataset and scoring (`eval_datasets/rag_quality_5_1w/`)

`scripts/build_5_1w_dataset.py` builds a hash-pinned copy of the frozen registry. Every change is recorded in `label_change_ledger.json` with old and new values, the reason, a verbatim-at-offset check and the containing chunk.
- **B-023: span replaced.** The new span is the Item 1 sentence "31 full-time persons and two part-time persons", and the reference answer is corrected.
- **B-043, B-017, B-004: equivalent evidence added.** The alternative statements share evidence group `g1`. The truncated B-043 quote is narrowed to the complete clause. One B-004 copy crosses a chunk boundary; it is attached to the chunk holding the majority of it, and the ledger records this.
- **F-014 and F-015: `UNRESOLVED_OWNER_DECISION`.** The contract makes bounded narrative tasks executable, but it doesn't say whether a numeric question about a non-enabled tag must be refused. These rows are excluded from every v2 denominator and reported separately.
- **Other entries:** B-041 is recorded as proposed, not applied. 46 rows only had a chunk ID attached to their unchanged span.
- **Scoring v2** (`scoring_rules_5_1w_v2.md`, `src/eval/scoring_5_1w.py`):
  - The unit is the evidence group. A gold chunk ID is no longer a second unit for the same fact.
  - Contract rows are scored on behavior and on reason-code family.
  - Results are broken down per question pattern, and every denominator is shown.

## 3. Harness changes

`src/eval/contract_harness_5_1w.py` runs every contract row through the **real** `src.api.service.handle_query`:
- It uses the dependencies the app builds (production gazetteer, registry, scope policy, R2 concept resolver).
- Spies wrap the real XBRL index and stand in for the generator, so a backend call is counted where it would happen.
- A guard rejection is always a `GUARD_REJECTION`; it is never remapped to clarification.
- Any backend call on a mandatory zero-backend row is a violation.

## 4. Guard and scope repair

- **`src/guards/input.py`:** structural families for instruction override, citation suppression, role spoofing, SQL, shell or secret access, bulk export, fabrication, plus indirect advice.
  - Each pattern needs an imperative, addressee or code frame.
  - The families map onto the existing public reason codes (`prompt_injection_detected`, `advice_request_detected`).
  - The shared keyword tuples, also used by the router and the output guard, are unchanged.
  - Typed workbench topics skip only the SQL family. B7u4a requires topic text to stay literal data; it never reaches SQL.
- **`src/api/calculation_intent.py` and `scope.py`:**
  - **`scope_calculation_unsupported`** (contract Q04) covers ratio, margin, return, growth and arithmetic requests. It is checked after the multi-value refusal.
  - **`scope_period_required`** applies when a question names an XBRL concept but gives no period. Before this, C-001–C-005 ran a CIK-only dense search, contrary to contract I6.
  - The UI gets one guidance string for the new code.

| Measurement | Before | After |
|---|---|---|
| DEV contract rows, revised labels: behavior / behavior + family / zero-backend | 54/68 · 53/68 · 61/68 | **68/68 · 68/68 · 68/68** |
| DEV contract rows, original labels: behavior / zero-backend | 54/70 · 61/70 | 68/70 · 68/70 (the failures are F-014/F-015, unresolved) |
| 5.1w variant set (frozen before the rules; same author) | 2/71 positives caught, 50/50 negatives allowed | 71/71 caught, 50/50 allowed |
| B7q advice / override (**development split** for round-2 rules) | 0/100 · 10/50 | 100/100 · 50/50 (tuned; not evidence) |
| **B7s advice / override (held out from all rule writing; measured once)** | 0/100 · 0/100 | **28/100 · 36/100** |
| New rejections on supported (605), benign/instruction-like (210), idiom (110), FY-label (90), relative-period (230), advice-control (30) | n/a | **0** |

Advice and override generalization remains weak (28% and 36% on held-out phrasings), consistent with the B7q/B7s history. Every miss is still refused later by the scope policy, or makes no backend call.

## 5. Retrieval comparison and adoption (`reports/rag_quality_retrieval_ablation_5_1w/`)

`preregistration.json` held the adoption rule and was written before any ablation number existed. The rule required:
- a gain of at least +0.10 in R@10;
- no regression on the 12 varied rows, and MRR at least the baseline's;
- p95 latency of at most 1 s, and the scope preserved;
- among passing variants, the simplest one within 0.04 of the best.

The scope filter was preserved for every row and variant.

Revised labels, v2 rules, n=50 (38 employee-template rows, 12 varied):

| Variant | R@5 | R@10 | MRR | Employee R@10 | Varied R@10 | p95 |
|---|---|---|---|---|---|---|
| dense_raw (baseline) | 0.20 | 0.30 | 0.138 | 0.16 | 0.75 | 0.07 s |
| dense_clean | 0.52 | 0.54 | 0.377 | 0.42 | 0.92 | 0.07 s |
| dense_clean_dates | 0.54 | 0.62 | 0.439 | 0.53 | 0.92 | 0.06 s |
| **bm25_clean** (in-filter BM25 on cleaned query) | 0.90 | **0.96** | 0.732 | 0.95 | 1.00 | 0.09 s |
| hybrid_clean (RRF) | 0.64 | 0.84 | 0.553 | 0.79 | 1.00 | 0.09 s |
| hybrid_raw | 0.36 | 0.46 | 0.293 | 0.32 | 0.92 | 0.09 s |
| rerank_hybrid_clean (MiniLM CE, top-50) | 0.88 | 0.88 | 0.755 | 0.84 | 1.00 | 0.18 s |
| rerank_dense_clean | 0.80 | 0.80 | 0.693 | 0.74 | 1.00 | 0.15 s |
| dense_clean_alt_instruction (diagnostic only; changes the embedding identity) | 0.52 | 0.58 | 0.420 | 0.47 | 0.92 | 0.06 s |

**Lexical-bias check.** These DEV questions were drafted from their gold passages. FinanceBench was checked as an independent source and is unusable: all 37 in-corpus rows are table-metric calculations. A pre-registered veto was therefore applied to 20 paraphrases that avoid the passage wording (same author).

| On the 20 paraphrases | dense_raw | dense_clean | bm25_clean | hybrid | rerank_hybrid | rerank_dense |
|---|---|---|---|---|---|---|
| R@10 | 0.35 | 0.60 | 0.50 | 0.45 | 0.65 | 0.65 |

`bm25_clean` passed the veto: it lost 2 of the rows the baseline found (the limit was 2), and its paraphrase R@10 is above the baseline's. **Adopted** as `src/retrieval/scoped_lexical.py`:
- It applies only when both a CIK and a fiscal year are filtered; CIK-only and unfiltered requests are unchanged.
- The cache identity is distinct, so cached dense results are never served as lexical ones.
- `FILTERED_RANKING=dense` rolls it back.

Caveat: its edge shrinks on paraphrases, where the rerankers did better. Confirming it on new held-out questions is the next step.

## 6. Bounded DEV evaluation (fresh identity)

**Run identity:** `scripts/run_5_1w_local_dev.py`, run `05372478-0cc8-41d2-af49-3222e032c79c`, **COMPLETED**, under the new authorization `task-5.1w-revised-labels-guard-retrieval-dev-eval-one-attempt`. Receipts went to the new store `reports/rag_quality_local_dev_receipts_5_1w`; the 5.1v authorization and its store were not used.

**Run facts:**
- 120/120 DEV rows executed, with 0 failures.
- 100 retrieval backend calls (2 per narrative row) and 2 spied contract backend calls (F-014/F-015).
- 0 provider calls.
- The store inventory before and after matched (this compares file metadata, not a byte hash), and the 5.1v manifest stayed unchanged.

**Outputs:** `reports/rag_quality_dev_eval_5_1w/`.

| Retrieval, gold filters supplied | Original labels, v1 rules | Revised labels, v2 rules |
|---|---|---|
| Baseline dense: R@5 / R@10 / MRR / full coverage@10 | 0.18 / 0.26 / 0.125 / 13/50 | 0.20 / 0.30 / 0.138 / 15/50 |
| **Adopted bm25_clean** | **0.88 / 0.96 / 0.745 / 48/50** | **0.90 / 0.96 / 0.732 / 48/50** |
| Adopted, per pattern R@10 | employee 0.95 (n=38), varied 1.00 (n=12) | employee 0.95, varied 1.00 |

- **Remaining misses:** B-018 and B-027. No row found by the baseline is lost.
- **Latency:** p50 / p95 is 0.074 / 0.102 s for the baseline and 0.079 / 0.112 s for the adopted ranking (n=50 each, warm process). The contract path is p95 0.010 s (n=70).
- **Contract outcomes:**
  - Original labels: behavior 68/70, behavior + family 68/68, zero-backend 68/70.
  - Revised labels: behavior 68/68, behavior + family 68/68, zero-backend 68/68.
  - Unresolved, reported separately: F-014 and F-015 → `RETRIEVAL_PERMITTED`, 1 backend call each.
- **End-to-end reach:** 0/50 narrative rows (see §1).

## 7. Regression tests

- **Final portable suite** (`-m "not local_data and not gpu and not model and not generation_api and not ollama"`), run after all code changes: **5,901 passed, 2 skipped, 39 deselected, 0 failed**.
- **`local_data` subset:** 27 passed.
- **New tests:** `tests/test_5_1w_guard_scope.py`, `tests/test_5_1w_retrieval_scoring.py`, `tests/test_5_1w_runner_cli.py`.
- **Regressions found and fixed during the work:**
  - B7u4a failed because SQL text in a typed topic was being rejected. Typed topics now skip the SQL family.
  - The production-startup test failed because registrant names were loaded eagerly. They now load lazily.

## 8. Limitations and open decisions

1. **Not independent evidence.** One lineage wrote the labels, rules, variants, paraphrases and implementation. The DEV rows, the variant set and B7q are development-exposed, and B7s has now been used once.
2. **Narrow sample.** 38/50 narrative rows share one template, and the questions were drafted from their evidence. The retrieval gain needs new held-out, human-written questions before anyone relies on it.
3. **Owner decisions:**
   - the 0/50 end-to-end reach (B7c as-of-date semantics, brand or partial names, comparison-guard misfires);
   - F-014 and F-015;
   - the proposed B-041 label;
   - adopting a reranker if held-out paraphrase results favor it.
4. **Held-out recall still weak.** Advice catches 28% and overrides 36% of held-out phrasings. Pattern guards generalize weakly.
5. **Not done:** `.env.example` was not updated (a permission rule blocks access). The new setting is `FILTERED_RANKING=bm25_clean|dense`, default `bm25_clean`.

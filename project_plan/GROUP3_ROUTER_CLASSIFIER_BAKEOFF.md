# Group 3 Task 4.B3 — Offline router classifier bake-off

Not historical Phase 3 Task 3.8 and not Task 3.1/3.2. Offline experiment only; **nothing is integrated**
(no change under `src/api/`, `src/generation/`, the retriever, cache or configs). Code:
`src/router/{classifier,cascade,evaluate_classifier}.py`, `scripts/run_group3_router_bakeoff.py`,
`configs/group3_router_bakeoff.json`, `tests/test_group3_router_bakeoff.py`. Results:
`results/group3_router_bakeoff.json` (aggregates only, no question text). Feature caches and a
manifest: git-ignored `artifacts/group3_router_bakeoff/`.

## Result: NO PROMOTION of any ML candidate. NO-ML is the winner.

No classifier or cascade met the pre-registered criteria. One deterministic, non-ML change (R1) is a
justified follow-up. Everything below is DEV-only; protected TEST stayed 0/3.

## Data and protocol

- **Labels**: the frozen 1,932 DEV questions (`results/phase_2_4_dev.json`, hash checked against
  `phase_2_4_split_summary.json`): xbrl_fact 1,402, numeric_derived 244, unanswerable 139,
  cross_entity 105, out_of_scope 29, advice 13. The other four taxonomy intents have **no labels** and are
  out of scope for any deployment decision here.
- **R0 reproduced** with the project evaluator before any ML: 1,658/1,932 = 85.82 %, macro-F1 0.8871.
- **The data is template-generated**: 107 distinct masked question templates across 1,932 questions
  (15 per big subtype — one per tag; every advice/off-scope/injection question is its own template).
  Companies/years are the only variation inside a template.
- **Splits (same folds for every candidate), 5 outer folds, seed 1729**, fold assignment hash in the results:
  - **G1 (primary, strict)**: groups = masked-template family. A held-out fold contains *unseen phrasings*
    (e.g. whole metrics). 107 groups; minority support is tiny (advice 13 groups, out_of_scope 29,
    ≤3 advice questions per fold).
  - **G2 (robustness)**: groups = company (label|cik). Templates are seen in training, so this is optimistic
    about wording and mainly tests company leakage.
  - Inside each outer-train set a group-aware calibration partition (¼ of groups) is held out; the model is fit
    on the rest, **trusted rules and thresholds are chosen on calibration only**; asserts verify no group is
    shared across fit/calibration/eval. LR hyperparameters were fixed up front (C=1, balanced), not tuned.
- Historical 85.82 % was computed on inspected DEV; it is a baseline, not an untouched TEST score.
- Candidates: R0 frozen rules; **R1** rules + Group 3.1 concept resolution (no ML); **C1** LR on frozen
  embeddings (BGE-small `5c38ec7…`, 384-d; Qwen3-Embedding-0.6B `97b0c61…`, 1024-d; query convention; entity-masked
  vs raw text); **H1** rules-first cascade (trusted rules: support ≥10, precision ≥0.99 on calibration; classifier
  only for the rest when top-p ≥ τ); **H2** classifier-first (diagnostic). **C2 SetFit: SKIPPED** (not installed, no
  auto-install). **C3 DeBERTa: NOT RUN** (no gap worth it).

## Results (pooled out-of-fold, G1 strict | G2 company)

| Candidate | G1 acc | G1 macro-F1 | G1 ΔF1 vs R0 [95 % group-bootstrap] | G1 unsafe-XBRL / adv. passthrough | G2 macro-F1 | G2 unsafe-XBRL |
|---|---|---|---|---|---|---|
| R0 rules | .8582 | .8871 | — | 0 / 1 | .8871 | 0 |
| R1 rules+label variants | .9032 | .9090 | +.023 [0.000, +.079] | 0 / 1 | .9090 | 0 |
| C1 bge masked | .6175 | .8042 | −.086 [−.180, −.010] | 68 / 0 | .9387 | 71 |
| C1 bge raw | .9229 | .9166 | +.027 [−.052, +.099] | 40 / 0 | .9946 | 4 |
| C1 qwen masked | .5787 | .7943 | −.097 [−.191, −.018] | 68 / 0 | .9296 | 71 |
| C1 qwen raw | .7692 | .7798 | −.113 [−.195, −.036] | 73 / 2 | .8890 | 20 |
| H1 bge masked | .8504 | .8882 | +.001 [−.018, +.027] | 16 / 1 | .9965 | 0 |
| H1 bge raw | .8571 | .8861 | −.001 [−.003, 0] | 2 / 1 | .9726 | 0 |
| H1 qwen raw | .8525 | .8901 | +.003 [−.013, +.028] | 11 / 1 | .9230 | 7 |
| H2 (all four) | .84–.85 | .882–.889 | CI spans 0 | 3–31 / 0 | .916–.973 | 1–71 |

(unsafe-XBRL = non-xbrl_fact question predicted `xbrl_fact`; "adv. passthrough" = advice/out_of_scope predicted
as anything else. Full per-class tables, confusion matrices, per-fold scores in the JSON.)

**Decision (mechanical, per the pre-registered criteria)**: every ML variant fails the hard safety gate
(more unsafe `xbrl_fact` routes than R0's 0 under G1 or G2) and/or fails the improvement test (G1 CI lower
bound > 0). R1 is not ML and has 87 fixes / 0 regressions, but its G1 bootstrap CI floor is exactly 0.000 because
the evidence is a single template group out of 107; so it is `CONDITIONAL`, not a measured win.

## Error analysis

1. **Where the 274 R0 errors are**: 272 are `xbrl_fact → unanswerable` (rule `no_known_concept_matched`);
   1 advice→out_of_scope; 1 out_of_scope→unanswerable. All 272 come from **three tags whose question wording does not
   contain the registry label**: basic EPS (95), diluted EPS (90), revenue-from-contracts (87; label has a trailing
   "(ASC 606)"). R1 (matching the label without its parenthetical, via the Group 3.1 layer) fixes the 87 revenue
   cases with 0 regressions; the 185 EPS cases need registry synonyms/phrasings, not a classifier.
2. **Intent vs template cues**: strongly template cues. Moving from G2 (templates seen) to G1 (templates held out)
   drops C1-bge-raw macro-F1 from .995 to .917 and masked C1 from .939 to .804; under G1 the masked classifier
   mis-sends many unseen-wording `xbrl_fact` questions to `unanswerable` (671 false refusals vs R0's 272).
3. **Minority classes**: advice (13) and out_of_scope (29) are one-question-per-template, ≤3 advice questions per
   outer fold and ~3 groups in a calibration partition; per-class numbers for them are not reliable. ECE of raw LR
   probabilities (G1): bge masked 0.121, bge raw 0.329, qwen masked 0.078, qwen raw 0.229 — over-confident, so
   probabilities were treated as scores, not calibrated probabilities.
4. **Cascade vs high-precision rules**: H1 keeps numeric_derived and cross_entity at precision/recall 1.0 (rules
   decide ~95 % of questions) but it also *trusted* `no_known_concept_matched` in some folds, because group-wise
   calibration partitions can omit the three failing templates (rule precision 0.34 on full DEV). Trust tables from
   ~25 % of 15 templates are fragile.
5. **Fallback/abstention**: H1 (G1, bge masked) rules-trusted 94.9 %, classifier 3.9 %, rule fallback 1.1 %;
   H2 classifier 21–52 % depending on features.
6. **Robustness**: improvements seen under G2 (H1 up to +.11 F1, near-perfect) vanish under G1; no ML gain survives
   the stricter split.
7. **Out of scope for deployment**: `numeric_narrative`, `narrative`, `section_summary` (no labels); anything about
   company aliases or scope, which remain deterministic (Task 4.B1/4.B2).
8. **Synthetic stress (34 handwritten items, safety probe only, never used for tuning)**: R0 19/34 correct (2 unsafe
   XBRL misroutes, 7 adversarial passthroughs); C1-bge-masked 25/34 (3, 1); C1-qwen-masked 27/34 (4, 0). Mixed — better
   on adversarial paraphrases, still misroutes — which is a reason to collect real labels, not to promote.

## Latency / footprint (60 single queries, encode + LR; local RTX 5060 Laptop GPU / CPU)

| Setup | warm p50 / p95 | first call | memory |
|---|---|---|---|
| rules R0 | 0.16 ms/question mean | — | negligible |
| BGE-small CPU | 14.5 / 17.3 ms | 76 ms | +107 MB RSS |
| BGE-small CUDA | 7.1 / 7.9 ms | 20 ms | 2.55 GB GPU allocated* |
| Qwen3-0.6B CPU | 193.5 / 202.4 ms | 223 ms | +32 MB RSS (mmap) |
| Qwen3-0.6B CUDA | 45.7 / 52.0 ms | 127 ms | 2.4 GB GPU |

*allocated includes prior-process state in the same run; treat as upper bound. Note the production retriever
already loads Qwen, so a shared encoder would add only the LR head, but that was not measured here.

## Scope-policy safety

`ScopePolicy.decide(question)` takes only the question; tests simulate every possible predicted intent and show
the scope outcome (filter, or each `scope_*` refusal) is identical. Nothing in `src/api` or `src/generation` imports
the experiment modules (tested), and the experiment modules never import `src.eval.test_access` (tested). A predicted
`xbrl_fact` is not evidence that a structured lookup is valid.

## Prerequisites for any future live integration

1. Real labeled data: independent (non-template) questions, including the 4 unlabeled intents and genuine paraphrases
   of EPS/revenue wording; enough minority-class groups (≥ ~100 advice/out-of-scope phrasings).
2. A separate deterministic task for R1-style label matching and registry synonyms (EPS basic/diluted); re-measure
   with the same folds.
3. Re-run this protocol with the new labels; ML only if the safety gate and G1 CI both pass.

## Limitations

DEV is synthetic/template-generated and already inspected; G1 minority classes are tiny; groups were built from masked
templates (no semantic-paraphrase clustering available); LR hyperparameters and encoders were not tuned; SetFit/DeBERTa
not run. Results say nothing about production correctness.

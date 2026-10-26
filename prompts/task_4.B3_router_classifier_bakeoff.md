# Task 4.B3 — Offline Router Classifier Bake-off

## Mission

Run a reproducible **offline** experiment to determine whether a small supervised intent classifier improves the existing SEC RAG rules-first router. Compare a frozen rules baseline, an embedding-plus-logistic-regression classifier, an optional SetFit classifier, and carefully designed rules-plus-classifier cascades. **Do not integrate any candidate into live FastAPI in this task.** This is a measured selection experiment, not a mandate to deploy ML.

The project's historical Phase 3 Task 3.8 and the new Group 3 Task 3.1 are different tasks. This file is **Group 3 / Task 4.B3**, following Task 4.B1 query understanding and Task 4.B2 Gate B metadata routing.

## 0. Mandatory preflight and boundaries

Operate **only** in `C:\Om\Codes\RAG`. Do not modify or depend on the paused `C:\Om\Codes\RAG-router` worktree or its experimental branch. Before edits, record:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git status --short
git log -5 --oneline
git worktree list
```

Expected latest completed features: Group 2 production Qwen retriever (10,487,096 rows); Task 4.B1 deterministic query understanding; Task 4.B2 Gate B live metadata prefilter and fail-closed scope policy. **Inspect code and current Git state to confirm; do not assume these changes were committed.** If Task 4.B1/4.B2 work remains uncommitted, preserve it, inventory it, and explicitly distinguish your new changes. Do not auto-stage, reset, discard, or overwrite other work. If checkout/branch changes would threaten uncommitted files, remain in place and report rather than changing branches.

Explicitly **do not**:
- edit `src/api/app.py`, `src/api/service.py`, `src/api/dependencies.py`, `src/api/scope.py`, `src/generation/minimal.py`, live `/query` or `/status` behavior, or live configuration;
- change the production retriever, LanceDB data, cache keys, guardrails, citation handling, model selection, or XBRL lookup;
- enable CRAG (the 0.5531 DEV-corpus threshold is not production-calibrated), a reranker, tree navigation, multi-value fan-out, or unscoped dense retrieval;
- train on, inspect labeled content from, evaluate on, or increment the **protected SEC TEST** set (0/3 official runs must remain 0/3);
- use OpenRouter, paid inference, AWS, external model downloads or network calls without explicit approval;
- commit or push unless separately instructed.

Prefer offline/cached models and local CPU/GPU resources. Do not upgrade shared dependencies or alter `.venv` without a documented necessity and explicit approval. Treat `.env.example` and existing untracked clutter as user-owned.

## 1. Establish authoritative repository evidence

Read and reconcile with actual source:

```text
Progress.md
project_plan/PHASE3_RULES_FIRST_ROUTER.md
project_plan/GROUP3_QUERY_UNDERSTANDING.md
project_plan/GROUP3_LIVE_METADATA_ROUTING.md
project_plan/TASK_4A_PRODUCTION_DENSE_RETRIEVER.md
project_plan/PROJECT_EXECUTION.md
src/router/rules.py
src/router/understanding.py
src/api/scope.py
src/eval/phase3_router.py
relevant scripts/tests/eval dataset readers
```

Historical frozen rules benchmark from Task 3.8 (verify against actual result artifact):

```text
N = 1,932 labeled DEV examples
Accuracy = 1,658 / 1,932 = 85.82%
Macro-F1 = 0.8871
Six represented intents:
  xbrl_fact       1,402
  numeric_derived   244
  unanswerable      139
  cross_entity      105
  out_of_scope       29
  advice             13
```

Historical error pattern: `xbrl_fact` recall around 0.806; `unanswerable` precision around 0.337. **These are the existing baseline's measured figures, not the candidates' results.** Reproduce them using the project's official evaluator before doing ML, otherwise STOP and report the discrepancy.

Important: The broader taxonomy mentions `numeric_narrative`, `narrative`, and `section_summary`, but the original frozen DEV dataset contains zero examples of these. Do not fabricate labels or imply the experiment validates unseen intents. Check the actual authoritative label inventory; do not assume all 10 have supervised coverage.

## 2. Separate three decisions (critical)

A. **Entity/time extraction** (deterministic; Task 4.B1): company aliases/CIK, FY, form, section, metric. Preserve existing extraction rules and their ambiguity signals.

B. **Intent classification** (this task): classify what the question asks. A classifier may assist only where it is supported by evidence.

C. **Execution/scope policy** (Task 4.B2, unchanged): decide whether a query is eligible for CIK/FY-filtered narrative retrieval, structured XBRL, or a fail-closed refusal. The new intent classifier must **never** override `scope_company_ambiguous`, `scope_multi_value_unsupported`, `scope_fiscal_year_unsupported`, `scope_form_type_unsupported`, or `scope_company_required` merely to increase apparent coverage. A predicted `xbrl_fact` label is NOT sufficient proof that an XBRL fact lookup is semantically/structurally valid.

Measure intent quality separately from route-policy safety. Avoid treating an offline intent score as measured production correctness.

## 3. Dataset audit, splits, and leakage defense

Inspect the frozen DEV records, annotation provenance, train/validation split possibilities, per-intent supports, original generation templates, duplicate and near-duplicate patterns. Never touch protected TEST.

- The 1,932 DEV questions were used to select and report the rules router. Treat the historical 85.82% metric as a **previously inspected baseline**; it is not an independent untouched TEST score.
- If no separately permitted training labels exist, implement a reproducible split **within DEV** for candidate development, but keep a strict held-out evaluation fold that is not used for fitting/calibration/threshold selection. Prefer grouped cross-validation or group-aware train/calibration/evaluation partitions by question-template family / near-duplicate semantic family / normalized question, with company identity considered where feasible.
- Group duplicates and paraphrases, multiple versions of the same template, and company/year substitutions together to prevent optimistic leakage. Document group construction. If there are too few independent groups in a minority class to evaluate reliably, report the limitation rather than using an unsafe random split.
- Do not train a classifier on the same records used to estimate its final held-out performance.
- Build immutable or reproducibly generated split manifests recording counts, class support, group counts, train/calibration/eval separation, seed, content/schema provenance and hashes. Keep raw questions out of published summary output unless permitted by project conventions.
- Ensure preprocessing and feature fitting are train-only. Sentence embeddings may be generated offline for frozen, pretrained encoders, but any trained downstream transform/classifier and calibration must fit only permitted training portions.
- Include at least one stress set of **handwritten synthetic adversarial examples** for safety only, clearly identified as synthetic and **not part of official DEV/TEST metrics**. Do not use these stress probes to tune the final held-out evaluation.

## 4. Baselines and candidate set

Evaluate the following, using **the exact same split/folds** for fair comparisons:

**R0 — frozen rules-only baseline.** Call existing `classify_intent()` unchanged (or a pure wrapper) and reproduce historical full-DEV result separately. Report its split-specific metrics alongside all candidates.

**C1 — local sentence embeddings + logistic regression.** Use a cached, pinned, suitable sentence encoder (e.g. currently available Qwen3 embedding model only if practical) and scikit-learn LogisticRegression. Prefer a smaller cached encoder if Qwen makes latency uncompetitive. Explicitly document model name/revision/dimension, feature normalization, train-only scaler if used, hyperparameters, class weights, and random seed. Check tokenizer conventions: query/document prefix can affect embedding quality. Do not download or switch models silently.

**C2 — SetFit or another lightweight sentence-transformer classifier, CONDITIONAL.** First verify it is installed and the necessary model weights are available offline. If absent, record `SKIPPED: dependencies/model unavailable offline` and continue; don't auto-install. If available, evaluate with matching split discipline and resource caps.

**C3 — DeBERTa-small/other larger classifier, OPTIONAL.** Only if the first candidates show a meaningful, documented gap and all offline dependencies are already present. Do not run an hours-long transformer fine-tune just to populate a comparison table. May be `NOT RUN — not justified`.

**H1 — rules-first, classifier-assisted cascade.** Apply validated high-specificity deterministic intent rules first; call the classifier only on ambiguous cases, using confidence-calibrated thresholds and explicit fallback. Evaluate multiple thresholds **on calibration data only**; select a single frozen threshold before final evaluation. Do not change the official rules implementation in place in this task.

**H2 — classifier-first (diagnostic only).** Optional as an ablation if useful; do not make it the production recommendation by default. Compare against H1 for safety and calibration.

Do not treat classifier scores as calibrated probabilities unless reliability/calibration checks support that interpretation. The CRAG 0.5531 score threshold is unrelated and must not be reused.

## 5. Fair evaluation and explicit promotion criteria

Metrics (each fold and pooled where statistically meaningful):

- overall accuracy, macro-F1, weighted-F1, per-intent precision/recall/F1/support;
- confusion matrix; specific `xbrl_fact -> unanswerable` and `unanswerable -> xbrl_fact` counts;
- error costs: false refusal on answerable questions, false answerable / dangerous XBRL misroute, out-of-scope/advice misses, cross-entity and multi-value mistakes;
- classifier abstention/fallback rate, cascade coverage and rules-vs-ML decision share;
- calibration: reliability buckets, ECE/Brier score when defensible, class imbalance and minority support;
- inference latency p50/p95 (CPU and/or GPU environment stated), warm model load/memory footprint, first-call behavior; avoid comparing cached embeddings to full online query costs;
- paired error changes vs R0 with confidence intervals or bootstrap over **groups**, not individual leakage-correlated questions. State uncertainty and small minority-class limitations.

Use this **selection order**:

1. **Hard safety gate:** no demonstrated increase in dangerous route decisions or bypasses of Group 3.2 fail-closed scope policy. Any evidence of uncontrolled ambiguity/unsupported-format widening is disqualifying.
2. **Meaningful macro-F1 or important error reduction on held-out grouped evaluation** compared with R0, with uncertainty; not merely higher train-set accuracy.
3. **Acceptable latency/memory/offline maintainability** with a documented operational budget. Do not invent a target SLA; report observed trade-offs.
4. **Prefer simpler rules or C1** if results are tied or noisy. `NO-ML` is a valid winner.

Record outcomes as `WINNER`, `CONDITIONAL`, or `NO PROMOTION`, with objective reasons. Do not report a candidate as production-ready solely from a single random-split win. If the class imbalance prevents a trustworthy evaluation, recommend a new labeled-data collection task rather than fabricating certainty.

## 6. Module and artifact organization

Fit existing repository patterns, but prefer a small, isolated offline experiment boundary:

```text
src/router/classifier.py             # model wrapper / prediction contract (offline, no live import)
src/router/cascade.py                # pure offline policy wrapper; no FastAPI wiring
src/router/evaluate_classifier.py    # reusable candidate evaluation helpers (if needed)
scripts/run_group3_router_bakeoff.py  # deterministic CLI entry point
configs/group3_router_bakeoff.json   # explicit seed/models/split/calibration config
results/group3_router_bakeoff.json   # compact tracked aggregate findings
project_plan/GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md
project-specific tests for all new logic
```

Adjust naming to codebase conventions, and avoid creating placeholder classes/modules that add no value. Trained model weights and cached feature matrices must remain under **git-ignored `artifacts/`**, with a manifest containing source hash, configuration hash, model revision, feature dimension and checksum. Never commit weights, raw 1,932-question label dumps, giant matrices or per-question private content.

Do not modify existing frozen Phase 3 ablation artifacts or protected evaluation stores. A new Group 3 result file must clearly distinguish this experiment's split from the original rules benchmark.

## 7. Verification

Before changes, run:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

Most recent user-verified portable baseline: **2,478 passed, 38 deselected** after Gate B (verify locally; the earlier 2,432 passed figure was pre-Gate B). If the repository has changed since then, record differences rather than assuming a regression.

After implementation:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest tests/test_router_rules.py tests/test_phase3_router.py tests/test_query_understanding.py tests/test_api_metadata_routing.py
```

Run the repo's non-generation regression (`python -m pytest -m "not generation_api"`) only if reasonable in the current environment; clearly differentiate confirmed failures from the known Windows pandas DLL/Application Control issue (previously 2 environment-related failures). Do not paper over failures or weaken preexisting assertions. Ensure the experiment's tests do not require model downloads, long training, production LanceDB scans, protected TEST, API credentials or cloud access. Add small synthetic, mock-based tests for each policy invariant.

Make the experiment rerunnable offline with a brief command, but **do not assume `SetFit` is installed**. A conditional skip should be an explicit reported result, not an exception swallowed silently.

## 8. Scope-policy invariants to test

Preserve documented Gate B behavior for **production narrative dense routing**:

- one resolved CIK + explicit FY: allow `cik` and `fiscal_year` filter;
- one CIK + unclear fiscal-year semantics: CIK-only;
- ambiguous names, overlapping name aliases, unknown CIK: refuse rather than narrowing by guess;
- multiple companies, multiple years, ranges: no silent single-value selection; fail-closed for current live policy;
- unsupported forms `10-Q`, `10-K/A`, `8-K`, `10-KT`: refuse on the applicable dense route;
- no company: refuse unless the existing explicit unscoped opt-in is enabled (this experiment must not change that flag);
- FY outside production dense corpus 1993–2020: unsupported for the dense path;
- structured XBRL branch stays first and unchanged;
- valid filtered search with zero matches never silently retries unfiltered.

The ML classifier must not be allowed to make these scope-policy decisions. Pure offline tests may simulate different intent predictions and verify unchanged scope outcomes, but do not call the actual live API in the experiment.

## 9. Error analysis questions to answer

Produce a compact, interpretable report addressing:

1. How much of the 274-error historical rules gap is specifically `xbrl_fact -> unanswerable`, and how many were fixed vs regressed in grouped validation?
2. Does the classifier learn intent or simply company-year-template lexical cues?
3. How reliable are scores on minority `advice` (13) and `out_of_scope` (29) classes?
4. Does the cascade preserve high-precision rule detections for `numeric_derived` and `cross_entity`?
5. How often does the classifier require fallback/abstention?
6. Is any measured improvement robust to group-aware split changes?
7. Which unsupported or unlabeled intents should be explicitly out of scope for deployment?
8. Does the classifier meaningfully improve *intent classification* while keeping the separate company alias and production scope limitations clear?

Avoid showing user-private question text or mislabeled examples in publicly tracked reports. A few manually authored synthetic examples are fine.

## 10. Documentation, safety and Git

Append an honest dated entry to `Progress.md` and create/update `project_plan/GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md` covering: exact data/split provenance, reproducibility, candidates run/skipped, metrics, confusion matrices, uncertainty, latency/memory, negative results, winner decision, and what is **not** integrated.

Before the final report run `git status --short`, `git diff --stat`, `git diff --check`; distinguish changes already present at task start from new changes. **Do not stage, commit or push.** Keep `.env.example`, Archify and unrelated untracked user files unchanged. Verify none of the ignored multi-GB production artifacts or credentials were modified or exposed.

Protected TEST access remains **0/3**; no OpenRouter; no AWS; no production index rebuild.

## 11. Stop condition and final report

STOP after completing the offline bake-off and its tests. No live routing integration, no retriever wiring, no new public API, no promotion to production.

Use this final report format:

```text
TASK 4.B3 RESULT: WINNER / CONDITIONAL / NO PROMOTION

PRE-FLIGHT
- branch/HEAD, dirty files protected
- baseline and label/split provenance

CANDIDATES
- R0, C1, C2 (run or skipped), C3 (optional), H1
- model IDs/revisions, training data sizes, resource usage

METRICS
- accuracy/macro-F1 and per-class results on same grouped held-out protocol
- rules delta, confusion/errors, unsafe-route counts
- threshold/calibration quality, fallback coverage
- latency p50/p95 and footprint
- uncertainty and limitations

SELECTED POLICY
- why the winner was selected (or why no candidate is promotable)
- prerequisites for a future live integration task

TESTS AND SAFETY
- doctor/portable/targeted tests
- protected TEST 0/3, OpenRouter 0, AWS 0
- no live API changes, no index rebuilt

FILES AND GIT
- files created/modified
- git status and diff summary
- commit/push: NOT DONE

STOP: Await review before production integration.
```

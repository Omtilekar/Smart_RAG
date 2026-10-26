# Task 4.B4 — Deterministic Router Concept Matching (EPS + Revenue)

## Objective

Improve the **offline deterministic rules-first intent router** by fixing demonstrable XBRL concept-recognition gaps, without training/deploying ML or changing the live FastAPI query path. Deliver a defensible, leakage-aware before/after evaluation and a **GO / NO-GO recommendation**, not automatic production promotion.

**Project:** `C:\Om\Codes\RAG` (main worktree). **Do not touch:** `C:\Om\Codes\RAG-router` or `experiment/group3-router-bakeoff`.

**Task identity:** `task_4.B4_deterministic_router_concept_matching.md`. This is Group 3 follow-up work under Phase 4; it is **not** a rerun of historical Phase 3 Task 3.4.

## Confirmed context and evidence to audit (do not assume the prose equals code)

- Task 4.B3 selected **NO-ML**: frozen R0 rules: 1,658/1,932 = 85.82% accuracy, macro-F1 0.8871. Its group-aware G1 experiment reported R1 deterministic concept improvement: macro-F1 ~0.909, zero unsafe XBRL routes, but paired bootstrap improvement CI lower bound **0.000**, so not yet a robust win.
- Of 274 R0 errors, 272 were `xbrl_fact -> unanswerable`: **basic EPS 95**, **diluted EPS 90**, **revenue from contracts 87**. R1 reportedly resolved 87 revenue cases without regression. The EPS cases need grounded synonyms rather than guessing.
- Task 4.B3 ML candidates failed the safety gate; **no classifier is promoted**. DEV has 1,932 questions covering six supported intent labels; it is template-generated with 107 masked templates, and contains no validated narrative, numeric_narrative, or section_summary examples. Minority class uncertainty is significant.
- Existing Group 3.1/3.2 `src/router/understanding.py`, `src/api/scope.py` and live Gate B enforce safe metadata scoping; these are **not** part of this task. Production full-index Qwen3 retrieval was verified earlier; no reindex/reembedding necessary.
- Prior results from B3 are in `project_plan/GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md`, `results/group3_router_bakeoff.json`, `configs/group3_router_bakeoff.json`, plus the runner in `scripts/run_group3_router_bakeoff.py`. Verify existence and inspect format.

## 0. Preflight: preserve work and take baseline

From `C:\Om\Codes\RAG`, inspect:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git status --short
git log --oneline -5
git worktree list
```

The last reported main commit was `bf1e358` with B1/B2/B3 edits not yet committed and `.env.example` modified separately. **Do not assume these remain true; inspect current state.** Never `git add -A`, `git clean`, `reset --hard`, stash, delete, checkout over, or silently commit existing user changes. If B1–B3 are uncommitted, preserve them and implement B4 additively. Report the initial diff and distinguish previously modified files from this task's edits. Do not push or commit without explicit approval.

Before editing, run read-only baseline checks:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

If an environment restriction prevents a run, report precisely; do not suppress failures. The most recent reported portable baseline after B3 was **2,502 passed, 38 deselected**; compare against *actual* current numbers.

## 1. Source-of-truth audit

Read the real implementations and documentation, including at least:

```text
src/router/rules.py
src/router/understanding.py
src/eval/tag_registry.py
configs/eval_tags.yaml
src/eval/phase3_router.py
src/router/classifier.py          # if present: inspect only, no ML
src/router/cascade.py             # if present: inspect only, no ML
src/router/evaluate_classifier.py # if present: inspect only, no ML
scripts/run_group3_router_bakeoff.py
project_plan/PHASE3_RULES_FIRST_ROUTER.md
project_plan/GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md
results/group3_router_bakeoff.json
project_plan/GROUP3_QUERY_UNDERSTANDING.md
project_plan/GROUP3_LIVE_METADATA_ROUTING.md
```

Locate the existing deterministic concept resolver and decide the **smallest safe reuse point**. Prefer improving a shared concept synonym mechanism rather than adding disconnected rules to both `rules.py` and `understanding.py`, but do **not** refactor large working modules just for elegance. Preserve the approved 15-tag XBRL registry and existing accounting semantics. Inspect the exact source registry field names and return types before modifying them.

Produce a short written audit identifying:
- what currently recognizes basic EPS, diluted EPS, and revenue-from-contracts;
- why the three groups fail;
- whether R1's revenue change is already present in current code, only experimental, or missing;
- exact collision and ambiguity risks of each synonym;
- what functions are shared by offline evaluation versus live production paths.

## 2. Safety contract — strict semantic matching

Implement **deterministic, explainable, concept-to-tag phrase matching** with **high precision**. Explicit, traceable synonyms may be added for:

- basic earnings per share (EPS), including appropriately disambiguated “basic EPS” and variants;
- diluted earnings per share (EPS), including appropriately disambiguated “diluted EPS” and variants;
- revenue from contracts with customers, using the existing registry's canonical tag/label and tested wording.

Rules:

1. **Do not** classify bare “EPS”, “earnings”, “income”, “per share”, “revenue”, “sales”, or other broad ambiguous strings as a specific canonical tag without evidence establishing the intended concept. In particular, never conflate **basic** and **diluted** EPS.
2. Match whole words / bounded normalized phrases; reject substring accidents (`basic` embedded in another token, words inside company names, punctuation tricks). Preserve deterministic precedence and document conflicts.
3. Handle punctuation, case, spacing and common phrasing variations that are semantically safe. Avoid expanding to unsupported accounting equivalences (e.g., “net sales” to RevenueFromContractWithCustomerExcludingAssessedTax) unless the registry and evidence explicitly justify them.
4. **Do not change the frozen XBRL truth contract**, registry coverage, numeric derivation, units, period definitions or fact lookup behavior. This task is about mapping a user phrase to an already-recognized concept.
5. The resolution API must surface **unknown/ambiguous** rather than guessing. For queries mentioning both basic and diluted EPS, preserve multi-concept semantics or refuse/abstain according to existing routing contract; never silently pick one.
6. Do not embed synthetic question templates, tag-specific answer leakage, company IDs, or answer values in rules. Do not hardcode memorized DEV strings. Synonyms need semantic justification and a clear audit table.
7. Keep `src/api/`, `src/generation/`, `src/api/scope.py`, production retriever, and the cache/guards unchanged. If the concept resolver is imported in a live structured XBRL path, first map the call graph; isolate changes or demonstrate that all live behavior remains safe with dedicated tests. **No live router promotion**.

## 3. Test plan before implementation

Write focused **red tests** first on tiny synthetic fixtures and real registry mapping, including:

- exact basic-vs-diluted EPS distinction under multiple common word orders;
- “basic and diluted EPS” / two concepts / conjunctions -> explicit ambiguous or multi-concept handling, no arbitrary winner;
- generic “EPS” -> no invented basic/diluted tag;
- revenue-from-contract variants -> correct only when unambiguous;
- potentially misleading “revenue,” “sales,” “operating income,” and “net income” -> no overmapping;
- word-boundary, pluralization, possessives, hyphens, Unicode punctuation, whitespace/case;
- unrelated XBRL concept labels and non-XBRL narrative prompts -> no regressions;
- adversarial phrase injection and unsupported instructions -> no new routing/guard bypass;
- deterministic output across process runs/ordering; no metadata CIK/FY effect.

Choose expected output using actual existing APIs. Do not fabricate new expected return contracts when the repository already defines them.

## 4. Evaluation protocol — distinguish in-sample repair from generalization

Before running the final evaluation, freeze versioned configuration and definitions. Reproduce **exactly** the prior R0 evaluation with the repository's own scorer and frozen DEV set/hash, not a homegrown approximation. Do not modify DEV/TEST membership, relabel items, unfreeze the official datasets, or read protected SEC TEST. Keep protected TEST **0/3**.

Evaluate at least:

```text
R0: original frozen rules as reproducible baseline
R1: B3 deterministic revenue candidate (if reconstructible)
R2: proposed EPS + revenue improvements
```

Use an immutable baseline implementation/commit-based import or other rigorously verified method; do not pretend that a modified file is still the frozen R0. Show source/config fingerprints for each. If R0/R1 cannot be reconstructed faithfully, report that and use only valid comparisons; **do not invent a baseline**.

Evaluate on:

1. **Frozen 1,932 DEV questions**: aggregate accuracy and macro-F1, confusion matrix, per-intent precision/recall/F1, especially `xbrl_fact` and `unanswerable`.
2. **Same G1 held-out-phrasing folds** as B3, with group IDs, seed, calibration separation and paired group-bootstrap methodology reused unmodified where available. Critical: if a proposed EPS synonym was designed from a held-out DEV template's wording, G1 no longer provides a fully blind estimate; flag this as **development-set-informed repair** and interpret confidence intervals accordingly. Do not claim new generalization from targeted template repairs alone.
3. **Same G2 held-out-company folds**, reported as secondary diagnostic, explicitly not proof of phrasing generalization.
4. **Independent stress probes** written without reusing DEV template strings, including counterexamples and semantically hard near-misses. Keep these tests **untuned after inspection**; separate developer-authored acceptance probes from truly independent real-user data. If reusing B3's 34-item stress set, treat it as previously inspected development material, not blind independent evidence.

Output confusion movements and per-concept counts: exactly how many basic EPS, diluted EPS, revenue false refusals were fixed, which stayed wrong, and what newly incorrect or unsafe `xbrl_fact` routes were introduced.

For estimates report confidence intervals where defensible, but do not assert a lower CI > 0 if it is not. Never hide uncertainty from 107 groups and minority supports (advice 13; out_of_scope 29).

## 5. Hard promotion gates

The task only selects a **candidate**. Decide GO / NO-GO for a later production integration task, with all of these explicit:

- **Zero newly unsafe XBRL routing decisions** on frozen DEV, grouped held-out folds, and negative/collision stress probes; any unsafe route is a hard NO-GO.
- Zero basic/diluted conflation and no unexpected fallback to a concept when unspecified.
- No regression of existing XBRL structured facts, numeric_derived, cross_entity, advice, out_of_scope and `unanswerable` behavior unless deliberately justified and separately approved; default is **zero new regressions**.
- No test of unrepresented narrative/section_summary intents can be claimed passed merely from the six-class DEV results.
- Report measured improvement and uncertainty candidly; if only one or two previously seen template groups benefit, call it **targeted correctness repair**, not broadly validated router quality improvement.
- Existing Gate B company/year/form refusals and cache/security invariants remain unchanged.

If gates pass, outcome is **GO for an explicitly reviewed future integration only** — no automatic wiring into FastAPI or deployment. If gates fail, select NO-GO, preserve R0, document concrete failures.

## 6. Reproducible artifacts and documentation

Create a small deterministic eval entrypoint consistent with existing repo conventions, e.g. `scripts/evaluate_group3_concept_matching.py`, unless an existing evaluator can be reused without modification. Freeze a tracked small config (e.g. `configs/group3_concept_matching.json`) with source identities, exact synonyms/precedence version, scope and evaluation methodology. Save a small JSON result (e.g. `results/group3_concept_matching.json`) with **aggregates only**: no question bodies, private user data, embedding arrays, secrets or oversized artifacts. Include paired bootstrap CI methodology and seed, if used.

Write `project_plan/GROUP3_DETERMINISTIC_CONCEPT_MATCHING.md` documenting:

- problem, evidence, and root cause by concept;
- source-backed synonyms and negative matches;
- exact changes and effect on shared resolution APIs;
- R0/R1/R2 comparison with uncertainty;
- grouped evaluation design, leakage caveats, and counterexamples;
- safety gates, GO/NO-GO, explicit non-promotion;
- complete rerun instructions and remaining limitations.

Append a concise Task 4.B4 record to `Progress.md` **only if writes are permitted**. The prior Task B3 append was denied by the environment; this was not a content rejection. If denied again, **do not overwrite or rewrite the file by a workaround**; record a ready-to-paste progress entry in the project_plan report and list that restriction in the final report. Do not rewrite history.

## 7. Validation

Run, using the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_router_rules.py tests/test_phase3_router.py tests/test_query_understanding.py tests/test_group3_router_bakeoff.py
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api"
```

Also run the new concept test module and the smallest relevant API/structured-XBRL tests if any imported resolver was changed. Reconcile actual test names by inspection rather than silently skipping missing files. The previous B3 report: portable **2,502 passed / 38 deselected**; non-generation **2,539 passed / 0 failed** on that run; historically two pandas DLL failures have been intermittent under Windows Application Control. Report their exact status if they recur; never call a partially failing suite green. No actual paid provider requests: mock/fake provider only when needed.

Ensure offline execution (no Hugging Face downloads, OpenRouter, AWS or internet dependency). No production-vector or XBRL artifact writes.

## 8. Git and worktree safety

Do **not** stage, commit or push without further user instruction. Show task-only file list and current `git status --short` in the final report. Preserve modified `.env.example`, unrelated untracked files and the paused router worktree. Do not modify any previous experiment's results or frozen eval artifacts; append new versioned outputs. Keep the existing ML bake-off code as offline historical evidence; do not delete it because ML was rejected.

## 9. Final report format

Return:

```text
TASK 4.B4 VERDICT: GO FOR FUTURE INTEGRATION / NO-GO
PRE-FLIGHT: branch, commit, initial dirty files preserved
AUDIT: exact EPS/revenue root cause, existing R1 state, call graph
IMPLEMENTATION: changed files, synonym decisions, negative cases
EVALUATION: R0/R1/R2 frozen DEV, G1/G2, CIs, 3-concept breakdown
SAFETY: newly unsafe routes, conflations, regressions, Gate B invariants
TESTS: commands with exact pass/fail counts and known environment failures
ARTIFACTS: configs, script, aggregate JSON, report, Progress status
PROTECTED TEST 0/3; OPENROUTER 0; AWS 0; REINDEX NO; LIVE API CHANGE NO
GIT: staged? committed? pushed? (all must be NO)
NEXT: integration recommendation only; STOP
```

**Stop once results are verified and reported. Do not proceed automatically to aliases, production integration, classifier training, or Git operations.**

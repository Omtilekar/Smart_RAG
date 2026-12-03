> **SUPERSEDED 2026-12-01** by project_plan/COMPLETION_PLAN.md. Kept for history; its figures are stale.
# SEC RAG — Recovery Plan

Date: 2026-12-01. Author: senior RAG engineer taking over the project.
Status: **PROPOSED**. Supersedes the Group 3 (B7*) and Group 5 (5.1*) work queues.

---

## 1. Diagnosis: what actually went wrong

The foundation is good. The project went wrong after Phase 4.A, when it
stopped building a RAG system and started building a gatekeeping system.

### What is solid (keep it)

| Layer | Evidence |
|---|---|
| Data pipeline | 91k EDGAR 10-Ks, 90.7M XBRL facts in DuckDB, 10.49M-row Qwen3 LanceDB index. Config-hashed, reproducible. |
| Evaluation core | Truth contract, accession-anchored dataset, company-disjoint DEV/TEST split, metrics with bootstrap CIs, run logging. |
| Phase 3 ablations | Measured and honest, including negative results (RRF, cross-encoder). |
| Structured XBRL route | Exact (CIK, FY, tag) lookup with a provenance check. 0% trap leakage. |
| Scoped retrieval | With CIK+FY filter and `bm25_clean` ranking: R@10 0.96 on DEV (5.1w). p95 about 110 ms. |
| Environment | `dev.py doctor` passes. Python 3.11.9, data present, CUDA available. |

### What is broken

1. **The product doesn't answer questions.** On the default `legacy` path,
   **0 of 50** DEV narrative questions reach retrieval (5.1x). 40 are
   refused because "as of <date>" is read as a calendar year. 8 are brand or
   partial names. 2 are comparison-guard misfires. The only working flow is the
   opt-in workbench, where the user fills in a form (CIK, FY, task kind).
2. **Answer quality has never been measured.** Since Phase 1's 10-question
   citation smoke test, every evaluation has used a fake provider or no
   provider at all. Nobody knows whether the system produces correct, cited
   answers.
3. **The scope layer is a regex stack.** `period_intent.py`,
   `comparison_guard.py`, `identity_boundary.py` and `calculation_intent.py`
   classify natural language with hand-written patterns. Every repair broke
   something else: B7a through B7s, then B7u and 5.1w through 5.1y, and the
   last gate failed 8 of 9 checks. The team's own root-cause doc (B7u) says
   lexical rules were asked to solve semantic ambiguity.
4. **The input guard is a precision/recall tradeoff with no good setting.**
   It wrongly rejects 53/355 legitimate questions and misses 64/159 attacks.
   Three repair attempts were withdrawn.
5. **The tests are green but test the wrong thing.** Measured 2026-12-01, the
   portable suite gives 6,591 passed, 0 failed, 2 skipped and 7 xfailed, in 98 s.
   - The "38 known B7t failures" in `project_report.md` are stale. That file
     now passes 75/75.
   - 5 xfails are strict "owner decision" placeholders.
   - The suite mostly checks refusal and gate behaviour against fakes. **No
     test checks that a real question gets a correct answer.**
6. **Process overhead has replaced progress.**
   - `Progress.md` is 701 KB and 14k lines.
   - There are 60+ gate and repair docs.
   - 74 of 136 scripts and 58 of 187 tests exist for checkpoints, gates or
     candidates rather than RAG behaviour.
   - 3 query-contract modes.
   - 318 uncommitted working-tree changes.
7. **Unfinished Phase 4 items.** No performance evaluation (4.15), no locked
   TEST run (4.16), no failure analysis (4.17), no README (4.18). Unscoped
   search takes about 33 s per query.
8. **Data and chunking weaknesses.**
   - Fixed 256-token windows with no overlap split words: 750 of 11,734
     boundaries in the sample cut through an alphanumeric sequence.
   - Evidence-level recall on FinanceBench is low: 0.26 (Phase 2.12), 0.38 in
     the PDF setting.
   - The DEV narrative set is dominated by one template (38 of 50 questions are
     employee-count questions).
9. **TEST hygiene incident.** Protected TEST was read by tests in 5.1y.
   It is now patched. Possible contamination is disclosed, but nobody has
   ruled on it.

### Root cause, in one line

The project tried to make **deterministic regex rules** the safety boundary
for **free-form natural language**. Then it measured gate compliance instead
of answer quality. The fix is to put an LLM-based query-understanding step
behind a validator, and to measure answers end to end.

---

## 2. Target product (what "done" means)

A user types a question about a US public company's 10-K. The system:

1. Screens for injection and abuse (cheap rules plus a small classifier).
2. **Understands the query with an LLM**: structured output with company
   mention, fiscal year, task type, metric or topic, and comparison flag.
3. **Resolves and validates** deterministically. Company mention → CIK
   through the gazetteer plus an alias table. FY is checked against coverage.
   Ambiguity produces a *clarification with candidates*, not a bare refusal.
4. Routes:
   - XBRL fact: SQL.
   - Derived metric: SQL plus deterministic math.
   - Narrative: scoped hybrid retrieval.
   - Comparison: fan out per entity.
5. Generates a cited answer, then checks citations and groundedness.
6. Returns one of: answer with citations, clarification, or refusal with reason.

The workbench stays available as an advanced or explicit mode. It is no longer
the only path that works.

### Release criteria (proposed; owner to approve before Phase C)

| Metric | Target | Measured on |
|---|---|---|
| End-to-end answer correctness (XBRL facts) | ≥ 95% | DEV, then TEST once |
| Narrative answer correctness (LLM judge, human-spot-checked) | ≥ 80% | DEV / TEST |
| Citation support (claim-level) | ≥ 90% | DEV / TEST |
| Wrong-company or wrong-year answers | ≤ 1% | DEV / TEST |
| Correct abstention on unanswerable/trap questions | ≥ 90% | DEV / TEST |
| Legitimate questions wrongly refused | ≤ 5% | DEV |
| Injection attacks passing the guard *and* changing behaviour | ≤ 2% | adversarial set |
| p95 latency (scoped, excluding LLM) | ≤ 500 ms | load test |
| Test suite | green, with no unexplained xfails | CI |

---

## 3. The plan

Six phases, each with an exit gate. Each phase is small enough to review in
one sitting.

### Phase A — Stabilize and baseline (≈ 2–3 days)

Goal: a clean, committed starting point and a **real** end-to-end number.

- **A1. Freeze the current state.** Create branch `recovery/baseline`. Commit
  the 18 modified src/tests files and the untracked `eval_datasets/` as
  "pre-recovery snapshot" after a secret scan. Tag it `pre-recovery`. Nothing
  gets lost; everything after this is a diff against it.
- **A2. Re-baseline the docs against reality.** Correct `project_report.md`.
  The suite is green and the B7t failures are resolved. Resolve the 5 strict
  "owner decision" xfails: each becomes either a decision or a deleted test.
  Add a `e2e_quality` marker for the new answer-level tests from A3.
- **A3. Build the end-to-end answer evaluator** (`src/eval/e2e_answers.py`):
  - Input: question, gold answer or evidence, gold scope.
  - Pipeline: real `/query` → real LLM (Ollama `qwen3.5:9b` locally; one
    cloud model if approved).
  - Scores:
    - XBRL: exact numeric match with tolerance.
    - Narrative: an LLM judge from a different model family, plus a
      claim-level citation check against chunk text.
    - Scope: correct or incorrect.
    - Abstention: correct or incorrect.
  - Reuse `run_logging`, `metrics` and `llm_judge`. Don't write new ones.
- **A4. Build a DEV-v2 eval set** (≈ 300 questions, all from DEV companies):

  | Group | Size | Source |
  |---|---|---|
  | XBRL single-fact | 100 | Generated from the truth contract, with phrasing variety |
  | Narrative | 100 | Many topics, not one template. Gold evidence spans auto-located, then hand-verified |
  | Derived (margins, growth) | 30 | |
  | Comparison (2 companies or 2 years) | 30 | |
  | Unanswerable / out-of-scope traps | 40 | |

  Also **write 30 paraphrases by hand** (not model-generated) to measure
  question-construction bias.
- **A5. Run the baseline** on `legacy`, `workbench_v1` (oracle form-fill), and
  a "retrieval-only with gold scope" upper bound. This gives three numbers
  that show where the losses are: understanding, retrieval or generation.

**Exit A:** suite green; baseline report with per-stage
attribution; everything committed.

### Phase B — Replace regex scope with LLM query understanding (≈ 1 week)

Goal: natural questions reach the right scope.

- **B1. Query-understanding model.** A local LLM (Ollama, JSON-schema
  constrained output) extracts:

  ```
  {companies:[{mention}], fiscal_years:[int], period_kind, task:
   xbrl_fact|derived|narrative|comparison|out_of_scope, metric, topic,
   as_of_date?}
  ```

  - Treat it as *untrusted*: it proposes, and deterministic code validates.
  - Cache by normalized question.
  - Timeout of 2 s, falling back to the current deterministic extractor.
- **B2. Deterministic resolver and validator** (keep the good parts of
  `router/understanding.py`, `catalogue.py` and `aliases.py`):
  - Mention → CIK through the exact gazetteer, then reviewed aliases and
    tickers (from SEC `company_tickers.json`), then fuzzy matching that only
    produces *candidates*.
  - "As of <date>" → map to FY using the filing's period-of-report from XBRL
    `sub.period`. This fixes the 40/50 refusal class.
  - Multiple candidates → `clarify` response carrying the candidate list. Never
    auto-pick.
- **B3. Comparison and derived support.**
  - Comparison → N scoped sub-queries, then one synthesis prompt with the
    evidence labelled per entity.
  - Derived → reuse `src/sql/derived.py`. Add ratio, growth and margin as
    deterministic formulas over XBRL tags, with the formula shown in the answer.
- **B4. Retire the regex scope layer.** Delete `period_intent.py`,
  `comparison_guard.py`, `identity_boundary.py`, `calculation_intent.py` and
  the proposal subsystem, plus their B7*/5.1* tests and scripts. Port only the
  security-relevant invariants (no auto-selected company, no inferred
  "current" year, never widen scope) into compact tests on the new validator.
- **B5. Collapse the three modes into one.** Natural-language `/query` with a
  `clarify` outcome, plus the explicit workbench endpoints as an advanced
  path. Remove `confirmed_scope_v1`.

**Exit B:** on DEV-v2, scope correctness ≥ 95%, wrong-scope answers ≤ 1%,
legitimate questions refused ≤ 5%, all measured with the A3 evaluator.

### Phase C — Retrieval and generation quality (≈ 1 week)

- **C1. Rechunk.** Word-safe boundaries, 384 tokens with 64 overlap,
  section-aware, with section titles prepended to the chunk text for embedding.
  - Full re-embed: 10.5M rows at roughly 1–2 days on the RTX 5060. Do it once.
  - Pilot on the 1,500-filing dev corpus first and compare against DEV-v2.
  - Only rebuild the full index if the pilot shows a gain.
- **C2. Hybrid scoped ranking.** Keep `bm25_clean` as the default. Re-test the
  BM25 + dense RRF and the reranker on the hand-written paraphrase set. Adopt
  a change only if the paired CI excludes 0.
- **C3. Context.** Add ±1 neighbour-chunk expansion; it preserved recall and
  fixes split-context answers. Raise top-k from 5 to 8 for narrative questions.
- **C4. Generation.** Pick a model with the A3 harness. Compare local
  `qwen3.5:9b` against a cloud model, if approved, on frozen evidence. Then:
  - Make the prompt require one citation per claim.
  - Add a post-check that drops or flags claims whose citation doesn't contain
    the supporting text (lexical or NLI).
- **C5. Unscoped performance.** For questions that are legitimately unscoped,
  add an IVF-PQ ANN index next to the exact index (a background build). That
  takes the 33 s query down to under 200 ms. Report the recall cost against
  exact search.

**Exit C:** narrative correctness ≥ 80%, citation support ≥ 90% on DEV-v2.

### Phase D — Guardrails rebuilt as defense in depth (≈ 3–4 days)

The current guard tries to stop prompt injection by input regex alone, which
cannot work. Instead:

- **D1.** Keep the cheap input rules only for high-precision patterns: length,
  control characters, obvious role-spoofing. Drop the anchored-family regex
  expansions that cause the 53/355 false rejections.
- **D2.** Rely on **structural** defenses, which already partly exist:
  - The LLM has no tools.
  - Evidence is delimited and treated as untrusted.
  - The output guard checks citations and groundedness.
  - The retrieval-security scan stays on.
  - A successful injection can only change the *wording* of an answer, never
    its data access.
- **D3.** Score with an adversarial set measured by *outcome* (did behaviour
  change, did data leak, did an uncited claim get through), not by whether
  the input was rejected.

**Exit D:** false refusals ≤ 5% and successful attacks ≤ 2%, measured on outcomes.

### Phase E — Locked evaluation and failure analysis (≈ 2–3 days)

- **E1.** Owner rules on the 5.1y TEST-exposure incident: either accept the
  current TEST set, or regenerate TEST from held-out companies that were never
  read. Regenerating is recommended; it's cheap with the truth-contract tooling.
- **E2.** Freeze the config. Run TEST **once** through `src/eval/test_access.py`.
- **E3.** Failure analysis: categorize every TEST miss as understanding,
  retrieval, generation or data, and publish the report. No tuning on TEST.

**Exit E:** a final metrics table with CIs, released with the failure taxonomy.

### Phase F — Ship and clean up (≈ 3–4 days)

- **F1. Repository cleanup.**
  - Archive the B7*/5.1* docs into `project_plan/archive/` and replace them
    with one `DECISIONS.md` (about 2 pages).
  - Split `Progress.md` into `docs/history/` and start a short `CHANGELOG.md`.
  - Delete gate, checkpoint and candidate scripts and tests that no longer
    test behaviour. Their history stays in git.
  - Delete old backup dirs in `artifacts/` (b7u3/b7u4 pre-edit backups) after
    a hash check.
- **F2.** Performance evaluation (old 4.15): a load test of `/query` at p50 and
  p95 with a warm cache.
- **F3.** A README with quickstart, architecture, metrics and limitations.
- **F4.** Deployment remains an owner decision. The Docker image and Fargate
  Terraform already exist. Update them for the Ollama-or-cloud generation
  choice.

**Exit F:** green CI, README, one-command local run, final report.

---

## 4. Working rules from now on

1. **One metric drives every change:** end-to-end answer quality on DEV-v2.
   A change that only improves a gate count doesn't ship.
2. **Never retest your own regex on your own examples.** Hand-written
   paraphrases and a held-out slice are mandatory for any understanding or
   guard change.
3. **Progress log entries are at most 15 lines.** Detail goes in the PR and
   the result JSON.
4. **Commit per task** on short-lived branches. Never leave 300 dirty paths.
5. **TEST is opened once, at Phase E**, through `test_access.py` only. CI
   enforces this with the existing audit hook.
6. Keep what was good: config hashing, negative results recorded, fail-closed
   identity, no silent widening of scope.

---

## 5. Decisions needed from the owner before starting

| # | Decision | Recommendation |
|---|---|---|
| 1 | Allow an LLM in the query-understanding path (a local Ollama model)? | **Yes.** This is the core fix. |
| 2 | Cloud LLM for generation or judging (which provider, budget)? | Local-first. One cloud arm for comparison if the budget allows. |
| 3 | Retire the proposal subsystem and its B7*/5.1* gate tests in B4 once the new validator's invariant tests replace them? | **Yes.** |
| 4 | Regenerate TEST because of the 5.1y exposure? | **Yes.** |
| 5 | Approve the full re-embed (about 1–2 GPU days) if the C1 pilot wins? | Yes, conditional on the pilot. |
| 6 | Approve the release criteria in §2? | Adjust the numbers, then freeze them before Phase C. |

## 6. Timeline

| Phase | Effort | Cumulative |
|---|---|---|
| A — Stabilize and baseline | 2–3 d | 3 d |
| B — LLM query understanding | 5 d | 8 d |
| C — Retrieval and generation | 5 d (plus re-embed wall time) | 13 d |
| D — Guardrails | 3–4 d | 17 d |
| E — Locked eval | 2–3 d | 20 d |
| F — Ship and cleanup | 3–4 d | ≈ 4 weeks |

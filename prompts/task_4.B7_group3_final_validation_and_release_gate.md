# Task 4.B7 — Group 3 Final Validation and Release Gate

**Role:** You are Claude Code acting as a cautious production RAG validation engineer in the main Windows repository `C:\Om\Codes\RAG`.

**Objective:** Independently validate the integrated Group 3 routing stack delivered by Tasks 4.B1–4.B6, establish reproducible and honest evidence, and issue a *component-level* and *overall* GO / CONDITIONAL GO / NO-GO decision for **local integration readiness**. This is a **validation and release-review task, not a new implementation task**. Separate local readiness from public/cloud deployment readiness.

## 0. Ground truth and context to verify, not blindly trust

- Main branch latest checkpoint: `62e23fb` (Group 3 prompts), preceded by `b3aded3` (B2/B6 live integration) and `b79c744` (B1/B3–B5 offline work). Verify HEAD and ancestry rather than assuming.
- Current reported post-commit baseline: `scripts/dev.py doctor` PASS; portable **2,698 passed, 39 deselected**; `pytest -m "not generation_api"` **2,736 passed, 0 failed, 1 deselected**. Tests may change only if explicitly justified.
- Production dense corpus: **10,487,096** vector rows, Qwen3-Embedding-0.6B / 1024-d, 10-K-only, fiscal years **1993–2020**. Structured XBRL routing has separate coverage/semantics (reported 2016–2020 for relevant questions); do not conflate its temporal window with the dense corpus.
- Gate B filters `cik` and, only for explicit fiscal years, `fiscal_year`. Unknown, ambiguous, multi-company, multi-period, unsupported forms/years should fail closed using documented `scope_*` reasons. `ALLOW_UNSCOPED_DENSE_SEARCH` defaults false; true is an opt-in slow path and must **never** override ambiguity or comparison refusals.
- B6 fixed multi-CIK official-name collisions and added a precheck before structured XBRL and dense routing. R2 deterministic concept matching is reportedly wired to the structured route under `CONCEPT_MATCHING_R2` (default true); no ML promotion. Curated aliases remain **disabled**. These are claims to verify from actual code and API behavior.
- Offline B4 R2 DEV diagnostic: macro-F1 **0.9870**, 272 former `xbrl_fact→unanswerable` errors fixed; the strict G1 CI floor is **0.000** and the work is DEV-informed. This **does not imply** independent production generalization.
- B5 curated alias experiment: 31 approved aliases, but NOT independently adjudicated; still disabled. 53 ambiguous normalized names in source; older production gazetteer overwrote 41 cases. Verify B6 behavior rather than merely repeating those counts.
- Prior Gate B scoped endpoint smoke (fake provider): six miss samples (cold 723 ms, others 64–164 ms; all-six median 143 ms), cache hits 11–15 ms, refusals 7–8 ms; old unscoped scan ~33 seconds. All tiny/local samples; **not SLAs**.
- Protected SEC TEST budget: **0/3** consumed, must remain **0/3**. No paid provider calls, no AWS, no model downloads, no index rebuilds or frozen data writes.

## 1. Hard stop / safety boundaries

1. Inspect `git status --short`, `git log -5 --oneline --decorate`, worktree listing and Git diffs first. Stay in `C:\Om\Codes\RAG`, not `C:\Om\Codes\RAG-router`.
2. **Preserve** the user's modified `.env.example`, **69 tracked deletions** associated with prompt consolidation, nine unrelated untracked items (including `.archify/`, `CLEANUP_ANALYSIS.md`, stray image, architecture diagrams), and the old prunable RAG-router worktree. Never restore/delete/stage/move/touch any of them.
3. Do not stage, commit, push, rebase, cherry-pick, tag, create/remove Git worktrees, `git clean`, `git reset --hard`, or use blanket staging. No packaging/cloud deployment.
4. Treat the B1–B6 production implementation as **feature frozen**. Do not modify `src/`, `tests/`, existing configs, frozen eval assets or B1–B6 scripts to make results pass. If validation finds a defect, document it with a minimized reproducer and a proposed separate repair task; do not silently patch it. Test-harness bug? Report and request a separate bounded fix rather than altering shipping code in B7.
5. Permitted outputs only: a new `project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md`, a small aggregate-only `results/group3_final_validation.json`, optionally one **new** read-only `scripts/validate_group3_final.py` if existing tools cannot capture required probes reproducibly, and an append-only B7 entry in `Progress.md`. If any is inaccessible, leave intact and explain. Do not rewrite prior progress entries.
6. Use local cached resources and read-only DB/index access. Set all HF offline/local-only flags where models are used. Fake/stub generation provider only: avoid OpenRouter even when credentials happen to be set; do not emit secrets in logs/reports. Keep raw DEV/TEST question text and proprietary source chunks out of tracked results.
7. **Never open, enumerate question contents, or evaluate the protected TEST split.** DEV-only reproducibility checks are okay. Do not read or modify frozen SEC source data. No mass scans/new embedding builds. Before any real production-index smoke, confirm artifact path exists, open read-only, and impose a small bounded query count and timeout. If unsafe/unavailable, label the live smoke NOT RUN rather than substituting mock evidence.
8. If any check would cause surprise writes, expensive operations, network access, an ambiguous contract change, or a security regression, STOP that check; record blocker. No excuses to expand scope.

## 2. Preflight inventory and evidence chain

Read at least these actual sources (adapt paths only when code says otherwise):

- `project_plan/GROUP3_QUERY_UNDERSTANDING.md`, `GROUP3_LIVE_METADATA_ROUTING.md`, `GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md`, `GROUP3_DETERMINISTIC_CONCEPT_MATCHING.md`, `GROUP3_SAFE_COMPANY_ALIASES.md`, `GROUP3_PRODUCTION_ROUTING_INTEGRATION.md`.
- `src/api/{app,service,dependencies,scope,comparison_guard}.py`; `src/router/{rules,understanding,concepts,aliases,classifier,cascade}.py`; `src/generation/minimal.py`; `src/retrieval/production.py`; `src/config.py`.
- Related tests `test_api_metadata_routing.py`, `test_b6_routing_integration.py`, `test_concept_matching.py`, `test_company_aliases.py`, `test_query_understanding.py`, `test_api_dependencies.py`, `test_production_retriever.py`, and existing security, citation and cache tests.
- `results/group3_gate_b_live_metadata_smoke.json`, `group3_b6_live_smoke.json`, `group3_b6_integration_review.json`, `group3_concept_matching.json`, `group3_router_bakeoff.json` as available. Inspect source hashes, settings defaults and sample definitions.

Record current commit hashes, file revisions/config fingerprints, chosen test commands, installed Python/pytest and hardware, production-index identity and baseline evidence. Explain any deviation from reported state. Maintain a claim→test/evidence→observed outcome matrix; distinguish source inspection, mocked integration, real local API smoke, and prior historical reports.

## 3. Functional validation matrix (prefer direct API tests)

Use TestClient or a locally isolated FastAPI instance with **fake provider** and test doubles where appropriate. Where prior tests exist, re-run and inspect meaningful assertions instead of counting superficial passes. Build at most a small fixed set of **new, deterministic, hand-written probes** independent of earlier authored probes; label them *new developer-authored*, **not human-blind**. Never assert “independent human adjudication” without evidence.

**A. Structured XBRL / R2**
- Known registrant + explicit supported FY + *basic EPS*, *diluted EPS*, and *revenue from contracts with customers*: show R2 concept, correct tag, route, CIK and FY, structured lookup response/evidence provenance. Distinguish **concept detection** from **fact availability**; do not invent an XBRL value when coverage is absent.
- Qualifier ordering (“basic earnings per share”, “earnings per share, basic”, and analogous diluted), ASC 606 suffix/no suffix, punctuation/token boundaries.
- Ambiguities (“basic and diluted EPS”), generic “EPS”, “revenue”, “net sales”, “diluted net income per share” collision, wrong tag, missing/unsupported FY and absence of matching fact; no wrong-concept route. Verify what actually happens to unknown/ambiguous concepts (safe dense fallback *only if scope policy allows*, otherwise refusal), not simply assume one path.
- R2 setting off: exactly documented R0 compatibility, including when/where the config is read. No R1 and no ML module promoted.

**B. Company identity / comparisons (precheck must precede both routes)**
- Every exact registrant name used by the gazetteer that maps to 2+ CIKs resolves ambiguous **including both structured and dense routes**. Verify at least collision-fixture cases, and if cheap, exhaustive gazetteer membership across all known colliding names.
- Verified explicit CIK versus contradictory company; unknown/malformed CIK; overlapping corporate names; partial-word coincidences; no first/last-match/order dependence or silent narrowing.
- Explicit comparison cues (“compare”, “versus”, “vs.”, “between”, “difference between”, multi-entity lists), including one recognized name + one **unresolved** name (such as “Compare Microsoft and Apple”) must not return a valid scoped single-company answer. Also test false positives (ordinary single-company phrase containing an incidental comparison word) and document any over-rejection.
- Multiple companies, multiple FYs, FY ranges, calendar/filing years vs *explicit FY*; supported 10-K vs unsupported 10-Q/10-K/A/8-K/10-KT; out-of-range FY; company not resolved and opt-in unscoped behavior.
- Validate refusal HTTP/status/reason_code/route contract and ensure **zero retriever/provider calls** for refusals, no hidden unfiltered retry. Pay special attention to XBRL fast-path bypass risk.

**C. Dense and cache correctness**
- Under supported single-company + explicit FY, verify exact `retrieve(cik=..., fiscal_year=...)` and resulting **actual predicate**; for bare/filing/calendar year, verify company-only scope.
- On matching retrieval, verify every returned row agrees with CIK/FY filters, and its citation evidence ID maps faithfully to the returned document/chunk source. A valid predicate returning zero rows must **abstain**, never widen.
- Cache repeat behavior, filter-separated keys (different CIK/year), production/dev retriever identity, model/index versions, guards/provider still executing on cache hit, no caching of refusal under an answer key, no cross-tenant/cross-query scope leaks.
- Input guard before routing and refusal; context/output guards, injection probes, source/citation integrity, logging sanitization; status/health fields and unchanged `/query` response schema.

**D. Disabled paths**
- Verify no live import/wiring of `src.router.aliases`, `src.router.classifier`, `src.router.cascade` or SetFit/DeBERTa into `/query`. `/status` must truthfully show alias disabled; no aliases implicitly accepted because an experimental module exists.
- `ALLOW_UNSCOPED_DENSE_SEARCH` false by default and true behavior never bypassing collision/comparison refusal; `DENSE_RETRIEVER_MODE=dev` deliberate passthrough documented.

## 4. Real local integration smoke (optional but valuable if safe)

Inspect `scripts/smoke_b6_routing_integration.py` and `scripts/smoke_live_metadata_routing.py` and their historical JSON outputs before executing anything. Run a **bounded** local, read-only smoke with production Qwen embeddings and LanceDB only when every safety condition holds: offline cached model, existing correct index, no index modification, fake provider, modest request count (e.g. 3–6 scoped misses plus separate repeats), no unscoped ~33 s run, no cloud or paid API. Prefer existing audited scripts over building a new harness. Apply finite timeouts to avoid hung unscoped paths.

Record observed `POST /query` route/reason/status/filters, specific predicate and matching returned scope, citations, and timing breakdown: extraction, embedding, scoped retrieval, API total. Separate cold first request, warmed cache miss, cache hit, refusals, and structured XBRL. Use median/min/max for small N; **do not claim p95 or SLA** without meaningful samples. Clearly identify mock provider and notebook/laptop hardware effects. Include whether previous B6 smoke is being merely cited versus newly rerun. Do not assert speedups across non-equivalent populations.

## 5. Automated regression and reproducibility

From the project's `.venv` on main:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api" --tb=short
```

Run applicable targeted Gate B/B6/guard/citation/cache tests and any new validation probes. Use the repo's markers as authoritative; do not silently change selection semantics. Record exact pass/fail/skip/deselect counts, timestamps, environment and exit codes. If the historic Windows Application Control pandas DLL failure recurs, report separately as an environment blocker and do not claim full green. Note that `pytest -m "not generation_api"` is **not** the same as running protected TEST or paid generation APIs; confirm guardrails and marker meanings in code before running.

If tests cannot run because of local environment/resources, never fabricate numbers. Record NOT RUN and an explanation. Ensure scripts that write outputs do so only in the permitted result path, not under frozen data or unrelated user directories.

## 6. Independent evidence audit and red-team review

Verify B4's claimed accuracy/metrics against stored aggregate artifacts and, if safe and DEV-only, project scorer; inspect provenance and hashes. Do not suggest the CI crossing zero proves generalization. Explain the template-derived 107 groups, minority-class limits and absent intent labels. Reconfirm that NO-ML remains chosen and R1's unsafe label-variant defect remains excluded.

Threat-model at least:
- silent wrong-CIK selection, official-name collisions, nickname/alias hallucination, unresolved second company hidden by first;
- wrong fiscal-year interpretation, form-type confusion, lookalike numeric CIK, filing-year versus FY;
- wrong XBRL tag selection (basic/diluted and EPS vs net-income collision), fabricated financial value, unsupported year;
- prompt injection through user input or retrieved content; cache poisoning/separation; invalid citation and cross-company evidence;
- fallback surprises, especially scoped-zero-results or guard failures.

For each identified issue, give severity, reproducible conditions, whether it is proven/possible, user-facing effect, and release-gate impact. No quiet fixes during this task.

## 7. Release gates and decision policy

Use a matrix with **PASS / FAIL / NOT VERIFIED / NOT APPLICABLE** and **GO / CONDITIONAL GO / NO-GO** by feature. Explicit mandatory gates:

1. **Identity correctness:** 0 confirmed wrong CIK assignments in executed fixtures/smokes; all known exact-name collisions refuse; comparison guard disallows partial narrowing to one side. Any confirmed wrong-company answer => NO-GO.
2. **Concept correctness:** 0 demonstrated basic/diluted/revenue wrong-tag routes, including negative probes; all 3 positive families work where supported. Any wrong-tag structured answer => NO-GO for R2.
3. **Scope correctness:** no scoped-to-unscoped fallback; correct fiscal-year semantics; ambiguous/unsupported refusal before either route; 0 provider/retriever calls on refusal. Any leakage => NO-GO.
4. **Citation/evidence:** no confirmed cross-CIK/FY citation, fabricated fact or source-mismatched evidence; any confirmed issue => NO-GO.
5. **Security and regression:** no guard bypass or cache-scope contamination; targeted + portable + non-generation regressions pass, or explicitly block release if not independently verified.
6. **Deployment invariants:** aliases OFF, ML OFF, unscoped dense default OFF, protected TEST 0/3, paid calls 0, index rebuilds 0.
7. **Observability:** `/status` matches operational features and `CONCEPT_MATCHING_R2` toggle; no secrets in logs; response schema compatible.
8. **Reproducibility:** exact commands, artifact checksums/revisions, fixed sample lists and an honest discrepancy log.

Define outcomes distinctly:
- **GO (local integration):** every mandatory local gate demonstrated with adequate live-path or strong integration evidence, no critical open defects.
- **CONDITIONAL GO (local integration):** mandatory safety checks pass but stated limitations remain (e.g., small live smoke, unverified aliases excluded, unsupported comparisons handled by refusal); list conditions explicitly.
- **NO-GO:** any mandatory safety failure or critical path insufficiently verified.
- **Public/cloud production deployment:** default **NOT EVALUATED / NO CLAIM**, because this task does not test production infrastructure, real traffic, operational alerting, scale, identity/access control, or reliability SLOs. Do not convert a local GO into cloud readiness.

When ambiguous, choose the more conservative verdict and cite the evidence. Do not silently accept prior task claims in lieu of verification.

## 8. Required deliverables

1. `project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md` including executive verdict; inspected commit/config/index fingerprints; evidence matrix per route; exact commands; new vs historical smoke; representative actual observations; unresolved risks; component and overall decisions; explicit deferred work.
2. `results/group3_final_validation.json` aggregate-only, deterministic schema, with source commit, config/hash identifiers, test outcomes, release-gate matrix, summary latencies, open issues and safety counters. Keep question text, filing text, tokens, API keys, personal machine paths and raw prompts out of this tracked JSON. Distinguish `not_run` from `passed`.
3. Optional `scripts/validate_group3_final.py` only if essential and fully read-only, self-contained and offline; no writes other than output JSON above, no new installed dependencies.
4. An **append-only** B7 section in `Progress.md` documenting measured results, limitations and GO/NO-GO, preserving all past entries. If denied, leave untouched and include ready-to-paste text in report.
5. Final plain-English response: concise summary table of gates and verdict, exact test and smoke outcomes, new/modified files, blockers, preserved working-tree contents, TEST usage and Git status. No commits/pushes/tags.

## 9. Completion checklist

- [ ] Checked actual Git HEAD and preserved 69 deletions, `.env.example`, unrelated untracked files and old worktree.
- [ ] Read integrated code and historical reports; recorded source and config versions.
- [ ] Verified XBRL R2 positive/negative cases and toggle OFF.
- [ ] Verified all official-name collisions and comparison false-narrowing prevention on both routes.
- [ ] Verified Gate B filtering/refusal, scoped-zero abstention and no unscoped retry.
- [ ] Verified citation, cache, guards, status and response schema.
- [ ] Verified aliases/ML remain disabled and unscoped retrieval defaults OFF.
- [ ] Ran appropriately safe targeted and regression suites; disclosed failures/skips.
- [ ] Ran bounded real smoke if safe, else clearly marked NOT RUN.
- [ ] Preserved protected TEST 0/3; no paid/API/cloud/model downloads; no index writes.
- [ ] Emitted honest GO/CONDITIONAL GO/NO-GO **for local integration only**, separate cloud/deployment verdict.
- [ ] Wrote allowed report/results/Progress append only; kept Git stage empty.

**Stop after reporting B7 findings. Do not implement B8, promote curated aliases or ML, modify current routing, or perform deployment.**

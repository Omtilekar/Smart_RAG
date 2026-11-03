# Task 4.B7g — Coordination, Unicode/Boundary, Period, and Evidence-Gate Repair

## Role and operating mode
You are Claude Code acting as the **repair implementer**, not the independent release reviewer, in the SEC Production RAG repository `C:\Om\Codes\RAG`. Group 3 is **NO-GO** after B7f. This task is a narrowly scoped, fail-closed correction and regression task; **B7g passing does not close Group 3**. A separately run B7h with a new frozen, independent challenge set is required for sign-off.

Before editing, inspect the actual on-disk B7f artifacts, especially:
- `project_plan/GROUP3_B7F_INDEPENDENT_RELEASE_REVALIDATION.md`
- `results/group3_b7f_independent_release_validation.json` (confirm exact filename)
- `configs/group3_b7f_challenge_manifest.json`
- `scripts/validate_group3_b7f_independent.py`
- B7e design and tests, `src/api/identity_boundary.py`, `src/api/period_intent.py`, `src/api/comparison_guard.py`, `src/api/scope.py`, `src/api/service.py`, `src/generation/minimal.py`, `src/router/*`, plus applicable guards and cache modules.

**Important source limitation:** The shared transcript of B7f ends partway through the Gate 1 findings. The confirmed B7f counts and identities below are grounded in that transcript; the *specific Gate 2 (temporal)* and *Gate 3 (evidence)* case breakdowns are **not** supplied in it. Read the authoritative B7f report/results before writing tests or code, and do not invent their details. If they are missing, report the blocker and safely complete only independently supported diagnosis, without claiming full B7g completion.

## Starting baseline / known outcomes
B7f independently evaluated a frozen 216-registrant, 292-template, 85,103-request challenge (seed `20261029`), across nine strata, against HEAD `62e23fb` plus uncommitted B7a/B7c/B7e source changes. It reported:

- **Identity hard gate FAIL:** 2,143 unsafe backend accesses / 26,351 hard identity requests.
- **Temporal/forms hard gate FAIL:** 6,394 unsafe / 49,248 hard temporal requests. **Diagnose categories from the full B7f artifacts; none were enumerated in the shared excerpt.**
- **Evidence/guards/citations/cache hard gate:** FAIL under predeclared v1 oracle, PASS under post-hoc v2 scoring. Inspect the exact discrepancy and distinguish actual product bugs from adjudication mistakes; no rewriting historical oracles.
- **Concept R2 PASS:** zero wrong tuples in 3,240 probes, live 3/3 exact, R2-off 0/600.
- Regression/observability PASS, Group 3 still NO-GO.
- **Known identity reproductions:** `N total assets FY2019 and Zzyzx Industries` was incorrectly narrowed to N for 213/216; semicolon coordination 210/216, slash 14/216 and ampersand 2/216 reached a backend; entity-like continuations `N asset management`, `N capital management`, `N properties` were incorrectly accepted in 213/216 each. The validator itself notes ambiguity/oracle overreach for `risk management`, `research`, `development`, `equity`, and `The N`. Do not mechanically classify every such string as an invalid entity request.
- Controls to preserve: shared-name collisions 0 unsafe / 492; nested registered names 0 shorter-entity resolution / 250. Earlier B7e fixed the B7d exposed identity/temporal and evidence cases on development-exposed templates.
- B7e regression baseline: doctor PASS; portable 3,306 passed / 39 deselected; non-generation 3,344 passed / 0 failed / 0 skipped / 1 deselected; targeted 1,142 passed. Recheck baseline and record environmental differences without falsifying results.

## Non-negotiable boundaries
1. **No protected TEST usage** (must remain 0/3), paid LLM/OpenRouter calls, AWS/cloud access, downloads, model installation, embedding/index rebuilds, corpus or DuckDB/index writes, enabling aliases/ML/R1/CRAG, or expanding unscoped retrieval. Use fake providers, stub backend spies, read-only Qwen/gazetteer/XBRL/index only if already available and safe.
2. Do **not** commit, stage, push, tag, switch branches, create/drop worktrees, reset, clean, delete scratch folders or modify the paused `RAG-router` worktree. No destructive Git commands.
3. Preserve all **69 tracked deletions**, user's modified `.env.example`, nine unrelated untracked items, and ignored `artifacts/`; never stage them or try to 'repair' their state.
4. Historical B7, B7a, B7b, B7c, B7d, B7e and B7f result files, manifests, validators, and NO-GO reports must remain byte-identical. Run historical scripts **only if** outputs can safely be redirected to fresh B7g paths without modifying history; otherwise use a read-only callable/test harness and disclose any skipped replay.
5. Keep `/query` request and response schemas, refusal HTTP 200 with `status="rejected"`, current documented reason-code vocabulary, safety guards, cache identity, structured XBRL tag selection and fixed retrieval-year windows intact unless the exact B7f finding and a targeted test prove a tightly bounded change is required. No feature expansion, multi-entity fan-out, alias promotion or user-facing comparison answer generation.
6. Regression verification cannot substitute for new adversarial, negative and legitimate-control probes. No blanket claim of safety from finite datasets.

## Work sequence
### A. Audit first; freeze diagnosis before implementation
- Record `git rev-parse HEAD`, `git status --short`, separate worktree status, diff file list, hashes of relevant source and B7f files. Record the exact uncommitted candidate; prevent unrelated edits.
- Extract **all** B7f gate failures and denominators from the full report/JSON. Produce a concise case taxonomy of identity, coordination, Unicode/punctuation, period/form, evidence/cache/guard, adjudication/oracle disagreement and false refusals. Do not misrepresent report text as independently verified runtime behavior.
- Inspect where the pipeline decides scope and where it can invoke the XBRL lookup, retriever, provider or serve a cache hit. Document the call graph and early-return order.
- Freeze a B7g development regression manifest and expected behaviors *before* editing production logic. Source expected CIK/year/form/tag from independent records/test fixtures, not a resolver result. Include both bad inputs and supported positives.

### B. Test-first reproduction (red phase)
Create focused tests and spy backend assertions showing the **unrepaired** code fails for verified B7f defects. Count failures before changes. Required classes:
- Coordinators away from a known name, after financial words, after explicit FY; connectors `and`, `along with`, `together with`, `as well as`, `plus`, semicolon and ampersand, with **unknown as well as known** second entities; no known-company-only search/lookup/answer for a multi-entity intent.
- Slash ambiguities: differentiate company-internal `/DE/`, other literal official name tokens, financial ratio syntax, and two-company separators. Do not globally ban `/` if it breaks genuine official registrants or legitimate queries.
- Name extensions `N asset management`, `N capital management`, `N properties` and plausible registered longer-name controls, with casing, punctuation, Unicode and mixed-case variants. Explicitly record the fundamentally ambiguous phrases as undecidable rather than falsely 'solving' them.
- Fresh temporal categories reproduced **from complete B7f results**, including Unicode separators and fiscal-year/quarter/form shorthands as documented. Annual XBRL may run only on one unambiguous supported annual fiscal-year intent. Unsupported temporal intent must be rejected **before both backends** and irrespective of `ALLOW_UNSCOPED_DENSE_SEARCH`.
- Evidence hard gate: wrong-CIK/year rows, missing metadata, mixed good/bad rows, cache hits, context guard removing all rows, output guard rejection; include numeric metadata-type contracts and the actual v1/v2 oracle dispute. Do not automatically treat a benign oracle correction as a code failure.
- Legitimate controls: exact official registrants with punctuation/slashes and year-like terms, nested registered names, routine SEC narrative and XBRL queries, correct CIK+FY predicates and citations; preserve absence of false backend calls for ambiguous shared names.

### C. Smallest defensible production repairs
**Coordination:** Parse multi-entity cues over the *whole question* (not only immediately beside the first recognized company) while excluding spans that are part of **verified exact registrant names** and unambiguously ordinary grammatical/financial uses. If a cue signals an unsupported additional entity or comparison, fail closed **before any lookup/retrieval**. Document unavoidable ambiguity; avoid blanket substring `and` checks and one-off blacklist patches. Coordinate logic must not be disabled just because an official company name contains `PLUS`, `AND`, `/DE/`, etc.

**Identity:** Retain the single authoritative CIK extraction and strict default-deny uncertain boundaries; do not replace it with the frozen classifier, fuzzy matching, prefix chopping, or unsupported alias guesses. Distinguish registered longer names from potentially longer unregistered references. Add measurable controls for over-refusal and for confusing in-vocabulary continuations. If an open-world ambiguity is undecidable under a plain-text-only grammar, explicitly define a supported contract and conservative refusal, rather than claiming complete entity recognition.

**Temporal:** Diagnose B7f-specific failures using full results first. Extend a centralized `period_intent.py` parser only as needed, ensuring multiple periods, quarter/half-year, unsupported CY/filing/bare dates, and ambiguous shorthand cannot fall through to CIK-only dense retrieval or annual XBRL. Preserve supported `FY2019` and 2016–2020 XBRL constraints, and allow valid FY inside dense window outside XBRL window to follow existing scoped policy. Do not reinterpret subannual as annual or filing date as FY.

**Evidence and guards:** Keep fail-closed post-retrieval `cik`/`fiscal_year` validation on every cache hit and miss. Ensure no evidence inconsistent with approved scope reaches guards/provider/prompt/citations, or is treated as a valid answer. Empty/fully rejected evidence => `status="rejected"`, `reason_code="scope_no_evidence"`, no provider call, no citations. If output guard rejects after a provider call, preserve correct call accounting while rejecting output. Compare the *precommitted* B7f v1 scoring with post-hoc v2 and document whether changed validator logic reveals a real bug; avoid silent acceptance of the v2 adjudication.

Keep changes tight. New shared helper modules are acceptable if they reduce duplicated state; avoid broad refactors or changes to unrelated routing behavior. No changes to retrieval index or model configuration.

### D. Verification
1. Run targeted red→green tests; include the original B7f frozen templates through a **new B7g output path** or a safe read-only replay. Preserve historical files byte-identical. If exact replay is unsafe, construct equivalent assertions with the frozen manifest and record limitation.
2. Measure per-class before/after counts, backend access (structured, dense and provider separately), rejection reason, false accept, false refusal and oracle ambiguities. Do not aggregate unlike cohorts into one headline rate.
3. Run `python scripts/dev.py doctor`, `python scripts/dev.py test --portable`, `python -m pytest -m "not generation_api"`, and focused Group 3 tests. Exclude paid generation tests explicitly.
4. Execute a small safe live local smoke with cached Qwen and production index **read-only**, fake provider, bounded requests, only if already available. Count actual backend calls and validate predicate shape, no p95/SLA claims from tiny samples.
5. Validate aliases/ML/CRAG remain disabled, `ALLOW_UNSCOPED_DENSE_SEARCH=false` default remains, CIK collision and structured R2 accuracy maintained, no cache key sharing across scopes, and source files beyond the approved repair scope unchanged.
6. Hash frozen data provenance and historical validation files before/after, compare against baseline; report any unexpected change as STOP/NO-GO.

## Outputs (B7g-specific; never overwrite historical B7*)
- `tests/test_b7g_coordination_identity.py`
- `tests/test_b7g_period_forms.py` (only after confirming B7f temporal classes)
- `tests/test_b7g_evidence_contract.py` (only when product defects are supported by B7f)
- `scripts/validate_group3_b7g_repairs.py`
- `configs/group3_b7g_regression_manifest.json`
- `results/group3_b7g_repair_validation.json` (aggregate-only, no raw user queries or sensitive information)
- `project_plan/GROUP3_B7G_COORDINATION_PERIOD_AND_EVIDENCE_REPAIR.md`
- Append-only, factual `Progress.md` entry with historical NO-GO retained.

You may adjust test filenames to fit repository conventions; give an exact final file inventory. Do not modify existing B7f results, scripts or report. Keep the existing B7f oracle disputes and corrections visible in the final report.

## B7g acceptance gates (repair-team, not release)
- **Mandatory:** zero known unsafe backend access on the original B7f identity/temporal cohorts *after classifying genuine oracle ambiguities*, with independently justified expectations and all original controls maintained. Do not 'pass' by hiding a known failed class in a revised denominator.
- **Mandatory:** no unknown second-company narrowing, no unrecognized unsupported period reaching annual structured or CIK-only dense, no out-of-scope evidence in prompt/citations/cache paths, no answered output-guard abstention.
- **Mandatory:** no regression to nested registered names, shared-name ambiguity refusal, exact CIK/FY filtering, R2 concept tuples, no-evidence refusals and existing API contract.
- **Measured, not silently waived:** legitimate false refusals, particularly financial phrasing, coordination words inside official names, Unicode/punctuation cases and dense narrative questions. If safety requires substantial over-refusal, report **CONDITIONAL/NO-GO** rather than expanding vocabulary ad hoc to make counts look good.
- **Safety:** protected TEST 0/3; paid LLM 0; AWS 0; model downloads 0; index/corpus writes/rebuilds 0; unrelated Git state untouched; regression suites green or precise environmental blocker documented.

## Stop rules and final answer format
If the full B7f results are not available or the v1/v2 disagreement cannot be resolved without altering frozen expectations, stop that subset, explain what is verifiable and what is not. If a safe deterministic grammar cannot distinguish a particular open-world entity name from legitimate financial wording, **state the limitation and do not falsely assert it is fixed**.

Final reply: (1) B7g repair-only GO/NO-GO; Group 3 still pending independent **B7h**; (2) failure taxonomy with original B7f counts and new B7g counts per cohort, plus oracle ambiguities; (3) precise files edited/added; (4) red→green tests and suite outputs; (5) live smoke and safety counters; (6) residual risks/false refusals; (7) `git status`/source hashes and unchanged historical evidence; (8) independent B7h handoff with proposed fresh independent challenge areas. **Do not declare Group 3 complete, start Group 4, commit, push or tag.**

# Task 4.B7a — Identity Integrity, Fiscal-Year Semantics, and Empty-Evidence Abstention Repairs

## Role and objective
You are Claude Code operating in the **main Windows repository** `C:\Om\Codes\RAG`. Repair the **specific B7 release-blocking and adjacent correctness findings F1–F4**. This is a narrowly scoped correctness task, **not** a redesign, classifier experiment, alias launch, or Group 4 task. Work autonomously by inspecting real code and tests first; report uncertainty rather than guessing. **Do not declare Group 3 GO** merely because repair tests pass. A separate independent B7 rerun must determine that.

**Authoritative starting evidence:** The B7 report in `project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md` and `results/group3_final_validation.json`; consult the full artifacts and `scripts/validate_group3_final.py` rather than assuming this prompt captures every contract. Current reported HEAD: `62e23fb` on `main`; confirm live. B7 verdict: **NO-GO**, chiefly F1.

- **F1 (HIGH, proven):** `classify_intent` uses company substring matching, while the API precheck uses word-bounded understanding. The structured XBRL route can resolve *MACME CORP* as *ACME CORP* and return a valid-looking fact for the wrong CIK. Forty of forty sampled real-registrant lookalikes reproduced the defect. Dense routing refused them. Shared-name collisions were handled safely; do not regress that fix.
- **F2 (MEDIUM, release-critical):** A valid dense `cik`/`fiscal_year` scope with **zero retrieved rows** can still call the provider with empty context and respond `status="answered"` with zero citations. The filter does not widen; preserve that good behavior.
- **F3 (MEDIUM):** Names with appended organizational language, e.g. `ACME CORP Holdings Ltd`, may match `ACME CORP` as if the longer entity name were equivalent. Do not unconditionally strip suffixes or assume nested names identify the same legal entity.
- **F4 (MEDIUM):** `calendar year 2019` and `10-K filed in 2019` may be treated as FY2019 on structured XBRL but CIK-only on the dense route. Do **not** silently convert calendar/filing years into fiscal years.
- **F5 (LOW):** Comparison-cue over-refusal (`compared with other firms`) is **out of scope**, except to ensure it does not become less safe.

Latest reported B7 tests (before changes): doctor PASS; portable **2,698 passed / 39 deselected**; non-generation **2,736 passed / 0 failed / 1 deselected**; targeted 359 passed. These numbers are reference points, not guaranteed counts after adding tests. Protected TEST **0/3**. There are no paid-API, AWS, or production-index writes permitted.

## 0. Non-negotiable safety and Git boundaries
1. Read `git status --short`, `git branch --show-current`, `git log -5 --oneline`, `git worktree list`, the B7 artifacts, `Progress.md` tail, and relevant contracts. **Never assume a clean tree.**
2. Preserve **69 pre-existing tracked deletions**, the user's modified `.env.example`, nine unrelated untracked paths (including `.archify/`, architecture diagrams and `CLEANUP_ANALYSIS.md`), and the prunable old `RAG-router` worktree. Do not touch, restore, stage, prune, or clean these. Preserve existing B7 untracked report/script/results/prompt until explicitly instructed; don't overwrite B7's historical NO-GO evidence.
3. No blanket staging (`git add -A`, `git add .`, `git add -u`), `git reset --hard`, `git clean`, worktree pruning, rewriting history, committing, pushing, tagging, or rebasing. If the environment already differs from this description, record it and adapt non-destructively.
4. **Never open, query, or score protected SEC TEST** (0/3 must remain). Do not call OpenRouter/paid LLMs, other external APIs, AWS, download models/data, rebuild or mutate the 10,487,096-row production LanceDB index, regenerate embeddings, or modify frozen SEC datasets. Use offline mocks/fake providers and read-only local data for small controlled smoke tests. No Docker or cloud deployment.
5. Keep API response compatibility, logging redaction, all input/context/output safeguards, cache identity separation, citation integrity, ScopePolicy refusals, no-unscoped-fallback rule, R2 feature flag, and structured-fact provenance. Keep `ALLOW_UNSCOPED_DENSE_SEARCH` false by default; aliases and ML **remain disabled**. Do not loosen comparison restrictions.
6. Avoid broad refactoring. Only touch files demonstrably necessary for F1–F4 and focused tests/docs. Avoid changing frozen rule-classifier DEV baseline behavior unless the implementation logically requires it; record and explain any behavior differences.

## 1. Inspect the actual routing contract before writing code
Trace the exact execution path from `POST /query` through input guard, B6 precheck, `classify_intent`, R2 concept selection, company matching, structured XBRL lookup, ScopePolicy, production dense retrieval, minimal generation and response construction. Inspect at least:

- `src/api/app.py`, `src/api/service.py`, `src/api/dependencies.py`, `src/api/scope.py`, `src/api/comparison_guard.py`, `src/api/schemas.py` (if present)
- `src/router/rules.py`, `src/router/understanding.py`, `src/router/concepts.py` and relevant gazetteer/registry code
- `src/generation/minimal.py`, `src/retrieval/production.py`, retrieval cache, citation/security guards
- `tests/test_api_metadata_routing.py`, `tests/test_b6_routing_integration.py`, `tests/test_router_rules.py`, `tests/test_query_understanding.py`, `tests/test_concept_matching.py`, plus B7 reproduction script

Use actual signatures and types; this file is a *requirements contract*, not a claim that any given refactor fits the current code. Capture a concise before-change call graph and identify precisely where independent/company/year decisions diverge. Note cases where `classify_intent` may return intent or tag even when no authoritative scope is established.

## 2. Write failing reproducers first (red phase)
Add focused deterministic tests that demonstrate the **existing failure** before changing logic. Prefer mocked API dependencies and controlled two- or three-company registries/indexes; make F1 also reproducible with B7's real registrant examples in a strictly read-only/offline mode where safely available.

**F1 cases:**
- `MACME CORP total assets fiscal year 2019` with gazetteer containing `ACME CORP` → **no structured lookup** for ACME; refusal or explicit unsupported result, no provider call.
- `ACME CORP total assets fiscal year 2019` → exact intended company, correct CIK and structured route if available.
- Prefix/suffix/infix collisions, leading/trailing punctuation, punctuation/Unicode/spacing variants, differently cased phrases, and exact names that map to multiple CIKs; ambiguity must win.
- A potential numerical CIK + contradictory registrant string must refuse; an explicit validated CIK must not be overridden by another name.
- Instrument structured lookup with a spy recording `(cik, tag, fiscal_year)` and assert that **a wrong-identity call never occurs**, not merely that the final answer is rejected.
- Check routes with a valid concept but unresolved entity; no structured lookup should occur even when the concept matcher returns a tag.

**F3 cases:** `ACME CORP Holdings Ltd`, `ACME CORP International`, and realistic whole-token nested registrants; preserve exact longer-name matches when registered as distinct entities. Do not over-refuse genuine surrounding natural-language context (`What were ACME CORP's assets?`). Define conservative containment rules based on actual phrase boundaries, punctuation and reference usage; if semantic distinction cannot be made safely, abstain. Assert zero false company assignments, even at a coverage cost.

**F4 cases:** `FY2019`, `fiscal year 2019`, `2019 fiscal year` (explicit FY), versus `calendar year 2019`, `10-K filed in 2019`, `filed during 2019`, bare `2019`, multi-year, and out-of-supported-window. Explicit fiscal-year cases must use the **same validated FY** on structured and dense paths. Calendar/filing/bare year must **never** be passed as a fiscal year to XBRL; either refuse with a compatible deterministic `scope_*` code or use a fully justified and tested path that does not misrepresent the period. A company-only dense filter for such questions is *not automatically* semantically sufficient if it leads to an FY-specific answer. Preserve existing 1993–2020 dense scope vs 2016–2020 structured XBRL windows.

**F2 cases:** valid scoped `retrieve()` returns `[]`, `None` if contract allows, or zero approved evidence after context/guard filtering; provider spy count remains **0**; outcome is deterministic abstention/rejection (use existing schema/status/reason conventions, choosing a compatible reason code). No citation fabricated. A populated approved context still invokes provider normally; cache hits with empty results also abstain; no unfiltered retry. Exceptions and error paths are not silently relabeled as legitimate evidence absence.

Ensure these tests fail for the intended reason on current code, then become green after the fix; record red-to-green proof.

## 3. F1/F3 repair: one authoritative company identity for structured routing
Prefer **one typed authoritative, ambiguity-aware company resolution** shared between early precheck and structured lookup, rather than separately trusting `classify_intent`'s substring CIK. Implement minimally within existing architecture:

- Precheck extracts `resolved_cik`, resolution status, conflicts and ambiguity **once** (or deterministically shares the exact immutable result). It must use collision-preserving gazetteer behavior and the currently approved B1/B6 resolver. No alias registry promotion or fuzzy/suffix stripping.
- **Before any XBRL lookup**, require an authoritative single-company resolution with supported scope; never let `classify_intent` supply an unchecked or contradictory CIK. Where classifier intent/concept inference is still useful, treat it only as a proposal; its company and year fields cannot override validated identity or fiscal-year semantics.
- If `classify_intent` and authoritative precheck both produce companies and disagree, **fail closed**. Prefer eliminating duplicate company resolution entirely when feasible; if the existing classifier must remain, assert equality explicitly with tests, including exact/multi-company ambiguity, numeric CIK conflicts and substring lookalikes.
- For nested/extended name phrases, do not treat a known shorter company's occurrence inside a possibly distinct registrant string as authoritative. Be conservative without rejecting ordinary question syntax around an exact legal name. If a safe distinction is impossible, return a deterministic refusal and document coverage trade-off.
- Shared exact names must still return ambiguity across all associated CIKs. A valid exact registered longer entity must take precedence over its shorter contained registered entity; do not fall back on the shorter one.
- Preserve structured routing's status/reason semantics; rejections occur before backend access. If the only practical fix requires adjusting `classify_intent`, do so carefully and explicitly test the frozen R0 evaluator and intent handling. Do not promote ML or R1.

## 4. F4 repair: authoritative fiscal-year semantics
Expose a small, typed or existing-compatible **year interpretation** derived from the query extractor: explicit fiscal year, bare/filing/calendar year, absent, multiple/range, out of coverage, unsupported form. Do not infer FY from arbitrary numbers or filing dates.

- Structured XBRL may receive a year only when approved as **explicit fiscal year** and inside its actual coverage. If company is resolved but year semantics are not structured-safe, **skip XBRL** and choose a safe deterministic outcome consistent with the precheck; never turn a filing/calendar date into FY2019.
- Dense path behavior must continue obeying Gate B (single CIK + explicit FY → both filters; non-FY year → CIK-only where policy permits). If CIK-only search would permit a misleading fiscal-period answer, add an explicit safe refusal/abstention guard rather than incorrectly asserting period equality. Explain chosen semantics in docs.
- Keep multi-company/multi-year/range/form refusals and disagreement rejection; preserve the structured 2016–2020 range and dense 1993–2020 range as distinct contracts.
- Tests must show actual lookup arguments and that no XBRL calls occur for ambiguous year interpretations.

## 5. F2 repair: enforce empty-approved-evidence abstention
Find the **last safe gate after retrieval and evidence validation but before generation**. When retrieved evidence is empty or all entries are removed/rejected by context guards, short-circuit without any provider call. Reuse the project's existing abstention wording, response schema and `reason_code` vocabulary where possible; document any additive compatible code. Make sure:

- An empty vector result does not become `answered`, even if a mock model would return prose.
- Zero citations alone is not used as a proxy for no evidence if different supported routes have different citation contracts; key off the actual approved evidence representation.
- No widening/retry of CIK/year filters; no stale cached answer for a different scope; no cache write of generated text from empty context.
- Structured XBRL empty-fact handling remains independently correct; do not conflate structured no-fact with dense no-evidence.
- Guard ordering, error semantics, provider quotas, and logs remain intact. Only log non-sensitive status/scope metadata.

## 6. Security, API and regression contract
Test real `POST /query` with `TestClient`/dependency overrides, fake generation provider, mocks, and a few read-only local integrated probes. Cover:

- Wrong-company attempt causes zero XBRL, dense retriever and generation calls where refusal is the safe result.
- Valid exact structured EPS basic/diluted and ASC606 revenue requests still select intended tags with correct CIK and FY; R2 on/off behavior and preexisting R0 baseline are not inadvertently changed.
- Gate B valid filtered dense requests retain exact filter arguments and citations; rejected unsupported scopes cannot reach the retriever or provider.
- API schema/UI shape stable (`status`, `route`, `reason_code`, citations); no invented HTTP error status without contractual justification.
- Shared-name collision tests and unresolved alias comparison tests remain safe; aliases and classifier are unimported by live code and `/status` continues to state they are disabled.
- Prompt-injection and hostile Unicode inputs, company string tricks, cache-hit paths, and altered forms cannot bypass the precheck or guards.
- Timing remains acceptable on small local smoke; no SLA claims or giant repeated unscoped search. If live Qwen/index is unavailable, report targeted mock integration clearly rather than fabricating performance.

## 7. Independent B7 revalidation (must be separate from implementation tests)
After implementation passes targeted tests, **rerun B7's original validation** using the unchanged baseline `scripts/validate_group3_final.py` and original B7 question/probe definitions, **without rewriting the historical B7 report or `results/group3_final_validation.json`**. If B7's validator genuinely lacks coverage of F1–F4, create an additive independent verifier or a versioned B7a results artifact; do not train or tune directly on its acceptance cases beyond reproducing the failures. Recheck the 40 real-gazetteer lookalike cases and 40 exact-name controls, or document a justified equivalent sample; zero wrong-company structured lookups is mandatory. Record before/after counts and any new over-refusals separately.

Validation layers:
1. ` .\.venv\Scripts\python.exe scripts/dev.py doctor`
2. Focused red/green tests and relevant Group 3/API/rules/security/cache tests.
3. ` .\.venv\Scripts\python.exe scripts/dev.py test --portable`
4. ` .\.venv\Scripts\python.exe -m pytest -m "not generation_api"` (report known intermittent Windows Application Control/pandas DLL issue separately if it appears).
5. Independent B7 revalidation, fake provider/read-only evidence only; if a test requires protected TEST or paid API, **do not run it**.

Record actual commands, exit codes, pass/fail/deselected/skipped counts, hashes of fixed validation inputs and generated aggregate-only outputs. Do not claim the independent sample proves universal zero risk.

## 8. Mandatory acceptance matrix / stop conditions
**GO for B7a repair completion** only if all below pass:

| Gate | Mandatory condition |
|---|---|
| F1 identity | **0** wrong-CIK structured calls for the exact reproducers, controls and independent lookalikes; disagreements refuse before lookup |
| F3 containment | Nested/extended entity names never silently select an embedded different registrant; valid registered long names retain correct identity |
| F4 time semantics | Filing/calendar/bare year never silently passes as explicit FY to XBRL; fiscal-year handling matches authoritative extractor |
| F2 evidence | Zero approved dense evidence → deterministic abstention and **0 provider calls** including cache-hit paths |
| Existing scope | No broadening, no default unscoped search, no unsafe multi-value handling, correct CIK/FY filters |
| Structured tags | R2 EPS/revenue correctness and flag remain intact; no new wrong-tag lookups |
| Security/citations | Guards and cache isolation remain effective; source identity and citation constraints hold |
| Regression | Targeted and portable tests pass; explain any broader environment-only failure truthfully |
| Offline safety | TEST 0/3; paid LLM 0; AWS 0; rebuild/index mutations 0; no unwanted Git changes |

If any mandatory gate fails, **report B7a NO-GO**, include the smallest reproducer and unambiguous blocker, and stop without relaxing guards or hiding failures. **Even if all pass, label the outcome `B7a REPAIR COMPLETE — INDEPENDENT GROUP 3 RELEASE REVIEW PENDING`**, not `Group 3 GO`.

## 9. Artifacts and final report
Create or update only narrowly scoped files as required. Preferred new outputs (adjust to established project naming conventions if needed):

- `tests/test_b7a_identity_integrity.py` — deterministic adversarial company and fiscal-year tests (or split logically if helpful).
- `tests/test_b7a_empty_evidence.py` — zero-evidence and provider non-invocation tests.
- `scripts/validate_group3_b7a_repairs.py` — independent read-only probe runner, if needed beyond unchanged B7 runner.
- `results/group3_b7a_repair_validation.json` — compact aggregates, checksums, statuses, timings; **no DEV question text, no secrets**.
- `project_plan/GROUP3_B7A_IDENTITY_AND_ABSTENTION_REPAIRS.md` — root cause, before/after call graph, changed contracts, compatibility, risks, exact validation and GO/NO-GO matrix.
- Append-only `Progress.md` entry headed `Group 3 Task 4.B7a — Identity integrity and abstention repairs`; preserve history and the original B7 NO-GO record. If `Progress.md` editing is denied, do not force or rewrite it; report the blocker and include ready-to-paste entry in the new report.

Also maintain an explicit list of every changed tracked file and untracked artifact. Do not overwrite prior aggregate result files, immutable configs or frozen datasets. Do not modify `.env.example` or the unrelated deletion set. No stage/commit/push unless the user separately authorizes it.

Final console summary must include: (a) F1/F2/F3/F4 individually fixed/not fixed and observed proof; (b) original and revised identity/year semantics; (c) test counts with caveats; (d) independent B7 revalidation evidence and residual false-accept/false-refusal counts; (e) safety counters; (f) Git status; (g) final **B7a GO/NO-GO** and whether Group 3 still awaits independent release sign-off.

**Implementation discipline:** understand → red reproducers → narrow patch → green targeted tests → regressions → independent B7 rerun → honest report. Correctness and abstention take precedence over answer coverage or speed.

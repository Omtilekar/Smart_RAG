# Task 4.B7k — Strict Form Validation and Proposal Quality (Repair Only)

## Assignment

Work in `C:\Om\Codes\RAG` on the existing **opt-in `confirmed_scope_v1` Group 3 candidate**. This is a **narrow implementation/repair task**, not a new architectural exploration and **not** release authorization. Fix the one confirmed B7j hard-safety violation, then make bounded improvements to task-proposal quality without weakening the explicit-confirmation boundary. Preserve the existing legacy behavior as the default, historical validation evidence, and all unrelated user work.

**Do not stop at a plan.** Inspect the actual code, reproduce the defect, implement the smallest sound fix, add meaningful red-to-green tests, run permitted checks, and produce an auditable repair-team report. Do not claim independent validation: a separate B7l gate must be run by a reviewer who did not implement the repair.

## Why B7k exists: B7j findings (historical, not reverified here)

B7j returned **NO-GO** for local integration. All six gates except one request-strictness witness were otherwise sound on its tested cases. Its challenge was from the B7i implementation lineage, **not an independently qualified sign-off**.

| B7j observation | Result | How B7k should use it |
|---|---:|---|
| Hard Gate 3 malformed/unconfirmed execution | **1 / 66 unsupported typed tasks reached backend** | **P0 blocker:** witness `C-unsupported_typed-0020`; omitted or explicit `null` `form` silently defaulted to `10-K` and executed |
| Wrong identity/period/form/tuple among valid executed tasks | 0 observed | Preserve, do not assume universal correctness |
| Confirmed narrative false refusals | **0 / 494** (334 explicit FY + 160 any-year) | Preserve scoped workflow; synthetic evidence/fake provider, not answer quality |
| Confirmed XBRL false refusals | **0 / 320** found-fact tasks | Preserve exact tuples; 45/45 missing facts abstained without dense fallback |
| Original one-shot supported questions answered | **0 / 185** | Design trade-off remains; do **not** rebrand as success |
| Supported originals misflagged as unsupported at prepare | **53 / 185** | **P1:** diagnostic/proposal usability improvement, not authorization |
| Fiscal-year-end proposals | **28 / 40** false period flags; year proposed on **10 / 40** | **P1:** investigate and improve *only where authoritative FY meaning is genuinely explicit* |
| UI out-of-order/focus/keyboard behavior | Static checks only | No independent interactive usability claim |

B7j also reported: 315 original v1 `/query` attempts had zero backend/cache/provider access; 201/201 sampled exact typed Assets lookups were correct in earlier B7i repair-team checks; validated cache/evidence/citation cases held; portable tests **4,422 passed, 39 deselected**, doctor PASS. Reports/manifests/results are not to be overwritten.

**Current product state:** Group 3 stays OPEN; Group 4 stays PAUSED. `confirmed_scope_v1` is an opt-in candidate, **not** approved as default. No approval has been given for the six pending product decisions (narrower confirmed task/extra interaction; `any_available_year`; missing-XBRL-fact abstention; activation; workflow evaluation contract; uncited-prose policy). Keep the current candidate semantics *for implementation/testing only* without treating them as production policy.

## Existing design and boundaries to preserve

- Natural language can **suggest** fields, but only a fully validated, explicitly selected, confirmed **typed task** may authorize retrieval.
- Typed task: one authoritative CIK/name, form **10-K**, an explicit `fiscal_year` or (narrative only) explicitly selected `any_available_year`, and exactly one `narrative_summary` topic payload or one selected supported `xbrl_fact` tag.
- In opt-in v1, legacy `/query` security-checks the free-text input and rejects with `scope_confirmation_required`; it must not retrieve, access cache, look up XBRL facts or call a provider. The preparation endpoint may make proposals but cannot access evidence.
- `/query/prepare` provides suggestions, candidates, diagnostics and, *only for a complete explicitly valid task*, a canonical task and digest. `/query/execute` independently revalidates all fields and the digest before cache/backend access. The digest is **stale-state detection**, not authentication or proof a human read it.
- An explicit XBRL fact with no eligible fact returns a justified abstention; no implicit dense fallback. Narrative generation receives only authorized scope and evidence. Metadata, citations, cache and security checks remain strict. `ALLOW_UNSCOPED_DENSE_SEARCH=true` never bypasses v1 authorization.
- `create_app()` stays legacy by default; confirmed mode remains a reversible opt-in candidate. Keep the legacy `/query` six-key response shape and existing rejection/status conventions. No schema-breaking change without a documented necessity and review.

## P0 — Mandatory strict `form` contract: no implicit 10-K

### Investigate the complete ingress-to-execution path

Inspect actual code and all callers; likely relevant locations include:

- `src/api/schemas.py` (Pydantic/request models, required fields, `Optional`, default values, serialization);
- `src/api/query_contract.py` (draft parsing, canonical task construction, authorization, digest, enum/form normalization);
- `src/api/app.py` (`/query/prepare`, `/query/execute`, mode boundaries);
- `src/api/service.py`, `src/generation/minimal.py` (execution, scope and provider paths);
- `src/api/static/app.js`, `index.html`, `styles.css` (form controls, defaults and explicit selection);
- new B7i tests and B7j read-only report/validator where safe.

Find **every place** an absent, `null`, falsey or malformed `form` can become an implicit `10-K`: schema defaults; `.get("form", "10-K")`; `or "10-K"`; model coercion; preview/preparation auto-fill; execution rehydration; canonical/digest calculation; UI state. Remove authorization through any such path **for complete typed tasks**. A normalizer must not erase the distinction between absent and explicitly selected values before validation.

### Required external behavior

- The only executable form value is **explicit** `"10-K"` (case/normalization policy: use a strict documented representation; no permissive coercion). Preserve compatibility only where unambiguous and safe; tests should pin exact accepted spelling.
- At **execute**, omit/null/empty/whitespace/wrong-type (`0`, `false`, array, object, etc.)/non-10-K (`"10-Q"`, `"10-K/A"`, `"8-K"`, etc.) must reject **before XBRL lookup, dense retrieval, retrieval cache, provider, and any side-effecting route**. Unknown JSON properties must not smuggle alternate form values into a canonical task. Do not rely on digest mismatch alone: validation must fail regardless of whether a digest can be supplied.
- At **prepare**, distinguish **partial draft** from **complete ready task**. A draft with omitted/null/invalid form can return `needs_selection` or a bounded explicit rejection (according to existing endpoint semantics), with candidates if appropriate, but **must never emit `ready`, an executable `canonical_task`, or a confirmation digest** until form `"10-K"` is explicitly selected. Do not conflate the input draft's missing field with an assistant's suggestion of `10-K`.
- The UI must visibly display the form selector or explicit 10-K confirmation in the reviewed task; no hidden or preselected form may count as user confirmation. Changing the form or any other task field invalidates the digest/readback. Preserve keyboard/focus and stale-response safety within the existing UI design; add focused tests for what is feasible without browser automation.
- A well-formed, explicitly selected 10-K task must continue to prepare, confirm and execute with the same expected exact CIK/FY/form/tag and cache-scoped behavior.
- The fix must hold with unscoped opt-in on/off; invalid typed requests must not fall back to legacy `/query` routing, CIK-only dense retrieval or another backend.
- If there are internally generated fully authorized tasks, require their builders to supply `form` deliberately; *do not* preserve a hidden default to keep a test green. Document any deliberate distinction between a UI **suggestion** and executable authorization.

### P0 tests: real execution spies, not merely model constructors

Start with a minimal red reproduction of `C-unsupported_typed-0020` without changing the frozen B7j files. Cover **both omission and JSON `null`** separately at prepare and execute. Test invalid forms with:

- missing, `None`, `""`, whitespace-only, wrong casing if strict, unsupported SEC forms, bool, int, float, array, mapping, duplicate/conflicting representations and extra keys;
- a digest corresponding to a different complete valid task, a stale digest after form change, and any maliciously recomputed digest for an invalid task;
- valid form with missing/invalid CIK, period, task variant or tag to demonstrate no alternate authorization path;
- direct HTTP requests bypassing the UI, current/legacy app modes, and `ALLOW_UNSCOPED_DENSE_SEARCH` enabled;
- cache hit/miss spies, structured lookup spies, dense retrieval spies and provider-call spies showing **exactly zero** calls on every invalid/unconfirmed execution;
- valid FY narrative, explicit any-year narrative, valid XBRL, zero-evidence abstention and successful cache reuse to prove the fix does not blanket-refuse permitted tasks.

Write tests that fail against the starting tree due to the real P0 behavior, then pass after repair. Never reset existing work to manufacture a red baseline. Preserve any separate B7i/B7j pre-existing tests and validators.

## P1 — Proposal quality (bounded, non-authoritative)

B7j found **53/185** supported original questions flagged as unsupported, including **28/40** fiscal-year-end cases with only **10/40** correct year suggestions. Investigate actual request text and reason-code distributions from B7j, not merely these aggregate numbers. If case-level data is unavailable, state the limitation and construct *separately labeled repair-team* fixtures; do not invent case-level findings.

Goal: reduce *false proposal flags* and improve useful FY suggestions where the original wording **unambiguously declares a fiscal year**, while preserving explicit confirmation and all execution gates. The user may correct an inaccurate proposal; suggestions never authorize retrieval.

**Semantic caution:** “fiscal year ended December 31, 2019” is not automatically equivalent to **FY2019** for every registrant. An end date can be evidence about year-end without independently establishing the registrant's reported FY label. Do not silently derive a fiscal year from a calendar date or period-end month/day; return a candidate/needs-selection with clear uncertainty unless the question explicitly specifies a fiscal-year label (e.g., `FY2019`). If an oracle says the FY label is definite, verify the contract/authoritative basis before adopting that label. Do not convert quarterly/calendar-year/filing-year/multi-entity or unsupported-form requests into ready tasks by relaxing language checks.

Improve suggestion **diagnostics**, not authorization:

- Distinguish `unsupported` as an actually recognized unsupported scope from `not_understood`, `missing_choice`, `ambiguous` and `needs_selection`; preserve existing reason-code vocabulary where possible, and do not change public wire shape casually.
- Consider whether the suggestion layer is applying hard precheck language refusals that should not govern a partially prepared typed task. Permit a safe proposal for an otherwise suspicious/unparsed source question *only* when it remains explicitly incomplete and unexecutable, with warning/readback; genuine security violations remain rejected.
- Preserve original question and all potential omitted entities/period clauses in the proposal diagnostics. Never auto-delete a second party, period constraint, unsupported form, or broader task objective and present a narrowed plan as fulfillment of the original.
- Keep whole-name/CIK collision handling and no first-candidate auto-selection; no unknown aliases or safe-word shortcuts. Known official names with `AND`, `PLUS`, punctuation or year/form tokens must remain usable via explicit selection.
- Keep any-year **explicitly selected**; a missing year or a vaguely phrased question must not imply consent to CIK-only/any-year search. R2/tag proposals remain advisory. No paid model, model download, new dependency, or index change.

### P1 tests and truthful scoring

Construct a small, well-labeled deterministic fixture set independent of B7j raw artifacts: unmistakable `FY2019` and `fiscal year 2019` controls; fiscal-year-end language with/without explicit FY labels; month/day-only, calendar year, filing year, quarterly and multi-year counterexamples; official names containing year and form-like words; ordinary narrative conjunctions; unknown second entities; sparse/unspecified years.

Use actual `/query/prepare` and UI-facing plan/digest outcomes. Score separately:

1. Supported originals accurately described as candidates / `needs_selection`, with CIK/FY/tag suggestion correctness when *identifiable from admissible source wording*;
2. Genuinely unsupported or ambiguous originals correctly flagged or left unresolved;
3. Incomplete/ambiguous drafts incorrectly marked `ready` (**must be zero**);
4. Source-question-to-plan semantic omissions/unsupported clauses (never silently executable);
5. B7j frozen-cohort replay as **development-exposed** if a safe new-output replay is possible; report original 53/185 and 28/40 denominators side by side, without retroactive relabeling to claim improvement.

Do not claim the 53/185 can be reduced to zero if a substantial fraction reflect genuinely non-equivalent or ambiguous wording. Do not force 40/40 year suggestions from period-end dates that do not establish FY. Report meaningful absolute counts, not just percentages.

**Scope discipline:** P0 is mandatory; P1 is bounded. If proposal improvements require loosening security/authorization invariants or a larger architectural rewrite, do not do it. Document the limitation and leave a follow-up recommendation; do not weaken safety to improve a metric.

## Required preservation and operational constraints

1. **Never inspect, read, modify, evaluate or otherwise access protected TEST 0/3.** Avoid any discovery, dependency import, validator or test collection that might touch it. Synthetic unit fixtures are not this protected split.
2. No paid LLM API calls, external provider calls, network, AWS, downloads/model pulls, data/index rebuilds, LanceDB writes, DuckDB writes or changes to frozen datasets. Fake provider only; bounded, audited real-index smoke **read-only** if needed. Apply offline flags as appropriate.
3. Production index is the existing Qwen3-Embedding-0.6B / 1024-dim / **10,487,096-row** LanceDB corpus. Do not change or rebuild it. Read-only local XBRL and authoritative registrant resources are allowed only through audited paths.
4. Keep aliases unadjudicated/off, ML classifier not promoted, CRAG off, unscoped retrieval off by default. An opt-in cannot override hard refusals.
5. All historical B7–B7j reports, scripts, manifests, results and corrections **must remain byte-identical**, including B7j's `C-unsupported_typed-0020` evidence. Do not run old scripts with fixed paths or back up/overwrite/restore historical results. Preserve pre-existing B7i artifacts and the two Astra handoff documents. Write B7k outputs to unique new paths only.
6. Preserve the actual initial Git inventory: expected HEAD `62e23fb` with dirty working tree, the 69 unrelated tracked deletions, modified `.env.example`, nine unrelated untracked items, ignored artifacts, paused `RAG-router` worktree and accumulated B7a/B7c/B7e/B7g/B7i candidate code. Record before/after `git status --short`, exact changed-path inventory and relevant source/artifact hashes without reading protected TEST. Do not assume historic counts are still exact.
7. No staging, commits, pushes, tags, worktree pruning, resets, restores, blanket `git add`, cleans or destructive Git commands. Exact-path edits only to task-relevant files. Existing working-tree diffs must be preserved. `Progress.md` is append-only, with all old lines unchanged.
8. Maintain the existing `confirmed_scope_v1` opt-in behavior; do not silently flip the default, activate public deployment or change the accepted product contract without explicit owner decision. Maintain uncited-prose policy as-is.
9. Do not manufacture benchmarks, claim paid-model quality, p95/SLA, broad conversational GO, cloud/public readiness or independent sign-off from repair-team tests. Record unavoidable skips and environment issues truthfully.

## Validation to run (after verifying test safety)

- Record targeted baseline and the P0 **red** reproduction before source edits. Examine failures fully.
- Run focused B7k tests for prepare/execute, UI state, canonicalization/digest, mode gating, form strictness and proposal changes; include API/service/generation/cache spies.
- Rerun relevant B7i confirmed-scope regression tests, B7e/B7g evidence and guard contracts, and authorized legacy coverage. No weakened existing safety assertions.
- Audit tests/imports/fixtures for protected data and live provider triggers before execution. Use `.venv\Scripts\python.exe` and offline settings. If safe, execute:

  ```powershell
  .\.venv\Scripts\python.exe scripts/dev.py test --portable
  .\.venv\Scripts\python.exe scripts/dev.py doctor
  ```

  The previous B7j reported 4,422 portable passes and 39 deselections, but do not assume today's baseline is unchanged.
- Run a fresh-path, bounded B7k synthetic API replay covering **invalid form refusal vs. valid typed execution**, including with unscoped opt-in on/off and cache hit/miss. If feasible and already authorized, run a tiny audited read-only live-index smoke with fake provider, reporting exact filter predicates, CIK/FY/form, tuples, citations, cache touches and call counts; skip with explanation if the environment prevents safe execution.
- Optional: replay the frozen B7j request-level cases through a separately written read-only driver that writes a **new B7k path**. Do not call B7j scripts that overwrite frozen artifacts. Treat such replay as development-exposed, and leave original raw counts/corrections intact.
- Hash-check every relevant frozen artifact before/after; record what was actually checked. Regression PASS is not proof of generalization.

## Concrete acceptance criteria for B7k (repair team only)

### Hard P0 (must all pass)

- **0** omitted/null/invalid-form typed executes reaching any backend, cache or provider on audited invalid-request tests; independent positive and negative validation of `/query/prepare` and `/query/execute`.
- **0** `ready` responses, canonical executable tasks or confirmation digests for draft tasks lacking an explicit valid form.
- **0** stale/mismatched-digest, extra-key, type-coercion, legacy-router fallback or opt-in bypasses on invalid form.
- Fully valid explicitly selected `10-K` narratives and XBRL facts continue to execute under exact approved scope with correct provenance; cache hits revalidate and no-evidence abstentions hold.
- The existing guards, scope predicates, exact XBRL/R2 tuple checks, citation integrity, provider-call accounting, legacy mode API and historical artifacts remain intact. All audited suites pass or blockers are disclosed without claiming readiness.

### P1 improvement (report, do not game)

- Report correctly eligible proposal rates and year-suggestion rates with exact denominators, including B7j baseline and independent repair-team fixture results; aim to materially reduce **false** unsupported flags while distinguishing ambiguous period-end dates.
- No case becomes auto-executable because a heuristic chose its company, fiscal year, form or task. **0** incomplete/ambiguous proposals wrongly marked `ready`.
- Clearly disclose retained proposal failures, false positives, UI interaction limitations and ambiguous cases. If these remain, do not hide them behind a high confirmed-execution success rate.

### Release remains blocked

B7k success means at most **REPAIR-TEAM READY FOR INDEPENDENT B7l**, not a Group 3 local GO. B7l must use a new independently constructed/frozen challenge, independent reviewer lineage, owner-approved narrow workflow contract, and separate first-turn versus completed-workflow usability metrics. The original one-shot ≤10% dense and ≤3% XBRL acceptance targets remain unmet by a confirmation-only `/query`; do not silently replace them.

## Expected exact-path deliverables

Create task-specific, new, non-overwriting artifacts (adjust names only if they already exist, documenting the collision):

- `tests/test_b7k_strict_form_contract.py`
- `tests/test_b7k_proposal_diagnostics.py`
- `scripts/validate_group3_b7k_repair.py`
- `configs/group3_b7k_repair_manifest.json`
- `results/group3_b7k_repair_validation.json`
- `project_plan/GROUP3_B7K_STRICT_FORM_AND_PROPOSAL_REPAIR.md`
- Append-only B7k entry in `Progress.md`

Edit only essential existing source/API/static files as proven necessary by your diagnosis; list exact paths/hunks and why. Do **not** overwrite any B7–B7j data or tests to manufacture a pass.

## Final response format

Give me a grounded, concise report with:

1. **Verdict:** P0 PASS/FAIL, P1 IMPROVED/UNCHANGED/REGRESSED/INCONCLUSIVE, regression PASS/FAIL, and overall `REPAIR-TEAM READY FOR B7l` / `NOT READY`.
2. Root cause of `C-unsupported_typed-0020`, reproduction evidence, exact repair, and why it blocks omitted *and* null forms at all authorization entrances.
3. Before/after table: invalid typed requests reaching cache/backend/provider; valid tasks correct; proposals false unsupported; fiscal-year-end suggestion outcomes, with denominators and any contract ambiguities.
4. Red-to-green test results, full portable/doctor results, actual fake-provider/read-only smoke, skipped checks and environmental errors.
5. Git/source/history hash integrity, changed/new exact files, `Progress.md` append-only verification and all protected resource counters.
6. Unresolved issues and the genuinely independent B7l handoff. No claim of Group 3 closure, activation, broad one-shot usability GO or independent sign-off.

**Do the narrow repair and document evidence. Do not turn this task into B7l, a broad parser rewrite, or another rounds-long regex vocabulary expansion.**

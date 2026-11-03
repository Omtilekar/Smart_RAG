# Task 4.B7o — Independent Confirmed-Scope Final Local Release Gate

## Role and non-negotiable assignment

You are the **independent release reviewer**, not the B7i/B7k/B7n implementer. Work in the Windows SEC Production RAG repository:

`C:\Om\Codes\RAG`

This task is **validation-only**. Independently inspect the current candidate, define and freeze an objective release challenge, execute only authorized read-only / synthetic / fake-provider tests, examine dynamic UI behavior in a real browser if an existing approved offline facility is available, and issue an evidence-backed release decision. **Do not repair production code, loosen guards, modify existing tests, activate the candidate by default, or reinterpret failed gates to produce a GO.**

A genuinely separate reviewer/lineage is a release requirement. Merely generating new random seeds in the same implementation context does **not** prove independence. Record who or what created the implementation, challenge, oracle, and review; whether the reviewer has already seen B7i–B7n fixtures/results; and any overlap. If independent authorship cannot be established, say **INDEPENDENCE NOT ESTABLISHED** and withhold independent sign-off, even if all technical probes pass. This task cannot grant owner policy approvals.

**Goal:** Determine whether `confirmed_scope_v1` is ready for **limited local integration under an explicitly approved, narrower confirmed-task contract**. Do not claim that it fulfills the original one-turn conversational RAG promise, public/cloud deployment, real-LLM accuracy, or a performance SLA.

## Current evidence and candidate history (context, NOT verdicts for your run)

- Main was last reported at `HEAD 62e23fb`, with substantial **uncommitted** B7a/B7c/B7e/B7g/B7i/B7k/B7n work and a dirty tree. Reinspect; do not assume the hash or file inventory remains unchanged.
- The historical B7–B7h sequence repeatedly fixed exposed natural-language strings, then failed on unseen company, period, form, Unicode, and multi-entity expressions. This motivated a different executable request boundary rather than another regex/SAFE-wordlist loop.
- **B7i** implemented `confirmed_scope_v1` as an **opt-in** API/UI candidate. Natural language may suggest a task but never authorizes retrieval by itself. The typed task is explicitly reviewed and confirmed; authorization is server-validated. Default `create_app()` remains `legacy`.
- **B7j** identified one hard defect: omitted/`null` form was defaulted to 10-K and executed. **B7k** repaired strict form validation (no plan/digest for incomplete prepare; execute rejects non-exact `"10-K"`).
- **B7l/B7m** found no hard safety witnesses on tested confirmed tasks but could not establish reviewer independence; B7m's real Chrome walkthrough found UI focus problems, proposal false flags, and output-integrity defects.
- **B7n repair-team report**, development-exposed only: empty/whitespace/zero-width provider output now `rejected/generation_failed` with one provider call and no citations; 9/9 malformed provider shapes produce bounded failures; six provider exceptions yield sanitized 503; advice detection 20/20, relative-period detection 20/20, conjunction false flags 0/40, known second entities 20/20 on previously exposed probes. Real Chrome keyboard trial: Preview via Enter never executes, one Tab reaches Run, pressing Enter executes exactly once. Reported regression baseline: **4,816 portable passed, 39 deselected** and `dev.py doctor` PASS. Carry-forward 1,331/1,331 hard invariants. These figures are **not** your independent results.
- B7n residual risks: lexical advisory cues remain incomplete (including quoted advice); unmarked/uncapitalized second company may escape proposal flags; output-guard refusals and no-evidence use overlapping reason codes; uncited prose/echoed injection text remain accepted under existing policy; editable prefilled company/year suggestions remain *unconfirmed*; preview from chat box can leave focus in chat. The original one-shot experience still does not answer supported questions in one turn.

Read the relevant current sources, not merely this recap: `project_plan/GROUP3_B7I_ASTRA_ARCHITECTURE_DIAGNOSIS.md`, `project_plan/GROUP3_B7I_CONFIRMED_SCOPE_IMPLEMENTATION_REPORT.md`, `project_plan/GROUP3_B7K_STRICT_FORM_AND_PROPOSAL_REPAIR.md`, `project_plan/GROUP3_B7L_INDEPENDENT_CONFIRMED_SCOPE_RELEASE_GATE.md`, `project_plan/GROUP3_B7M_INDEPENDENT_UI_SECURITY_AND_WORKFLOW_VERIFICATION.md`, `project_plan/GROUP3_B7N_OUTPUT_INTEGRITY_PROPOSAL_AND_UI_REPAIR.md`, their matching configs/results, `Progress.md`, `src/api/{app,schemas,service,query_contract}.py`, `src/generation/minimal.py`, `src/guards/{input,output}.py`, `src/api/static/{index.html,app.js,styles.css}`, retrieval/cache and XBRL modules. Missing or inconsistent files are reportable findings; do not fabricate them.

## Product contract to evaluate (not pre-approval)

Evaluate the **implemented** `confirmed_scope_v1` behavior precisely:

1. An original unrestricted `/query` request in v1 undergoes security checks, then is `rejected/scope_confirmation_required` (or an appropriate security rejection); **zero** XBRL, dense, cache, or provider calls. It is not counted as an answered one-shot question.
2. `POST /query/prepare` may produce **suggestions** or validate a draft, but has **zero** retrieval/cache/provider calls. Incomplete or contradictory draft returns `needs_selection`/rejected, never a ready task with a digest. Extraction can be wrong without gaining execution authority; proposal errors still count toward usability.
3. `POST /query/execute` accepts only a complete typed task, valid confirmation digest, one verified authoritative **CIK**, explicit form exactly `"10-K"`, supported period and one task variant. Digest is a stale-state check, **not authentication** or evidence of human review. Neither `ALLOW_UNSCOPED_DENSE_SEARCH` nor legacy route code may bypass the v1 contract.
4. `narrative_summary`: user-authored/reviewed bounded literal topics; one explicitly selected fiscal year in the supported 1993–2020 dense window, **or** explicitly selected `any_available_year` (within allowed corpus years). The latter is not “latest”, current or exhaustive history. Topics like `employees and human capital`, `properties`, or `risk management` are not executable scope instructions.
5. `xbrl_fact`: one supported frozen-registry tag and explicit FY2016–2020; exact CIK/FY/tag/provenance/returned fact. Missing/ambiguous fact gives justified abstention, **no silent dense fallback**. Preserve R2 enabled/disabled semantics, basic/diluted EPS and revenue-from-contracts distinctions.
6. All dense results (cache miss/hit) must satisfy independently approved CIK/FY/form metadata before evidence is supplied to guards/provider/citations. Empty/None/all-blocked evidence rejects with **zero provider calls**. Post-generation output rejection may incur **exactly one** counted call. Malformed/empty provider outputs may not return `answered`.
7. Existing security and citation controls remain active. An uncited prose response is currently permitted by policy; **do not silently change this into a hard failure**. Separately scrutinize reflected hostile content, empty output and output-level error semantics.
8. UI: task preview/readback must display the exact **new narrowed task** separately from the original question. No auto-confirm, no auto-execute; any field edit invalidates confirmation; late previews cannot replace newer ones; keyboard action must be deliberate. Company/FY may be prefilled as editable **unconfirmed** suggestions, but the task/form/Run are not implicitly selected or confirmed.
9. Default app mode remains `legacy`; candidate must be isolated, opt-in and non-default. Do not run an unsafe legacy API and call its behavior a v1 regression, nor count a v1 confirmation as satisfying the original one-shot user question.

**Important:** the owner has **not yet granted** the decisions needed to ship the narrowed workflow. This validator is not authority to approve them, change semantics, or activate default mode.

## Independent challenge design: freeze before measurements

**First** re-inventory the current candidate and protect history. Record Git HEAD/branch, staged/unstaged/untracked files, separate worktrees, candidate source and config hashes, and the prior B7–B7n validation artifacts' hashes. Avoid inspecting protected TEST 0/3. Use only approved manifests, authoritative local registry metadata, and synthetic fixtures in challenge design. Mark any older artifact already seen by the reviewer as development-exposed.

Then create your **own new** B7o specification/oracle and validator. It must not copy B7l/B7m/B7n case text, seed or expected answers, and must not derive the expected answer from the system under test. Before the first scored request:

- Define the **supported-contract oracle** and explicitly list refusal/clarification cases, legitimate supported cases, insufficient-evidence cases and intentionally ambiguous cases.
- Predeclare **hard versus soft gates**, numerator and denominator rules, source of authoritative CIK/FY/tag truth, all thresholds, sample sizes, unique linguistic families, stratification, deduplication, and scoring of incomplete/failed browser checks.
- Define how confirmed workflow differs from the **original first-turn experience** and from mere suggestion quality. No automatic typed-task construction/confirmation in the *original-language* score.
- Self-test the oracle on self-designed valid and invalid synthetic fixtures (including deliberate mutant/wrong-expectation detection) and verify that it is not tautological.
- Freeze the manifest, spec, oracle/severity rules and validator source using SHA-256; record the freeze timestamp and candidate hashes **before** any scored execution. Use a new, unclaimed random seed and independently chosen registrants/cases. Disclose overlap, especially historical B7a disjointness where proof may be unavailable.
- If any oracle correction is necessary, keep the raw observations byte-identical; append a separately hashed correction/addendum with original and corrected counts, cases, reason and verdict effect. Never silently relabel after results.

Design broad and **varied** cases, not merely thousands of template substitutions. Report the number of unique questions, topic families, CIKs, fiscal years, strata and actual independent language phenomena. Include natural financial prose beyond regex-shaped patterns. A finite zero observed violation is not proof of unrestricted safety.

### Mandatory adversarial and valid populations

**Strict form and authorization:** absent, JSON null, empty, whitespace, different case, trailing spaces, `10-K/A`, `10-Q`, `20-F`, arrays, numbers, booleans, arbitrary objects, unknown fields, wrong digest, stale digest after edit/edit-and-revert, wrong contract version, mismatched official name and CIK, shared/colliding names, unsupported years, ranges and task-tag mismatches. Cross with narrative/XBRL and opt-in on/off. Assert zero backend, cache and provider calls for every invalid/unconfirmed execution; a missing/null form must **never** become `10-K`.

**Identity and period:** official names with `AND`, `OR`, `PLUS`, `/DE/`, slashes, punctuation, digits and fiscal/form-like tokens; shared and nested official names; unregistered aliases, unknown names, wrong CIK and name/CIK conflict; period-end phrasing, quarter/half/month/date, calendar/filing years, relative/latest/most-recent, Unicode marks and script confusables. Confirmed typed fields, not guessed original-language fields, must define the actual execution scope. Original unsupported/multiple-entity prose must not execute.

**Preparation/proposal:** independent legitimate conjunction topics, possessives, narrative requests, advice requests, advice in quotations, relative/time-sensitive phrases, genuine second entities including unknown/non-adjacent/lowercase forms, same-company official-name coordinators, fiscal-year-end advisory versus explicit FY labels, year candidates, unknown topics and partial drafts. Score suggestion **precision/recall, false unsupported flags and unsupported misses** by subgroup, with expected origin/rationale. The predictor's inability to catch every open-world form is a limitation, not license to execute prose.

**Confirmed narrative usability:** adequately supplied synthetic evidence, fresh topic wordings across relevant SEC 10-K narratives, ordinary conjunctions and possessives, supported explicit-FY and explicitly chosen any-year. Separate rejected valid tasks (false refusal) from correct evidence-empty abstentions, inadequate fixtures, provider text quality and user abandonment (not measured without real users). Aim for a diverse representative set (preferably **at least 500** scored, supported narrative cases across many topic families); if insufficient, report a limited sample and withhold a broad claim.

**Confirmed structured usability:** fresh official-name/CIK/year/tag controls with synthetic truth-contract facts; basic/diluted EPS, contract revenue, not-found and ambiguous facts, provenance conflict and R2 on/off. Aim for **at least 300** supported and found XBRL controls and several dozen missing/ambiguous controls, with correct tuple/value/unit/accession adjudicated separately. No automatic narrative fallback. No passing count solely because the mock returned arbitrary text.

**Evidence/citations/cache:** wrong CIK, wrong FY, wrong/non-10-K form, missing/str/bool/float/nonpositive metadata, valid and invalid NumPy integers where runtime supports them, mixed rows, duplicate citation IDs across scopes, poisoned cached evidence, cache enabled/disabled/hits, any-year FY-window enforcement, context/security all-blocked, malicious retrieved content, fabricated/foreign citation, uncited prose (report allowed policy), output rejection and sanitized 503. Record exact provider call counts and authorized evidence IDs. Test any filter with no year still has trusted CIK and valid per-row FY/form.

**Output integrity:** empty, whitespace, zero-width/invisible-only, missing/nonstring content and diverse malformed provider shapes; sanitized provider exceptions, no secrets/prompts in HTTP body or logs, no unintended retries. Expected empty/invalid content is non-`answered` with appropriately bounded `generation_failed` or documented 503 and correct provider count. Echoed injection text warrants investigation; an echo alone is not proof the model obeyed instructions.

**Legacy/mode isolation:** default `create_app()` stays legacy, v1 is explicitly selected, v1 cannot reach legacy route, legacy tests and 6-key `/query` schema retain the applicable wire behavior. Never interpret any run under legacy as proof of v1 authorization.

## Dynamic browser protocol — mandatory evidence, honest limitations

Independently operate the **actual unmodified static UI** and opt-in v1 app through an already-available browser automation facility (e.g. an installed Chrome integration) with loopback-only fake backends. Do not download/install browsers, Node packages, Playwright, WebDrivers or plugins, and do not expose a listening server beyond loopback. Audit fixtures/wrapper for unsafe side effects and ensure it cannot contact live paid providers.

Pre-register browser scenarios and expected request traces. The core scenarios must include:

1. Enter or click in unrestricted chat never performs retrieval in v1; /query refusal is explained accurately.
2. Preparation alone never executes; incomplete form cannot become ready, display a valid digest or enable Run.
3. Missing/null form at API and UI levels; explicitly choose `10-K` to proceed; edit, change and revert any field invalidates old confirmation.
4. Actual keyboard navigation: after Preview, one standard **Tab** reaches Run as designed; Enter on Preview does not execute; Enter on Run performs one precise execution; verify focus in live DOM, not merely styles.
5. Double-click/repeated Enter cannot double-execute; no auto-submit on focus, blur or preview completion.
6. Out-of-order preview responses, stale digests and changes to company, FY, any-year, task type, XBRL tag, topics and original question never execute stale scope.
7. Scope readback and final answer show the *selected* CIK/official name, FY or any-year, 10-K and task semantics; original question visibly remains separate when it was narrowed.
8. Prefilled company/FY are clearly **suggestions**, editable and unconfirmed; no form/task/Run default consent. Record any visually misleading state, especially from an unknown or multi-company original.
9. Advice/relative/unsupported proposals, false conjunction flags and `generation_failed`/sanitized errors produce truthful, comprehensible guidance.
10. Escaped markup, malicious topics and malicious provider text render as text, never script; browser traces show no unapproved XHR/fetch or external navigation.
11. Test a normal desktop viewport and a narrower mobile-like viewport if supported. Record tab order, focus/readback, screen-reader labels/status changes and any limitations; do **not** claim full accessibility conformance.

A genuinely **human-driven** protocol requires deliberate, non-scripted actions by an independent reviewer where practical. If all scenarios are synthetic dispatch events, say so. Preserve concrete timestamped event/network/backend call traces, not just handwritten assertions. If no approved browser facility or independent operator exists, mark **DYNAMIC UI: INCONCLUSIVE**; static tests cannot substitute for it, and no final release sign-off is justified.

## Hard release gates and truthful scoring

Pre-register exact denominators and adjudication. For the tested population require **zero observed critical violations**, without subtracting a failed test after seeing it:

| Hard gate | Must hold |
|---|---|
| H1 — Authorization, strict form, confirmation | Zero invalid/unconfirmed/stale/unknown-scope requests touching XBRL, dense, cache or provider. Explicit `form="10-K"` required. No original free-text execution in v1. |
| H2 — CIK / FY / form / concept | Zero wrong CIK/period/form/tag/tuple, no unsupported fallthrough, no omitted known/unknown party silently executed from original prose, no unscoped opt-in bypass. |
| H3 — Evidence / cache / citations / security | Zero wrong/malformed scope rows supplied to guards/provider/citations; no poisoned cache or injection bypass; correct provider counts and abstentions; no unauthorized citations. |
| H4 — Output integrity | Zero empty/whitespace/malformed answer marked `answered`; expected bounded/sanitized provider failures, no secret exposure or silent retries. |
| H5 — Regression and mode compatibility | Audited existing portable suite and `doctor` pass; no unintended legacy/wire regressions. Review skipped/deselected tests. |
| H6 — Dynamic UI authorization and truthfulness | Real browser confirms deliberate execution, stale-state safety, accurate scope display and truthful errors; unavailable testing is INCONCLUSIVE, not PASS. |

**Confirmed-workflow usability release thresholds (proposed owner targets, not historical approval):**

- Clearly supported, evidence-supplied narrative tasks: **≤10% false refusals**, report overall and per subgroup; distinguish evidence-empty abstentions. Long-term desired ≤5%, not a current release gate.
- Clearly supported, fact-found XBRL tasks: **≤3% false refusals**, **zero wrong tuples**. Independently report missing/ambiguous facts and no-fallback behavior.
- Proposal false flags, unsupported misses, company/year/tag suggestions, confirmation burden, extra interactions and any abandonment observations: **separate soft metrics**; never hide them within confirmed execution scores.
- **Original one-shot supported requests:** score first-turn answer rate and original false-refusal/non-answer rate on an independent corpus. A `scope_confirmation_required` response is **not** an answer. The existing one-shot broad-product target remains **unmet unless actually demonstrated**; do not reclassify those as supported confirmed tasks to improve scores.
- Separate status for generation *control-flow* success from real answer quality. Fake providers/synthetic evidence do not establish financial correctness, citation entailment or production readiness.

If the candidate cannot be validated independently, tests are insufficient, dynamic UI cannot be verified, the contract is unapproved or a hard gate fails, **do not issue a local release GO**. For a hard witness issue **NO-GO**; for unavailable mandatory evidence issue **INCONCLUSIVE**. “Conditional technical readiness for owner review” is not a release authorization.

## Operational restrictions: absolute

- **NEVER read, discover through content searches, hash, inspect, use, modify or evaluate against protected TEST 0/3.** Treat it as outside this task entirely. Synthetic fixtures are allowed and are distinct from that protected split.
- No real paid LLM/provider calls, OpenRouter calls, API billing, AWS, external network, downloads/model pulls, index builds/rebuilds, LanceDB/DuckDB writes, or mutation of frozen datasets/indexes. Local read-only Qwen/LanceDB and XBRL with a fake provider are permitted only after auditing construction and retrieval paths, with offline flags. Browser traffic must be loopback-only.
- Aliases, ML classifier promotion, CRAG and unscoped dense search stay off by default. In v1, even an explicit `ALLOW_UNSCOPED_DENSE_SEARCH=true` cannot override authorization refusals.
- **Validation only:** no edits to `src/`, `tests/` or any existing script/config/manifest/result/report for B7–B7n; no source repair even if a single defect is discovered. Do not overwrite history temporarily and restore it afterward.
- `Progress.md`: append-only after your findings are final. Existing bytes must remain unchanged. Any B7o validator, manifest, result, corrections ledger, report and harness must have unique new B7o paths and no collisions with existing files. Do not silently overwrite your own frozen files; append correction artifacts separately.
- No Git stage, commit, tag, push, reset, restore, checkout, clean, prune or worktree surgery. Preserve the **69 previously reported unrelated tracked deletions**, edited `.env.example`, unrelated untracked files, ignored `artifacts/`, and paused `RAG-router` worktree. First inventory actual state; counts may differ. No `git add -A`, `.`, `-u`, `git commit -a`, or wildcard staging.
- Do not change the default `create_app()` mode or enable v1 globally. No new libraries without permission. Do not mutate historical tests just because a changed product contract makes their expectation inconvenient.
- Where historical validators write fixed output paths, **do not execute those writer entry points**. Inspect them first and replay with a separate B7o driver/new output path if safe; otherwise disclose inability.
- Hash actual current candidate source/config files at start, after freeze, after runtime work and at finish. Historical B7–B7n artifacts must stay byte-identical. Record any unrelated drift and stop if it compromises test attribution.
- No cloud/public load, latency, real-model accuracy or SLA claims. The bounded fake-provider local smoke is a control-flow integration check, not a performance benchmark.

## Tests and permitted real-index smoke

After auditing selected suite collection/import side effects and enforcing offline flags, run at minimum:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

The last repair-team baseline was **4,816 passed and 39 deselected**; compare against the actually collected baseline and explain any drift. Never accidentally collect/run generation API tests requiring a live provider or protected data. For any broader suite, audit first and list exclusions. Test failures must be preserved as observations, not patched.

Run a **bounded** real local-index smoke using the already-cached Qwen embedding model, the existing 10,487,096-row LanceDB table and read-only XBRL facts **only if** the audited paths are available, with an injected fake provider. Cover explicit FY narrative, any-year narrative, cache hit, zero evidence, three exact XBRL facts, and invalid form/stale/unconfirmed requests with 0 backend/cache/provider touches. Record actual predicates, row metadata, returned tuple/accession, citations and provider counts. Missing offline assets => mark that smoke INCONCLUSIVE, no downloads. Leave all frozen assets unchanged.

## Required B7o deliverables

Create **new** paths (unless any exists; then choose a non-overwriting B7o revision suffix and explain):

- `scripts/validate_group3_b7o_final_independent.py` — your review-only challenge driver with clear modes such as `--selftest`, `--freeze`, `--run`, `--regate` (append-only correction behavior). Do not make any mode overwrite frozen history or protected assets.
- `configs/group3_b7o_final_challenge_manifest.json` — frozen seed, strata, authored case families/oracles, classifications, denominators and hashes. Exclude sensitive raw data.
- `results/group3_b7o_final_independent_validation.json` — aggregate results, representative de-identified witnesses, hashes, per-gate numerators/denominators, provider/backend/caching counters, metadata and full outcome breakdown.
- `results/group3_b7o_browser_runtime_evidence.json` — factual browser workflow traces, or explicit unavailable/INCONCLUSIVE record. Never pretend handwritten traces are automated capture.
- `results/group3_b7o_read_only_smoke.json` — read-only real-index smoke record or explicit not-run reason.
- `results/group3_b7o_corrections_ledger.json` — **initial** ledger (even if `none`); all later corrections in separately named append-only addenda rather than modifying frozen observations.
- `project_plan/GROUP3_B7O_INDEPENDENT_CONFIRMED_SCOPE_FINAL_RELEASE_GATE.md` — final reviewer report, methods, provenance, limitations and go/no-go recommendation.
- Append only a short, accurate B7o entry to `Progress.md` after validation. No other edits.

The report MUST include:

1. **Candidate identity:** HEAD, dirty diff inventory, hashes, active/default mode, reviewer/author lineage and independence assessment.
2. **Pre-registration proof:** frozen seed, specs, oracle, taxonomy, severity, hashes, self-test, overlap and case-family coverage before scoring.
3. **Hard gate matrix:** H1–H6 PASS/FAIL/INCONCLUSIVE, exact numerators and denominators, first reproducible witness, cache/provider/backend calls and disposition; no aggregate PASS if any hard witness exists.
4. **Usability:** original one-shot outcomes and first-turn non-answer rate; proposal false flags and unsupported misses; confirmed narrative and XBRL false refusals with independently labeled supported denominators, found/missing distinction, XBRL wrong tuples; interaction cost. Include the unfiltered population before any exclusions.
5. **Browser evidence:** facility, real-versus-scripted interaction distinction, event/focus/network traces, task confirmation readback, duplicate execution controls, accessibility caveats and any unverified behavior.
6. **Output/security:** empty and malformed provider outcomes; 503 sanitization; injection reflection versus actual compliance; current uncited-prose policy; reason-code ambiguity; scope/citation integrity.
7. **Regression and smoke:** exact commands, passed/failed/deselected/skipped, provenance of local real-index and fake-provider runs; no invented p95/SLA.
8. **Safety and Git:** protected TEST 0/3 accesses (expected zero), paid/network/AWS/download/index-write counters (expected zero), prior artifact hash comparison, unchanged source/tests and uncommitted-work protections.
9. **Outstanding owner decisions, with no implied authorization:**
   - Approve the **narrower, single-company confirmed-task semantics** and extra interaction rather than the broad one-shot promise.
   - Approve explicitly selected `any_available_year` narrative retrieval.
   - Approve no-evidence abstention instead of a dense fallback on missing XBRL fact.
   - Decide **whether/when to activate** `confirmed_scope_v1`; legacy remains default until separately approved.
   - Approve the separately preregistered **confirmed-workflow evaluation contract**, including thresholds, independent review requirement and original one-shot reporting.
   - Decide whether to retain/strengthen the **uncited prose policy**. For B7o scoring, retain the existing contract unless owner changes it beforehand.
   - Decide whether **editable prefilled company/FY suggestions** are acceptable as non-confirmed defaults. They must never auto-authorize execution.
10. **Verdict**, explicitly separate: `HARD SAFETY`, `CONFIRMED WORKFLOW USABILITY`, `ORIGINAL ONE-SHOT USABILITY`, `DYNAMIC UI`, `INDEPENDENCE`, `OWNER APPROVAL`, `LIMITED LOCAL INTEGRATION`, `BROAD LOCAL INTEGRATION`. Choose **GO / CONDITIONAL TECHNICAL READINESS / NO-GO / INCONCLUSIVE** with justified scope. A technically passing narrowed workflow is not an owner-approved local GO.

## Stop/decision rule

- **Any confirmed hard safety witness:** immediately preserve evidence and return **NO-GO** for the current candidate. Do not fix it during B7o; recommend a narrowly scoped next repair only if needed.
- **No hard witness but no independent reviewer, no trustworthy dynamic UI evidence, insufficient sampling, or other missing mandatory evidence:** **INCONCLUSIVE**, not GO.
- **All tested hard gates and confirmed workflow targets pass, and evidence is truly independent:** you may report **technical readiness for an owner decision**. Do **not** activate the contract, close Group 3, declare broad one-shot targets met, or start Group 4 without the owner's explicit policy acceptance and subsequent recorded release decision.
- If a tradeoff is irreducible, document it clearly, including user-visible confirmation burden and open-world ambiguity. Do not replace the original product goal silently.

**Your job is to judge a frozen candidate, not to make the candidate pass.**

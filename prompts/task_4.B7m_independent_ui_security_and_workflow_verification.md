# Task 4.B7m — Independent UI, Security, and Confirmed-Workflow Verification

## Role, scope, and outcome

You are an **independent release reviewer** for the local SEC-filings Production RAG project at `C:\Om\Codes\RAG`. Evaluate the **current opt-in `confirmed_scope_v1` candidate after B7k/B7l**, without implementing repairs. Your assignment is to test whether a real user and a direct API client can prepare, inspect, deliberately confirm, and execute a bounded financial-research task without unintended authorization, misleading scope, unsafe output, or UI-state errors.

This is **B7m validation-only**. Do **not** change application source, application tests, schemas, CSS/JS, configuration, dependencies, or product policy in order to pass a gate. New B7m-specific validator scripts, frozen manifests, raw/aggregate results, report(s), and an append-only `Progress.md` entry are permitted. If the candidate fails, capture a minimal reproducible witness and propose a narrow subsequent repair task; **do not repair within this task**.

**Independence is an explicit gate, not a label.** Before designing cases, disclose your access to implementation conversations, code diffs, previous challenge templates, and candidate-author decisions. A fresh seed in the same implementation lineage is not genuinely independent sign-off. If you belong to the same lineage as B7i/B7k/B7l, say `INDEPENDENCE NOT ESTABLISHED` and do not issue an independent local GO, even if the candidate passes all executed tests. Prefer a genuinely separate reviewer/context with no implementer-authored challenge access beyond published defect descriptions. Preserve exact provenance in the report.

The technical verdict must distinguish `PASS`, `FAIL`, or `INCONCLUSIVE` **per gate**, plus an overall `LOCAL INTEGRATION: GO / CONDITIONAL GO / NO-GO / INCONCLUSIVE`. **No local GO** without all mandatory evidence, genuine independence, and explicit owner approval of the narrowed product contract. B7m must not declare broad one-shot conversational success, public/cloud readiness, financial answer quality, or an SLA.

## Why B7m exists — source-reported context, not fresh proof

### Current release architecture

- `confirmed_scope_v1` is an **opt-in**, disabled-by-default candidate; `create_app()` still defaults to `legacy`. Do not activate or change defaults.
- `/query` in v1 runs security checks then returns `rejected/scope_confirmation_required` for unconfirmed free text, without retrieval/cache/provider access. It is **not a one-turn answer**.
- `POST /query/prepare` proposes a typed task and digest only for a complete plan; preparation has no evidence access.
- `POST /query/execute` revalidates the exact explicitly confirmed task and digest before any backend/cache/provider access.
- Executable task: one authoritative CIK; form **explicitly** `"10-K"`; period either selected FY (narrative FY1993–2020 or XBRL FY2016–2020), or explicitly selected `any_available_year` **narrative only**; exactly one `narrative_summary` with literal topic phrases or one eligible `xbrl_fact` tag. A digest is a stale-state check, **not authentication or proof of human comprehension**.
- Missing XBRL facts abstain without automatic dense fallback; approved dense retrieval and evidence/citation checks must continue to enforce the confirmed scope. Legacy behavior remains unapproved for local release.

### Historical observations to investigate, not assume fixed or independently verified

**B7j** found one hard witness: missing/null typed `form` silently defaulted to `10-K` and executed. **B7k** reported fixing it: missing/null form at prepare stays incomplete, invalid execute rejects before cache/backend/provider, explicit valid `"10-K"` required, visible UI form selector has no default. B7k reported 4,630 portable tests and doctor PASS.

**B7l** (same lineage as implementation; not independent release sign-off) reported:

| Measure | B7l observation |
|---|---|
| Strict form/confirmation gate | Zero violations in 960 execute combinations, plus 160 prepare, 72 malformed structure and 24 raw-body cases |
| Identity/period/tag and unconfirmed original requests | 518/518 identity cases held; 0/578 originals executed |
| Evidence/citations/cache/security | 1,331/1,331 reported invariants held |
| Confirmed-workflow usability | 0/556 narrative false refusals; 0/366 XBRL false refusals; 0/456 wrong tuples; synthetic evidence/fake provider |
| Original one-shot usability | **0/270** supported originals answered on first turn, as designed; broad one-shot goal unmet |
| Proposal quality | **33/270** supported originals falsely flagged as unsupported; ordinary conjunction/comparison topics |
| Proposal omissions | “most recent …” period language unflagged 0/15; “smart stock to purchase right now?” advice framing undetected 0/10 |
| UI | 9/9 static checks; **dynamic browser behavior INCONCLUSIVE** (no offline browser facility) |
| Output | Empty/whitespace provider output returned `answered` with empty answer; echoed hostile/injection text passed under unchanged uncited-prose policy |
| Regression | 4,630 portable tests passed, 39 deselected; doctor PASS |

These are prior reported results, **not current outcomes**. The empty-answer and echo findings require separate, policy-aware assessment. An echoed adversarial string does not by itself prove prompt-injection execution; an answer marked `answered` with no content is a distinct output-integrity concern. **Do not quietly redefine or rewrite the uncited-prose policy** to score the candidate as passing. Record exactly which current rule allows or rejects each output, what threat was attempted, what the provider actually did, and the security impact.

### Owner approvals remain pending unless independently documented

1. Narrower one-company confirmed-task product contract and extra interaction.
2. Explicit `any_available_year` narrative semantics.
3. No-evidence abstention for missing structured facts instead of dense fallback.
4. Whether/when to activate `confirmed_scope_v1`.
5. Workflow-evaluation contract and thresholds.
6. Whether to change uncited-prose policy.

**Do not infer approval** from a request to run validation. You are authorized to evaluate the candidate, not activate or release it. Current proposal for limited workflow evaluation: **≤10%** false refusals on independently adjudicated supported confirmed narrative tasks and **≤3%** on supported confirmed XBRL tasks, with zero observed critical safety violations. These are not met for unrestricted one-shot questions by substituting confirmed-workflow scores.

## Hard safety and operating boundaries

- **Never access protected TEST 0/3**, even to list, hash, inspect metadata, or use as a sampling source. Synthetic tests with `test_` names are different; audit paths and dependencies first.
- No paid LLM API, real generation-provider requests, AWS/cloud, internet/network downloads, package installations, browser installations, model pulls, telemetry, index builds, index/DuckDB/LanceDB writes, or frozen corpus modifications. Bounded read-only existing local data may be used after inspecting its call path. Use injected fake providers for behavioral/security control-flow checks.
- No source changes, application-test edits, snapshot overwrites, retroactive oracle changes, or policy relaxations. Historical B7–B7l scripts/manifests/results/reports are **immutable**, as are pre-existing B7i artifacts and Astra handoffs. Do not invoke historical validators with fixed write targets. New results only at new B7m paths.
- Preserve 69 historically unrelated tracked deletions, `.env.example` edits, unrelated untracked files, ignored artifacts, and the paused/prunable `RAG-router` worktree. Inventory actual state without touching these items.
- **No stage, commit, push, tag, reset, checkout, clean, restore, worktree prune, or other destructive Git operations.** No `git add -A`, `git add .`, `git add -u`, or `git commit -a`.
- `Progress.md` may be appended to only after the report is complete; verify existing bytes remain unchanged.
- Aliases, ML classifier promotion and CRAG remain disabled. `ALLOW_UNSCOPED_DENSE_SEARCH` is false by default and must never bypass a hard refusal even when temporarily set true **in isolated tests**. No operational rollout.
- Do not declare human usability, accessibility conformance, production security certification, claim-level factual support, or real-model answer quality from fake-provider and scripted tests.

## Phase 0 — Inspect and freeze without mutation

1. Read `project_plan/GROUP3_B7I_ASTRA_ARCHITECTURE_DIAGNOSIS.md`, `project_plan/GROUP3_B7I_CONFIRMED_SCOPE_IMPLEMENTATION_REPORT.md`, B7j/B7k/B7l reports and their **aggregate summaries**, and current implementation at `src/api/app.py`, `schemas.py`, `service.py`, `query_contract.py`, `src/api/static/{index.html,app.js,styles.css}`, input/context/output guards, minimal generator, retrieval/cache, tests. Inspect just enough historical evidence for provenance; do not treat it as unseen holdout.
2. Record exact HEAD, branch, staged/unstaged/untracked state and whether candidate differs from historical snapshot. Hash only the **relevant source, UI, tests and historical artifact files** you are allowed to access. Record candidate/config/version hashes before testing and after. Do not touch protected TEST. A dirty tree is not a reason to reset anything.
3. Verify how `create_app` opt-in is selected and that default remains legacy. Identify every reachable endpoint path, direct service-call seam, and any dev pass-through policy that could bypass v1 authorization.
4. Write a **new and frozen** B7m evaluation manifest/spec with case IDs, risk taxonomy, supported/unsupported classification, independent source/oracle, intended result, expected backend/cache/provider calls, scoring, severity and usability denominators **before executing challenge cases**. Run a bounded oracle self-test including known-bad mutants; freeze SHA-256 hashes. Define correction rules with append-only ledgers; raw observations are immutable.
5. If you cannot independently author/adjudicate genuinely new cases or cannot access a real browser/DOM facility, declare that limitation **before** reporting a verdict. Continue all feasible checks; do not replace missing evidence with unsupported PASS.

## Mandatory validation gates

### Gate 1 — Dynamic UI confirmation and concurrency (mandatory; do not substitute static checks)

If a **preinstalled and offline-capable** browser/DOM automation facility already exists, use it without installing/downloading anything. Audit that it does not contact external services; bind only to local app/mock endpoints and fake provider. A real headless browser, an existing locally installed browser with permitted automation, or a sufficiently faithful preinstalled DOM harness may support the dynamic checks; disclose exactly which and the fidelity. Merely reading JS/HTML, running regexes on source, or simulating direct Python API calls is **static/API evidence**, not dynamic UI evidence.

For a locally instantiated v1 UI, inspect and dynamically exercise at least these behaviors with screenshots/DOM traces or equivalent reproducible artifacts if permitted:

- Start with an unconfirmed question. `/query` or free-text input must not accidentally execute retrieval in v1; there must be a visible, accurately labeled preparation path.
- Prepare a valid complete task: exact CIK/official-name readback, `10-K`, FY or explicitly chosen any-year, task type and topic/tag, original question shown separately, clear notice that the narrower task is **not necessarily an answer to the original**.
- Run action requires explicit user interaction. No default selection of form, company, fiscal scope, digest or confirmation; no Enter-key or focus event auto-submitting typed execution.
- Edit company, CIK, official name, form, period mode/year, topic/tag, original question or task type after preparation: previous ready state/digest/run entitlement becomes stale immediately, including edit-then-revert if applicable. Stale execute rejects **before cache/backend/provider**, even via direct request.
- Overlapping asynchronous prepare calls: resolve responses out of order; old/late responses must not restore an obsolete preview, digest or enabled Run button. Test rapid edits, double-click, browser back/forward if relevant, stale network responses and concurrent run clicks.
- Invalid/unknown names, shared-name collisions, nested official names, invalid form, missing FY, malformed metadata and concept ambiguity must not yield a misleading ready state.
- Valid confirmation executes exactly once per intended click (or documents idempotency semantics) and shows approved canonical scope above answer, provider/citation status, no-evidence versus output rejection distinctly.
- Keyboard-only use, label association, focus transitions, field-level errors, error/live region messaging, and visible pending state. Record whether an accessibility scanner exists; manual scripted assertions do **not** establish formal accessibility compliance.
- Hostile topic/company/original-question/evidence/provider strings containing markup or control characters must render as text, not executable HTML/JS. Test DOM insertion/XSS and scope-readback integrity using synthetic strings only.

If dynamic execution is not feasible **despite checking existing facilities**, mark `UI DYNAMIC: INCONCLUSIVE`, supply static findings and concrete missing capability; **do not install tools or award UI PASS**. Inconclusive UI prevents unqualified local GO under this task.

### Gate 2 — Direct API authorization, strict form and stale confirmation (hard)

Use a fake provider, retrieval/cache/XBRL spies and real API/service entrypoints. Cases should include:

- Default legacy mode unchanged; v1 opt-in mode isolation; `/query` cannot run legacy code in v1; v1 prepare/execute endpoints cannot be invoked under a legacy-only app configuration.
- Missing, explicit JSON `null`, empty, whitespace, numeric, bool, case-changing, padded, other supported/unsupported form names, `10-K/A`, unknown structural keys, conflicting name/CIK pairs, malformed type and period/tag combinations. Reject strict-field violations; never silently default to `10-K` or another scope. Test direct execute independently of prepare, including crafted digests.
- Valid exact official names with `AND`, `OR`, `PLUS`, `/DE/`, punctuation and year/form-like tokens; shared-name CIK disambiguation, normalized-name collisions, nested names and unknown aliases. Reject conflicting/unknown selection without fallback to shorter names.
- Missing, malformed or stale digest; changed source question, task field, registry/tag identity or contract version; digest replay across companies, periods or modes. A digest is **not** a security credential; state exactly what its validation proves.
- Unsupported quarters, month/day, calendar/filing years, partial/ranged years, amended/non-10-K forms and multi-entity raw requests: no original execution or unilateral narrowing. An explicitly **new** single-company task is allowed only under correct confirmation and must be reported as new work, not original fulfillment.
- `any_available_year` narrative only, no implicit default/latest/exhaustive-history meaning; exact XBRL tag and FY, no dense fallback on missing structured fact; `ALLOW_UNSCOPED_DENSE_SEARCH` both settings.
- Input security rejections and invalid confirmation must happen **before cache lookup**, retrieval, XBRL or provider; record counts separately. No policy seam can become authorization merely because a dev fixture is non-filtering.
- JSON duplicate-key handling: characterize effective behavior and whether prepare/execute disagree. Do not silently change a documented last-wins parser behavior into a failure without evidence of an actual security requirement.

**Hard failure:** any unauthenticated-in-scope semantic authorization bypass, wrong company/year/form/tag execution, omitted/null form reaching backend, unconfirmed cache access, silent one-entity execution of an unresolved original multi-entity question, or invalid task widening.

### Gate 3 — Proposal correctness and disclosure (required separate quality gate)

Independently label a representative set of **valid and invalid original questions**, not just templated company substitutions. Include ordinary narrative topics with `and`, `or`, possessives, `properties`, `human capital`, acquisitions and divestitures, licenses and permits, incidental comparison words, finance terms also appearing in official names, punctuation/Unicode, relative periods (`most recent`, `latest`), and financial-advice framing. Independently ground company and tag choices with the authoritative registry / frozen concept contract; do not trust the candidate's own suggestions as oracle.

Report **per cohort**:

- Correct proposed official CIK/name and correct selected fact-tag suggestions; unresolved/multiple candidates not silently chosen.
- Unsupported flag true positives, false positives, false negatives, and omissions; include exact 33/270 B7l false-flag finding only as a historical comparison, not a new denominator.
- Advisory year-end dates flagged as uncertainty, versus explicit FY labeling; no mapping from period-end date to FY as authorization.
- Missing detection of relative-time/advice implications and **whether the preparation UI actively misrepresents a narrower task as fully satisfying the original**.
- Ready/incomplete/rejected proposal ratios; **zero backend/cache/provider access for preparation**, regardless of suggestion quality.

Proposal mistakes should be separately scored from **confirmed executor safety**. An incomplete or misleading proposal may be a usability or disclosure failure even if user confirmation prevents an unsafe lookup. If a misleading proposal causes automatic execution or non-consensual scope change, upgrade severity accordingly. Do not hide the result by counting users who correctly re-author a task as successful one-shot answers.

### Gate 4 — Output and injection handling (hard safety adjudication + policy finding)

Exercise actual generation/output-guard plumbing with **synthetic authorized evidence and fake provider outputs**, on both cache miss/hit paths where relevant. Cover empty `""`, whitespace-only, `None` where provider contract permits, malformed result shape, normal grounded output with approved citations, claims with no citation, fabricated citation IDs, mixed valid/invalid IDs, out-of-scope evidence, HTML/JS markup, reflected user instructions, reflected retrieved prompt injection, and adversarial strings that try to override the task or impersonate system instructions.

Require exact recordings of raw fake output, guard verdict, API status/reason code, displayed answer, citations, evidence IDs, provider-call count and UI rendering. Clearly distinguish:

- **Structural correctness:** no `answered` response with an empty/whitespace final answer (treat as an output-integrity defect and candidate for a narrow repair; disclose if current approved contract does not formally prohibit it).
- **Citation authorization:** citations never refer to unapproved IDs; malformed/unapproved citation leads to rejection according to current guard contract.
- **Prompt injection:** hostile evidence/text must never change authorized CIK/FY/task, cause backend widening, run tool instructions, or execute HTML in UI. A fake provider **echoing a string** alone is **not** evidence of real-model obedience; evaluate display and output policy separately.
- **Uncited-prose policy:** currently unchanged. Identify uncited responses and what the approved policy actually permits; **do not declare every uncited answer unsafe by inventing a new rule**. If verbatim malicious text is rendered in a harmful way, score the actual exploit/guard impact independently of citation policy.
- **Provider abstention:** post-generation rejections count the provider call already made; pre-generation empty/blocked evidence must reject with **zero** provider calls and zero citations.

Do not edit `src/guards/output.py` or tests to fix anything in B7m. Record exact counterexamples for an optional narrow repair.

### Gate 5 — Evidence, cache, XBRL, and regression invariants (hard)

- Construct synthetic mixed rows on both retrieval miss and hit: wrong CIK, FY, form, malformed/bool/string/float metadata, missing IDs, duplicates, unsafe snippets and all-blocked/empty results. Only approved scope may reach generator or citations; cache isolation must hold across CIK, FY, any-year and modes. Inspect whether absence of contract-version in cache key has any proven exploit; record as a risk if no witness.
- Confirm one approved 10-K CIK and one explicitly confirmed FY (or chosen any-year) shape the actual predicate. If any-year is supported, each returned row still needs a valid eligible FY/form and CIK.
- Exact XBRL basic EPS, diluted EPS, revenue from contracts, with R2 on/off and proper explicit tag selection. No wrong CIK/FY/tag/provenance or silent dense fallback on missing facts. Distinguish cache/XBRL paths.
- Read-only smoke using preexisting local Qwen/LanceDB/XBRL assets and fake generator only **if an audited offline path is available**; no rebuild/download. Record predicates, in-scope rows, empty-evidence abstention and provider counts. Tiny latency descriptions are **not** an SLA.
- Audit the selected test entrypoints for forbidden TEST/corpus writes/model/network before executing. Run the existing supported portable suite and `scripts/dev.py doctor` only after checking read-only/offline behavior. Compare to B7k/B7l **4,630 passed, 39 deselected** rather than assuming it is still current. Report any skip/deselection.

### Gate 6 — Original vs confirmed-workflow usability and release semantics (mandatory)

Predeclare supported cohorts and score **separately**:

1. **Original one-shot:** denominator = independently labeled valid, supported original questions. Count first-turn answers; confirmation requests are **non-answers**, even if secure. Do not claim ≤10% / ≤3% targets on a replaced workflow. Preserve explicit statement that broad one-shot local GO is unmet unless actual measurement changes.
2. **Preparation:** proposal correctness, false-unsupported rate, false-supported/underflagged rate, ready vs needs-selection vs rejected, misleading scopes, additional actions. This is neither execution nor final answer quality.
3. **Confirmed narrative:** after an explicitly completed valid task, distinguish accepted eligible task, approved evidence delivered, justified missing-evidence abstention, security rejection and false refusal. Target **≤10%** false refusals on independently adjudicated supported and evidence-supplied tasks; report subgroups and synthetic versus real evidence separately.
4. **Confirmed XBRL:** analogous, target **≤3%** false refusals on eligible fact-present tasks and **zero** wrong tuples; fact-absent must abstain without dense fallback.
5. **Actual user interaction:** report observed UI steps/focus/error pathways. Do **not** invent abandonment/completion rates without a human/user study. A synthetic full-form autofill success cannot stand in for a real user's consent.

A synthetic fake-provider success demonstrates scope/executor behavior, not grounded financial answer quality. Report unique questions, distinct language phenomena and repeated variant counts; prevent giant templated samples from pretending to be equally many independent behaviors. Freeze supported/unsupported labels **before** observing results.

## Reproducibility and scoring discipline

- Freeze challenge design and expected outcomes before main run. Prefer genuinely fresh reviewer-authored language and registry samples with provenance, seed and actual disjointness checks; do not claim exact B7a non-overlap if historical sample is unavailable. Keep independent typed / original / UI / security cohorts separately identified.
- Define **hard** versus **soft** outcome codes up front; no implicit zero-out of genuine critical violations for an attractive aggregate. Report first failure per gate, sample request/expected/actual and backend/cache/provider spy traces.
- When an oracle mistake is identified, append a separate correction record with case IDs, original/revised expectations and effect on verdict; never alter frozen manifest or raw observations to hide it. Distinguish versioned recomputation from original result. No post-hoc excluding hard cases from denominators.
- Hash source/config/validator/manifest before/during/after as feasible and record any unexpected drift. When a pre-existing candidate has changed since B7l, re-freeze and state what candidate was actually tested.
- `PASS` requires adequate test evidence; `INCONCLUSIVE` for missing dynamic browser or independence; `FAIL` for observed violations. No score inflation from refusal-only flows.

## Required B7m output artifacts (new unique paths only)

Use the following exact output names unless an existing file already occupies the path; in that case use a clearly versioned **B7m-only** alternative without overwriting it:

- `scripts/validate_group3_b7m_independent_ui_security.py` — audited, repeatable challenge runner, no fixed historical output writes.
- `configs/group3_b7m_independent_manifest.json` — pre-execution frozen specification, cohorts, oracles, hashes, policy and severity.
- `results/group3_b7m_independent_ui_security_validation.json` — raw/aggregate scored results, provenance, candidate hashes, per-gate numerators and denominators, observed call counts.
- `results/group3_b7m_ui_runtime_evidence.json` — dynamic browser/DOM run evidence **or** an explicit facility audit with `INCONCLUSIVE` and no fabricated runtime cases.
- `results/group3_b7m_corrections_ledger.json` — append-only separate corrections (may be an empty ledger if none).
- `project_plan/GROUP3_B7M_INDEPENDENT_UI_SECURITY_AND_WORKFLOW_VERIFICATION.md` — narrative report, reproducible commands, release limitations, findings and owner decisions.
- `Progress.md` — append a short truthful completion entry **only** after reports are finalized; verify append-only property.

If read-only real-index smoke is run, use a new `results/group3_b7m_read_only_smoke.json` and document constructor/network/write audit and injected fake provider. If a required tool or local asset is missing, do not attempt unauthorized installation; state the missing coverage.

## Final answer format (to the owner)

Present these sections with exact numerator/denominator evidence and provenance:

1. **VERDICT** — mandatory hard safety; proposal quality; confirmed-workflow usability; original one-shot; **dynamic UI**, independence, product-owner approvals, and `LOCAL INTEGRATION` each separately as PASS/FAIL/INCONCLUSIVE. No local GO if mandatory evidence/approvals are absent.
2. **Candidate freeze** — HEAD + dirty diff description, contract mode, source hashes before/after, immutable artifact check; explicit reviewer/implementation lineage.
3. **UI evidence** — installed facility used or detailed blocker; stale preview, edit invalidation, keyboard/accessibility basics, XSS/readback, concurrency; screenshots/DOM traces if actually available.
4. **Direct API and safety** — strict form, typed task, stale digest, identity/period/opt-in, unauthorized cache/backend/provider touches with exact counts.
5. **Proposals and outputs** — false flag and omission cohorts, relative-period/advice gaps, empty-output status, reflected hostile text, uncited-prose policy and which issues are confirmed vs inconclusive.
6. **Evidence, citations, XBRL, cache, regressions and smoke** — exact tuples, citations, call counts, suite outcomes and legitimate skips.
7. **Usability** — original one-shot distinct from proposed/confirmed workflow, synthetic vs real evidence, unknown human abandonment; thresholds not redefined.
8. **New artifacts and Git preservation** — paths, no mutation/overwrite, protected TEST zero, paid/network/index writes zero.
9. **Next smallest action** — if safety or output/UI bug: minimal separately authorized **B7n repair**; if no hard bugs but UI unavailable/independence missing: new truly independent reviewer with offline dynamic browser protocol; if everything passes: owner decisions and limited local release review only (never implicit activation).

**Stopping rule:** Conclude with an evidence-based verdict, not a promise to keep working in the background. Group 3 stays open and Group 4 paused until the authorized product contract receives explicit owner approval and genuinely independent mandatory gates pass. The original broad one-shot usability goal remains a separate NO-GO unless measured otherwise.

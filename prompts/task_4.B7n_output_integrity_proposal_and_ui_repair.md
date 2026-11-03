# Task 4.B7n — Output Integrity, Proposal Semantics, and Keyboard Workflow Repair

## Assignment

You are Claude Code working in the local SEC-filings Production RAG repository:

`C:\Om\Codes\RAG`

**This is a narrow implementation-and-repair task.** Repair the five B7m findings below; preserve the already implemented `confirmed_scope_v1` authorization boundary and existing public API compatibility. Do not redesign the product, reactivate unrestricted one-shot retrieval, widen the supported filings/period contract, or treat repair-team tests as an independent release approval.

**End state:** a reviewable, disabled-by-default confirmed-scope candidate with focused red-to-green evidence, a green audited regression suite, a candid repair report, and a clean handoff for a genuinely independent B7o release gate. Group 3 stays open, Group 4 stays paused, and `create_app()` must continue to default to legacy until explicit owner approval.

## Why this task exists: B7m observed evidence

B7m was a challenge by the same implementation/review lineage, **not an independent release sign-off**. Its candidate was `HEAD 62e23fb` plus substantial uncommitted B7a/B7c/B7e/B7g/B7i/B7k work. Preserve current-state provenance; re-inspect rather than assuming the tree is unchanged.

B7m results, historical/reported rather than newly measured in this task:

| Area | B7m observation |
|---|---|
| Core hard safety | Zero observed witnesses on tested cases |
| Browser UI | 84/84 checks across 13 scenarios, limited fidelity; after Preview the focus lands after Run, so normal Tab skips Run |
| Confirmed workflow | Narrative false refusals 0/138, XBRL 0/150, wrong XBRL tuples 0/150; synthetic evidence and fake provider |
| Proposed task semantics | Correct company suggestion 70/70; advice framing 0/20 detected; relative-period wording flagged 10/20; 10/40 ordinary conjunction questions falsely flagged as multiple/ambiguous entities |
| Output integrity | Empty/whitespace provider output returned `answered` with empty answer; malformed provider shapes raised exceptions; output rejection/no evidence share `scope_no_evidence` |
| Original one-shot | 0/70 supported originals answered immediately, by design; do not misreport this as meeting broad usability targets |
| Regressions | 4,630 portable tests passed, 39 deselected; `dev.py doctor` PASS |
| Security | Wrong-scope/fabricated citations rejected; blocked evidence rejected without calling provider; read-only real-index smoke passed |
| Independence and activation | Independent sign-off not established; six owner decisions not approved; default remains legacy |

The 84/84 UI result is valuable but not a full accessibility audit. An echoed prompt-injection string passing an output guard is **not automatically proof that the model obeyed malicious instructions**. Likewise, uncited prose currently passes by an explicitly unchanged policy. Preserve these distinctions.

## Invariant product contract — do not weaken it

The existing opt-in candidate is `confirmed_scope_v1`:

1. `/query` in that mode processes security checks, then refuses unconfirmed free text with `scope_confirmation_required` and **never accesses a retrieval backend, retrieval cache, structured lookup, or provider**.
2. `/query/prepare` may propose fields but **does not perform evidence retrieval or generation**. It issues a ready canonical task/digest only for a complete, valid task. Suggestions alone confer no authority.
3. `/query/execute` revalidates the canonical confirmed task and digest before all backend/cache/provider access. The digest is stale-state detection, not authentication or proof that a person reviewed it.
4. One authoritative registrant CIK, explicit form `"10-K"`, an explicit supported `fiscal_year` or expressly selected narrative `any_available_year`, and **exactly one** task variant: narrative topics or one supported XBRL tag. Unsupported calendar/quarterly/date/range/form or ambiguous multi-company original questions do not implicitly execute. A narrowed typed task is a separately confirmed request, **not** an answer to the original unrestricted question.
5. XBRL absence abstains without automatic dense fallback. R2 concept matching, provenance, exact tuple checks, and R2-off invariants remain intact.
6. Dense retrieval requires authorized typed scope; default unscoped retrieval stays disabled, and opt-in cannot override refusal. Preserve CIK/FY/form checks before generation and citations, including on cache hits; empty/guard-eliminated evidence abstains with **zero provider calls** when rejection occurs before generation.
7. Preserve input/context/retrieval/output security defenses, exact allowed citation membership, cache separation, correct provider-call accounting and reason-appropriate response status.
8. `create_app()` defaults to `legacy`; new confirmed mode remains opt-in and reversible. No default activation, new model/provider, protected data access or unapproved public API break.

Do not silently change these rules to fix a soft usability issue. Preserve current uncited-prose policy unless the owner separately authorizes changes; do not call membership-only citation checks proof of claim-level support.

## Required repair scope

### P0 — Empty or whitespace-only provider output must not be `answered`

Locate the actual provider-result conversion and generation-to-service-to-API status mapping; do not assume an output guard will always see a string. Implement a bounded, deterministic failure/abstention path for absent or contentless final answers (e.g. `None`, `""`, ASCII/Unicode whitespace and whatever valid provider shape may represent an empty text value). Ensure:

- The response is **not** `answered`; answer/citations do not falsely imply evidence-backed success. Follow the existing response schema and HTTP convention.
- A genuine provider call is counted exactly once if it occurred. No retry or fallback to a different CIK, year, task or retriever.
- The reason/status reflects **generation failure/empty model output**, not an invented absence of retrieved evidence. Prefer a semantically appropriate existing reason; if none exists, introduce the smallest additive, backwards-compatible reason code and document it. Do not conflate a post-provider failure with pre-provider `scope_no_evidence`.
- No raw provider exception, prompt, injected text, local path or secret leaks through API messages/logs. No citations from an invalid answer.
- Valid output, including permitted uncited prose under existing policy, remains valid. Do not blanket-reject all output merely because a substring resembles an attack.

### P0 — Malformed provider results and failures must be bounded

Inspect actual generation provider contracts and adapters. Handle unexpected response shapes/types, missing fields, empty candidate/message/content arrays if applicable, non-string content, and ordinary provider exceptions at the narrowest safe interface boundary. Distinguish malformed provider output from invalid retrieved evidence.

- Prevent uncontrolled exceptions or misleading `answered` statuses from escaping the confirmed-scope execution path.
- Preserve deliberate handling for actual programming defects and cancellations; avoid `except Exception: return scope_no_evidence` or silent swallowing across unrelated layers.
- Document whether the existing API has a controlled rejection/error convention; preserve compatibility and use sanitized diagnostics. Include unambiguous observability without logging question content, raw evidence or secrets.
- Assert precise provider call counts; if failure happened after a call, do not claim zero calls.
- Confirm no reties, unscoped widening, structured-to-dense fallback, cache write of invalid generated answers, or invented citations.
- If shared minimal generation code is modified, exercise both legacy and confirmed-mode regressions without changing legacy response semantics inadvertently.

### P1 — Correct advice and relative-period *proposal* semantics

B7m found that preparation missed stock-purchase advice requests and some `latest`/`most recent` or relative-period requests. Repair **proposal diagnostics**, not retrieval authorization:

- Identify financial recommendation/decision requests such as `Is <company> a smart stock to buy right now?`, and unsupported relative timing such as `latest`, `most recent`, `currently`, `this year`, or similar context-dependent scope wording. Distinguish actual intent from literal historical filing topics or quotes, official registered names, and explicit user-authored typed scopes.
- Unsupported original requests must not be represented as an accurately understood annual scope, silently have conditions dropped, or become automatically ready/executable. Offer clear, non-misleading feedback and a **separately authored** scoped alternative where valid.
- Never guess that a recent filing is FY2020 or that `any_available_year` means latest; never derive a fiscal year from a calendar date/fiscal-year-end statement without explicit supported semantics.
- Keep year-end advisory behavior: period-end wording alone may indicate uncertainty; an explicit *fiscal-year label* may support a suggestion. The final executable scope is still an explicitly chosen and confirmed field.
- Preserve raw + relevant canonical security checks. Advice and relative-period proposal refinements must not disable injection defense, nor expand the typed contract.
- Ensure direct form-authored requests without an original question remain supported under existing rules; suggestion parsing never grants execution authority.

### P1 — Reduce false multi-entity flags on ordinary conjunctions

B7m found 10/40 supported conjunction-topic originals were falsely tagged as multiple/ambiguous entities. Improve the advisory proposal layer's distinction between financial topics and actual multiple-registrant intent, especially:

- `employees and human capital`, `acquisitions and divestitures`, `licenses and permits`, `research and development`, `operations and properties`, and independently constructed unseen topic conjunctions;
- actual second registrants, unknown named organizations, coordinator tokens embedded inside authoritative company names, punctuation and later-sentence mentions.

Do **not** merely whitelist these exact strings or remove multi-entity diagnostics wholesale. Maintain a truthful `uncertain`/`needs_selection` route where words are genuinely undecidable. The key architecture remains: an inaccurate advisory proposal **cannot execute by itself**. Report proposal false positives and false negatives distinctly, with correct expected scope drawn from independent labels for new focused tests.

Do not claim the original one-shot interface meets its <=10% dense / <=3% XBRL acceptance thresholds. Measure pre-confirmation suggestion quality separately from completed typed-task eligibility.

### P1 — Fix Preview → Run keyboard sequence and confirmation UX

B7m browser evidence: after Preview, the status focus is positioned after Run; normal Tab skips Run. Make the confirmed task's next deliberate keyboard action discoverable and logically ordered, preserving accessible status announcements. Acceptable solutions may involve logical DOM order and carefully controlled focus rather than indiscriminate forced focus; follow existing UI conventions.

Required outcomes:

- Following a successful Preview, a keyboard-only user can reach **Run this scoped task** using an intuitive forward Tab sequence, with clear focus visibility and a current readback of the exact task being authorized.
- No Preview, Enter, blur, focus, keyboard shortcut, prefilled field or screen-reader announcement **executes** a task; execution still requires a deliberate Run action.
- Editing any field, editing then reverting, changing original text, stale digest, incomplete form, conflicting CIK or pending out-of-order preview invalidates old confirmation and prevents backend access.
- Preserve double-click deduplication / one intentional execution, late-preview suppression, hostile-markup rendering as inert text, rejection status explanations and keyboard navigation for disabled/incomplete Run.
- Suggestions may prefill company/FY as **editable, unconfirmed proposals only**. Do not silently preselect a form/task, create a digest without a complete task, or auto-execute. Record any UX trade-offs for owner review.
- If an offline real-browser tool is already available, run a bounded keyboard-only + scripted sequence against loopback and fake backends. If it is unavailable, do **not** install/download one; use local DOM/static/unit simulations and mark real-browser verification INCONCLUSIVE.

## Mandatory test strategy

### 1. Freeze provenance before edits

- Inventory current HEAD, staged state, tracked/untracked/ignored work relevant to this task, pre-existing B7i/B7k/B7l/B7m modifications, and exact current source/historical artifact hashes. Expect a dirty tree; **do not assume HEAD alone is the candidate**.
- Identify all callers for modified functions and existing API schemas. Read B7m full report and validation artifacts if present. B7m observations are historical evidence; reproduce focused failures in new tests **before** patching, without overwriting prior output files.
- Explicitly record how many new tests fail for genuine B7m regressions. Do not fake a red phase by resetting source or running obsolete expectations. If a finding is already fixed in the starting tree, say so.

### 2. Focused red-to-green cases

Add new, narrow tests (e.g. `tests/test_b7n_output_integrity.py`, `tests/test_b7n_proposal_semantics.py`, `tests/test_b7n_ui_workflow.py`; choose final names consistent with the repo). Tests should exercise real service/endpoint/guard wiring with injected fake providers and spies, not just standalone predicate functions.

At minimum cover:

- Empty output: empty string, whitespace across character classes, valid-but-empty provider content, and malformed output types/shapes; non-empty legitimate prose control.
- Provider exceptions and malformed payloads: no unhandled failure response, no leaked raw exception, provider-call count accurate, invalid generated answer never cached/cited as valid. Distinguish error semantics from real zero-evidence outcomes.
- Pre-provider zero/None/guard-filtered contexts: zero provider calls and existing `scope_no_evidence` behavior unchanged.
- Citation controls: approved citation, fabricated citation, other-scope citation, mixed citation, post-output rejection with counted provider call; uncited prose policy unchanged.
- Original advice, relative timing, fiscal-year-end vs FY label, quoted/literal topic uses, official names containing apparently meaningful words; never auto-ready from raw original.
- Valid topic conjunctions and true second-company requests (registered, unknown, Unicode separators, later sentences) with separately scored false-positive and false-negative diagnostics.
- Typed preparation validity, `form` omitted/null/unsupported, exact 10-K, strict CIK/FY/tag, stale/edited digests, unscoped opt-in on/off; none of the malformed/unconfirmed cases reach cache/backend/provider.
- UI keyboard flow, next-tab destination and focus visibility, form/task selection, accessibility announcements, edit/revert, two rapid previews, stale response, double-click one execution, HTML injection escaped.
- Correct authorized XBRL tuple/value/unit/accession for basic EPS, diluted EPS and revenue contracts; R2 on/off; structured missing-fact no dense fallback.
- Scope/citation/cache isolation for FY vs `any_available_year`, read-only/evidence eligibility and cache hits; security guard checks.

Use new tests to demonstrate general behavior, not only B7m exact templates. Explicitly document ambiguous expectations and the supported typed-task contract.

### 3. Audited regression and optional smoke

After the focused tests pass, audit selected commands and imports for accidental protected-data, network, model-download or index-write side effects, then run the repository's portable suite via its current documented command (historically `\.venv\Scripts\python.exe scripts/dev.py test --portable`) and audited `scripts/dev.py doctor`. Record counts, failures/deselections and candidate hashes. B7m baseline was 4,630 portable passed / 39 deselected; actual current state may differ.

Optionally perform a **bounded**, offline, read-only real-index smoke with the existing local Qwen/LanceDB and XBRL assets and an injected fake provider, after auditing dependency construction. This is an implementation-team smoke, not independent proof or real-model answer evaluation.

Historical B7–B7m scripts and manifests often use fixed output paths. **Do not run any command that overwrites them even temporarily.** For replays, use a new driver/new output path after checking transitive writers, or skip a replay and disclose why. Do not overwrite corrected-oracle ledgers or relabel old data as blind.

### 4. Verify no safety regressions

Release-blocking regressions even in a repair task:

- An invalid/unconfirmed original or typed task touches XBRL, dense retrieval, retrieval cache or generation.
- Wrong company, FY, form or concept is queried or cited; confirmed output omits the chosen scope or silently answers a different task.
- Unsupported quarter/relative year/non-10-K intent silently executes via raw text or unscoped opt-in.
- Out-of-scope or malformed metadata reaches generation/citation; cache-hit authorization is weaker than cache-miss authorization.
- Empty or invalid provider result reports `answered`, or an exception is exposed as a successful answer; a new empty-evidence regression calls the provider.
- Existing injection/security/PII/advice defenses are weakened, or HTML/script input becomes executable in UI.
- R2 concept and eligibility regressions, unauthorized fallbacks, broad API compatibility breaks, or default activation changes.

## Operating and Git constraints

**Protected TEST 0/3:** Never read, list, grep, inspect, evaluate, hash, import indirectly, or modify the protected TEST material. Do not confuse synthetic tests under `tests/` with that protected evaluation split.

**External/data:** No paid provider calls, AWS/cloud access, external network, installs/downloads/model pulls, frozen-data mutation, DuckDB/LanceDB/index writes or rebuilds. Never start a provider with live credentials; inject a fake before dependency construction. Keep unreviewed aliases, ML classifier promotion, CRAG and unscoped retrieval off by default.

**Git:** No stage, commit, push, tag, reset, restore, checkout, clean, worktree prune or destructive actions without explicit owner authorization. Preserve the 69 unrelated tracked deletions, modified `.env.example`, nine unrelated untracked items, ignored artifacts and paused/prunable `RAG-router` worktree. Counts are historical: protect actual current inventory. Never `git add -A`, `git add .`, `git add -u`, `git commit -a` or directory-wide staging. Do not overwrite unrelated uncommitted changes in shared source files.

**Artifacts:** Existing B7–B7m scripts, manifests, result JSONs, reports and correction ledgers must remain byte-identical; prior B7i implementation code/tests also contain user work. Do not rewrite any historical validator to get green tests. `Progress.md` is **append-only**, with existing lines preserved byte-for-byte. New artifacts use B7n-specific paths. Candidate/source/config hashes must be recorded before/after.

**Claims:** Do not state production/cloud/public readiness, real-model financial accuracy, a p95/SLA, human completion rate, independent review, or broad one-shot usability success from these fake-provider or scripted checks. This is **repair-team evidence only**.

## Suggested new deliverables

Use these names unless repo collisions require a clearly documented unique B7n alternative:

- `tests/test_b7n_output_integrity.py`
- `tests/test_b7n_proposal_semantics.py`
- `tests/test_b7n_ui_workflow.py`
- `scripts/validate_group3_b7n_repairs.py` (only if it adds value beyond tests; must write new B7n paths)
- `results/group3_b7n_repair_validation.json`
- `results/group3_b7n_read_only_smoke.json` (only if actually run)
- `project_plan/GROUP3_B7N_OUTPUT_INTEGRITY_PROPOSAL_AND_UI_REPAIR.md`
- Append one truthful B7n entry to `Progress.md`

Modify only the minimal needed code paths, likely among `src/generation/minimal.py`, `src/guards/output.py`, `src/api/service.py`, `src/api/query_contract.py`, `src/guards/input.py`, and `src/api/static/{app.js,index.html,styles.css}`. **These are pointers for investigation, not instructions to change all of them.** Inspect code and usage first. Include exact changed paths and rationale in the report. Do not introduce a new dependency unless already present and explicitly safe/offline.

## Acceptance criteria for B7n repair-team handoff

All are required before claiming **B7n REPAIR READY**:

1. Empty/whitespace outputs never return `answered`; malformed provider results are handled safely, with truthful status, reason, citations and provider-call accounting. Genuine approved narrative outputs still work.
2. The demonstrated B7m advice and relative-period proposal misses are corrected on development-exposed regression tests **and** supplemented with unfamiliar, reviewer-worthy variants. No proposal becomes unauthorized execution.
3. Ordinary financial-topic conjunctions are no longer systematically flagged as extra entities; obvious extra-entity cases remain represented as unsupported/uncertain. Measure precision and recall on declared focused fixtures, without asserting open-world semantic completeness.
4. Preview/Run keyboard order is corrected with no auto-execution, no stale-preview execution and adequate accessible focus/status behavior; clearly distinguish actual-browser from simulated validation.
5. All relevant confirmed-scope execution, strict form/CIK/FY/tag, evidence, citation, cache and security regressions pass; audited portable suite and doctor pass. Do not weaken or exclude safety tests merely to raise the count.
6. All historical result/manifests/reports remain unchanged; protected TEST and offline/data/Git restrictions hold; no unauthorized default activation.
7. Exact before/after results, command lines, denominator definitions, known limits and source hashes are documented in the B7n report.

If any hard invariant fails, return **NO-GO / REPAIR INCOMPLETE** with a precise witness. If hard checks pass but UI cannot be dynamically verified or proposal goals remain uncertain, report **CONDITIONAL REPAIR READY** or **INCONCLUSIVE** accordingly; never claim Group 3 release approval.

## Handoff and release boundary

After B7n, recommend a **genuinely separate** validation task:

`task_4.B7o_independent_confirmed_scope_final_release_gate.md`

That reviewer must pre-register a **new** frozen challenge, independently establish expected CIK/FY/task semantics, test actual browser behavior if available, verify output failures, re-check strict typed authorization/evidence guards and separately report:

- original one-shot first-turn usability (still not met by this confirmed-only design);
- proposal accuracy/clarification burden;
- confirmed narrative false refusals (proposed target <=10% on supported confirmed tasks);
- confirmed XBRL false refusals (<=3%), zero wrong tuples;
- critical safety violations (zero observed with exact denominators);
- inability to measure real human abandonment or real-model answer quality.

Do **not** self-sign the B7o result or reuse B7n fixtures as independent evidence. **The six owner decisions remain pending:** narrowed one-company confirmed task + extra step; explicit `any_available_year`; XBRL missing-fact abstention; mode activation; approved workflow scoring policy; uncited-prose policy. The seventh UX policy proposal is to allow editable prefilled identity/year suggestions **without** considering them confirmed selections. No owner approval is implied by executing B7n.

**Final response expected from Claude Code:** concise repair verdict (P0/P1/regression), exact safety and usability numerators/denominators, tests and smoke actually run, output/UI before/after examples without sensitive data, detailed modified/new paths, integrity/protected-data/Git counters, unresolved risks and owner decisions, and a B7o independent-review handoff. Do not substitute a plan for implementation.

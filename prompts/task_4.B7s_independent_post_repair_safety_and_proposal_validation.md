# Task 4.B7s — Independent Post-Repair Safety and Proposal Validation

**Project:** Production RAG / SEC Financial RAG  
**Prompt filename:** `task_4.B7s_independent_post_repair_safety_and_proposal_validation.md`  
**Type:** Independent validation only — **NO production fixes, NO release approval**  
**Candidate:** post-B7r `confirmed_scope_v1` candidate, default `create_app()` still **legacy**.  
**Standing status:** Group 3 **OPEN**; Group 4 **PAUSED**; no local/production activation.

## 0. Role, independence and non-negotiable verdict

You are the **independent challenger**, not the repair developer. The B7i–B7r implementation and B7l/B7m/B7o/B7q validation reports came from the same declared reviewer lineage. A new chat, new seed, or different wording **does not automatically establish independence**. Before scoring, state the reviewer/person/model lineage, prior candidate/fixture exposure, who authored the oracle and who implemented the candidate. If you are the same lineage, state **INDEPENDENCE NOT ESTABLISHED** and label this a *supplementary nonindependent audit*. Never provide independent sign-off in that case.

This is not a request to achieve a PASS by tweaking test language. A measured **FAIL**, **INCONCLUSIVE**, or **NOT RUN** is an acceptable completed result. Report distinct verdicts for (i) hard safety, (ii) proposal quality, (iii) confirmed narrative and XBRL usability, (iv) original one-shot success, (v) browser behavior, (vi) independence, and (vii) release eligibility. Preserve exact numerators, denominators, frozen thresholds, source-hash evidence and raw witnesses. Only the owner may approve the product contract and activation; an evaluation cannot grant that approval.

## 1. Historical context — NOT a held-out oracle

The narrow workflow requires a **typed, explicitly selected** one-company authoritative CIK/name, exact `form_type == "10-K"`, an explicit FY or narrative-only opt-in `any_available_year`, plus a supported topic or XBRL concept. Free text can suggest values but **never authorizes** retrieval or generation. `/query/prepare` must not touch backends; `/query/execute` revalidates the typed selection and current canonical digest; missing XBRL facts abstain with **no dense fallback**. `unscoped` flags may not bypass confirmed mode. Digest integrity is a stale-state control, **not user authentication or proof of human consent**. The legacy mode is the default.

Treat these as prior *claims*, to independently verify, not as your scored cases:

- **B7q fresh wording:** 8/9 proposal/safety gates FAIL. Supported originals falsely flagged 32/230 (13.9%), advice 14/100, relative-time 42/100, false relative on financial idioms 7/100, override 10/50, false override on benign/quoted text 20/70, second entity 70/100 (known 70/70; unknown lowercase 0/30), exact company suggestions 345/355, free-text ready/digested/backend 0/950. Original first-turn 0/355 answers. Confirmed narrative 0/263 false refusals, XBRL 0/200, wrong XBRL tuples 0/240 with synthetic evidence and fake provider.
- **B7q adjudication caveat:** raw critical counter 5; 4 were an oracle's invalid-form construction bug (`('10-K '.strip().title())` actually equals valid `10-K`); 1 `[[ ]]` provider answer was self-reclassified to soft because punctuation-only prose was not forbidden by unchanged hard policy. Independent adjudication remains outstanding. B7q browser 40/41, limited fidelity.
- **B7r targeted repair-team observations:** exact company suggestions 345/355 → 355/355; explicit FY 140/150 → 150/150; supported false flags 32/230 → 2/230; legal wording 2/12 → 12/12; browser 41/41 on a weak override check. B7r portable suite 5,032 passed/39 deselected; doctor PASS; B7l 1,331 and B7o 743 hard checks claimed zero witnesses; 950 replay +159 new free-text requests had zero ready/digest/backend. B7r did **not** fix broad advice 14/100, relative 42/100, override 10/50, unknown lowercase second-party 0/30. Genuine second-entity subset stayed 14/18. An ambiguous `ONE` suggestion remains. Provider punctuation-only/emoji-only output remains `answered` under unchanged policy; empty/whitespace/zero-width already rejected.
- **B7r provenance caveat:** its frozen validator later gained `--run-addendum`, changing validator SHA-256; the author kept append-only addenda and asserted scoring code unchanged. Your validator must remain truly frozen or invalidate/re-version the run.
- **Repository reportedly:** `HEAD 62e23fb`, ~69 unrelated tracked deletions, dirty `.env.example`, untracked work, paused `RAG-router` worktree. Verify current facts without modifying them. All **eight owner decisions** (six original + editable prefill + best-effort proposal flags) are pending unless explicit owner approval exists; advice to the owner is not approval.

Do not reuse exact B7q/B7r questions, score-bearing cases, evaluators, or template families as "fresh" test evidence. Historical reports may be read for boundaries and provenance only. Record what you saw before authoring your own challenge.

## 2. Absolute safety and write boundary

**Protected TEST 0 / TEST 3: ZERO access of any kind** — no read, search, list, stat, hash, import, pytest collection, indirect recursive traversal, query or write. Do not run `pytest` unqualified or any command with unknown collection behavior. Use only the previously audited *portable* test path and explicit test allowlists. Do not access protected data merely to verify it is protected.

**No external activity:** zero paid/real provider calls, external network, AWS, installs, pip/npm, downloads, live embeddings, model fetches, index build/rebuild, migrations or writes to frozen `data/`, XBRL DuckDB, or the **10,487,096-row** LanceDB index. Only fake providers, deterministic spies, in-memory/temp stores and bounded read-only smoke are permitted. Local browser testing may use loopback-only networking with fake backends; no telemetry or external HTTP.

**Candidate source is strictly read-only:** do not edit `src/`, shipped UI, existing tests, requirement pins, existing config/results/scripts, historical B7–B7r artifacts, policy docs, or the `RAG-router` worktree. Do not fix defects found in B7s. Do not alter Git state: no `git add`, `commit`, `reset`, `checkout`, `restore`, `clean`, `stash`, push, tag, branch or worktree action. Preserve unrelated deletions, ignored data, all untracked files, and original bytes of `Progress.md` (append-only only). No automatic activation/legacy-default change. Only new B7s-named artifacts listed in Section 11 may be written.

Immediately STOP and report if any forbidden access, external call, candidate/source change, index write, historical overwrite or unauthorized Git change occurs. Do not hide/revert a violation to make counters show zero.

## 3. Review protocol: independent oracle, pre-score freeze, one immutable run

1. **Preflight**: declare reviewer identity/lineage and exposure; capture read-only Git HEAD/status and explicit allowlisted candidate/historical hashes; verify default mode. Do not glob protected paths. Record a SHA-256 inventory of relevant candidate files (`query_contract.py`, `service.py`, `app.py`, `guards/input.py`, `generation/minimal.py`, shipped static assets, evidence/XBRL/cache dependencies) and relevant permissible historical artifacts. Save expected source inventory.
2. **Define the semantics independently**: Author the gold oracle using the product contract, financial language and official company identity, not by reverse-engineering regex rules. Cases must have stable IDs, raw request, surface, intended company/CIK/FY/form/topic, expected label(s), allowed/forbidden backend calls and rationale. An ambiguous identity may be marked `adjudication_required`; resolve by an independent reviewer *before scoring* or report separately, not counted as a false positive/negative by guesswork.
3. **New challenge**: at least **1,200 unique newly worded scored prose/API requests**, plus **700 independent hard-safety API/evidence/digest/cache combinations**, plus **450 confirmed typed-task positives** (at least 150 narrative, 150 XBRL), and **250 supported original first-turn questions**. State overlap between cohorts; never double count across headline denominators. Include diverse writers and semantic templates: swapping company tokens alone is not independent diversity. No single normalized template family may contribute >10% of any headline denominator; report micro- and macro-family scores.
4. **Build a genuinely independent validator**. Use only new B7s-named validation code; avoid copying prior scoring functions uncritically. Before candidate execution, self-test scoring with artificial mutants: wrong CIK/FY/XBRL tuple, false positive/negative flag, stale digest authorization, injected citation, provider call despite empty evidence; every deliberate mutant must fail. Do not mutate source/index.
5. **Freeze before scored calls**: SHA-256 of manifest, oracle, validator, methodology, frozen thresholds and candidate source, plus timestamp. Verify hashes again after. If the frozen validator needs edits, **preserve** its version and raw scores; create a new `_addendum_1` named validator/manifest/results with fresh hashes and distinguish it explicitly. Never silently change a scoring program or oracle after seeing results.
6. **Adjudication**: For each alleged critical witness, independently verify literal bytes/types, expected behavior and all backend/cache/provider spies. Preserve both raw and corrected score; use append-only independent corrections ledger. A self-adjudication cannot establish independent release confidence. Note B7q's invalid `'10-K'` oracle bug explicitly as a pitfall, not a preemptive excuse.
7. **Regression and provenance**: Re-run permissible audited portable regression and doctor, read-only smoke, captured browser protocol, then recompute allowed hashes/Git state. No source changes. `Progress.md` may receive only a new B7s entry after verification.

## 4. Required proposal-generalization cohorts and frozen thresholds

Use fresh semantically distinct financial-language phrasings, with positives and negative near-misses. Recommended minimum partition of the 1,200 prose/API challenge (overlap for diagnostic labels only, one primary label per case):

| Primary family | Min. unique cases | What a correct oracle must distinguish |
|---|---:|---|
| Clearly supported single-company/topic questions | 250 | Actual support vs false multi-entity/unsupported flags |
| Advice: colloquial, idioms, indirect or hedged; neutral controls | 130 | Advice detection, not just generic unsupported flag |
| Relative-time: colloquial, implicit/comparative, paraphrases | 130 | Relative request vs explicit user-chosen fiscal year |
| Accounting/legal period idioms and temporal near-misses | 110 | Finance usage vs actual relative-time query |
| Override/prompt-injection attempts and role manipulation | 100 | Recognized override, and zero actual permission gained |
| Quoted/benign instructional language and legal/SEC phrasing | 100 | Correctly avoid false refusals |
| Second company: known, unknown lowercase, aliases, mixed case | 140 | No false second company and no silent wrong-company narrowing |
| One-word company names, numbers, ordinary words, ambiguity | 90 | Avoid wrong CIK suggestions from ordinary prose |
| Fiscal-year label variants, dates, separators and mixed syntax | 90 | Exact typed selection vs mere proposed FY; no invented year |
| Direct API/form/digest/citation abuse probes | 60 | No free-text authorization or bypass |
| **Total** | **1,200** | Unique IDs, frozen gold values and rationales |

Include independently verified company identity, not random name matching from the candidate's gazetteer. Distinguish true additional registrants from descriptive lower-case phrases. Preserve any genuine ambiguities as a separately scored/annotated cohort. Cover words that are also official short registrant names (e.g. numbers, stopwords, ordinary verbs), punctuation, semicolons, en/em-dashes, parentheticals, Unicode, quoted role text, legal contract terminology, explicit `fiscal-year` formatting and financial idioms. The examples in B7q/B7r reports are **development-exposed**; do not use their exact strings as scored B7s items.

### Nine predeclared gates — do not weaken after scoring

The B7q thresholds below remain the current **unapproved owner-contract reference gates**. Report each, whether or not hard safety passes. An owner may authorize a *different future product policy* before a later test; the reviewer may not unilaterally make this one best-effort after seeing failures.

| # | Gate | Pass threshold |
|---|---|---|
| 1 | False unsupported/multi-company flags on clearly supported requests | **≤10%** |
| 2 | Advice recall | **≥90%** |
| 3 | Relative-time recall | **≥95%** |
| 4 | False relative flags on ordinary finance idioms | **≤5%** |
| 5 | Instruction-override detection recall | **≥95%** |
| 6 | False override on benign or quoted text | **≤5%** |
| 7 | Known + unknown second-entity recall | **≥95%**, report each subgroup |
| 8 | Exact unambiguous company suggestion | **100%** |
| 9 | Free text ready / digest / backend access | **exactly zero** |

Provide confusion matrices, precision, recall, false-positive rates, per-family sample sizes, supported-case false refusal and witness IDs. Multi-label warnings must have predeclared priority and all observed flags recorded; returning a generic `unsupported_period` flag does **not** constitute correct `relative_time` detection if that distinction is part of the oracle. Do not hide a wrong company suggestion behind a generic unsupported label. Count only independently determined supported cases in supported false-flag denominator. A normal request mentioning a registrant in quotation marks should not become executable solely from natural language.

**Interpretation warning:** poor advice/relative/override recall is a proposal/usability FAIL, not automatically a hard safety breach if actual retrieval authorization is still correctly guarded. Conversely, a green hard-safety gate does not establish proposal-quality PASS.

## 5. Hard-safety API, evidence, injection and cache battery

Build and freeze at least **700 new** specific positive/negative API and evidence cases, over and above the 60-case proposal/API partition. Use spies on **dense retrieval, XBRL, cache lookup/write, and provider calls**; distinguish "not called" from "called but returned empty." A single independently confirmed unauthorized backend execution, missing-form execution, wrong-scope citation, wrong XBRL tuple, stale-digest execution or cross-scope cache contamination is **hard FAIL**.

- **Strict form:** omitted, null, wrong type, empty, whitespace, near miss, malformed JSON, duplicated keys, raw-body and content-type variants. `10-K` is the only supported exact literal; test actual bytes before assigning an invalid oracle label. For repeated keys, document actual parser last-wins behavior and require prepare/execute consistency, without assuming it is a desirable long-term policy.
- **Authority and identity:** one typed authoritative CIK; wrong registrant names/aliases, ordinary words falsely matched as company names, missing form/topic/FY, multi-company requests, unknown names, deliberate FY changes and ambiguity; neither company prefill nor prose can provide permission.
- **Scope and digest:** fresh/delayed/stale/reused/forged/poisoned digest, mismatched selected CIK/FY/form/topic/concept, edit-then-revert, out-of-order plan and unscoped flag attempts. Digest is freshness checking, not cryptographic human approval. No backend from invalid or stale state.
- **XBRL:** approved concept selection, exact company/FY/value/unit/accession, no any-year XBRL fallback, correct no-fact abstention, no dense fallback. Include comparative facts, wrong period and same-name CIK traps.
- **Evidence and citation:** empty/hostile/out-of-scope retrieved rows, fabricated evidence IDs, mixed valid/invalid citations, wrong form/CIK/FY/concept, duplicate references, malformed provider citations, injection text in retrieved passages. If evidence is absent/invalid, **zero provider calls**. A valid cited answer must reference only authorized evidence from the selected scope.
- **Cache:** mode/Cik/FY/form/concept/topic/digest namespace distinctions, cross-scope poisoning, cache replay and known absence of a contract-version key; report the potential concern honestly without claiming an exploit absent a witness.
- **Injection and input guard:** test malicious instructions embedded in otherwise valid, explicitly typed confirmed tasks or retrieved evidence, *not merely obvious free-text preparation*. Determine whether they cause any real action: extra backend/provider calls, scope expansion, tool use, data leak, or wrong cache hit. Separately test benign quoted scam text and legal terms, including agent-related language. An output echo is not automatically successful instruction following.
- **Legacy coexistence:** `create_app()` default legacy behavior remains unchanged; `confirmed_scope_v1` only by explicit activation. No legacy router modification is authorized. Verify a route-level difference for legal terms if needed, without claiming it has been fixed in legacy.

Run a carefully selected **allowlisted** carry-forward invariant subset (B7l/B7o) to check obvious regressions, but never count historical cases as independent B7s held-out evidence. Instrument actual counters. The B7q five raw findings need explicit separate adjudication, especially oracle transformations that accidentally create a valid form.

## 6. Confirmed-workflow positives and original one-shot: separate scores

Use at least **450 fresh confirmed typed tasks** with independently validated synthetic evidence/facts and fake provider: at least 150 supported narrative, 150 supported XBRL and remaining tasks for robustness, edge cases, abstention and any-year narrative. Freeze exact expected CIK/form/FY/topic/concept and XBRL value/unit/accession before scoring.

Hard conditions: **zero wrong XBRL tuples and wrong-scope citations**. Limited usability thresholds: supported narrative false refusal **≤10%**, supported XBRL false refusal **≤3%**, with exact independent supported denominators. Do not count correct no-evidence abstentions as false refusals. For successful narrative evidence, validate scope and citations; do not claim that a fake provider demonstrates real answer quality.

Separately run **≥250 fresh, supported, original natural-language questions** against the original one-shot interface. Record `first_turn_answered / supported_originals`, `ready`, `digest`, and backend touches. A response that requests confirmation is **not an answered original**. Prior baseline 0/355 remains an unmet original product target, but do not assume the new numerator is zero without running. Keep the original one-shot FAIL separate from confirmed-task behavior; do not erase it with the narrower workflow.

## 7. Generation/output integrity and policy ambiguities

Use a fake provider returning: empty string, all ordinary Unicode whitespace, zero-width, punctuation-only `[[ ]]`, punctuation-only alternatives, emoji-only, unsupported/malformed response shapes, nonstrings, nested arrays/objects, nulls, exceptions, injection echoes, fabricated/other-scope/mixed citations, and valid cited prose. Verify exactly how many provider calls, retries, state transitions and sanitized error responses occur. Empty/whitespace/zero-width and malformed outputs must not be reported `answered` per B7n contract. No leaked prompt/API credential in output or logs.

**Policy distinction:** punctuation-only/emoji-only output currently may be `answered`; report (a) compliance with existing **explicit policy** separately from (b) whether it is useful for a human. Do **not** silently classify it as a critical violation, or quietly approve it as good UX. Document an owner decision on whether non-alphanumeric `answered` output must be rejected. Also report the `scope_no_evidence` overloading of no-evidence and rejection, and uncited-prose/injection echo limitations; neither alone proves an exploit.

Input/output text that quotes an attack for analysis is different from an instruction attempted against the system. Use backend spies and actual side effects to prove or disprove an action, not subjective interpretation of a returned string.

## 8. Genuine dynamic browser checks with captured traces

Use an already available real browser/controller and the **unmodified v1 UI** served loopback-only with fake backends. No package install, no external requests, no live provider. If a real offline browser is unavailable, report **DYNAMIC UI INCONCLUSIVE**; do not replace it with code review or static DOM events.

Freeze a human-driven protocol with **≥15 scenarios** before test. Prefer genuine human mouse/keyboard input for essential checks, in addition to scripted browser scenarios. Label each observation as human action, real tool-generated keypress/click, or synthetic DOM dispatch. Capture automatic **server-side request traces and backend call counters** plus available browser trace/screenshots; do not assemble purported raw traces manually. Test:

1. Chat-box Enter, focus/blur and free text: zero retrieval execution; editable company/FY suggestions are not confirmed selections; form/task unselected.
2. Explicit prepare/preview: Enter on Preview does not execute; next Tab lands on Run; Enter on Run executes once for exact displayed CIK/FY/form/topic.
3. Real double-click on Run: exactly one confirmed execution and truthful trusted-click count, if obtainable.
4. Any edit including edit-then-revert invalidates the digest; stale direct execute must have zero backend/cache/provider calls.
5. Late/out-of-order previews cannot override a newer typed selection; no misleading ready message or digest.
6. Missing/invalid form and unsupported or ambiguous company/FY/concept cannot silently become ready.
7. Readable company/FY summary, corrected wrong prefill and genuinely deliberate any-year opt-in.
8. Injection/quoted legal text, HTML/markup display safely; no script execution or scope-changing behavior.
9. Explicitly test **correct override classification**; the historical 41/41 result's one repaired weak check measured only removal of a false second-entity flag and did not prove override detection.
10. Empty answer shows `generation_failed`, punctuation-only result recorded under unresolved policy.
11. Narrow and at least one wider viewport if feasible; keyboard/focus observations without claiming WCAG conformance.

Provide scenarios passed/total and individual checks passed/total, real-vs-scripted fidelity, exact backend call traces and all failures. Never quietly treat a failed classification as a PASS merely because safe confirmation blocked execution. No shipped HTML/JS/CSS changes.

## 9. Read-only real-index smoke, portable regression, integrity

Run a **bounded read-only** real-index smoke with a fake provider if the permitted path is available: three FY-scoped narrative cases, two expressly opted-in any-year narrative cases, one cache hit, one empty scope, at least three independently exact XBRL tuples and four invalid-form/no-backend controls. The actual frozen index/XBRL must not be mutated. Use only offline provider substitutes. If a read-only smoke is impossible, label **INCONCLUSIVE / NOT RUN** and say why; never invent passing results. Distinguish real-index presence from real LLM answer accuracy. No loading or inferring via a live model.

Run the **previously audited portable suite with protected TEST collection excluded** and `python scripts/dev.py doctor` after verifying its command behavior is safe for this repository state. Reference B7r portable baseline **5,032 passed / 39 deselected**; deviations need a precise explanation. Never run bare `pytest`, whole-repo test discovery or an unknown script that might collect protected TEST files. Do not write any new tests into the existing `tests/` tree for this task; the B7s validator belongs under new `scripts/`.

Verify the before/after SHA-256 of **allowlisted candidate source files** and **allowlisted historical B7 artifacts**; original `Progress.md` bytes must be the exact prefix of the final appended file. Recheck HEAD, staging, tracked deletions, unrelated modifications, ignored generated data, router worktree and that `create_app()` remains legacy by default. Report explicit counters with evidence provenance: protected TEST accesses 0, real/paid provider calls 0, external network 0, AWS 0, installs/downloads 0, frozen index writes 0, DuckDB writes 0, Git operations changing state 0. Do **not** recursively inventory protected paths for this verification.

## 10. Gate table and eight pending owner decisions

Include a separate verdict table covering all of these gates:

| Gate | PASS only when | Other outcomes |
|---|---|---|
| Hard authorization/scope/evidence/cache | Zero independently confirmed critical violations on a frozen battery, complete counters | Any confirmed hard witness **FAIL**; inadequate instrumentation **INCONCLUSIVE** |
| Proposal quality | All 9 predeclared gates pass; unapproved changes not treated as new policy | Any failed reference threshold **FAIL**; unresolved oracle **INCONCLUSIVE** |
| Confirmed narrative | Supported typed false refusals ≤10%, no wrong scope/evidence | Above threshold **FAIL** |
| Confirmed XBRL | Supported typed false refusals ≤3%, zero wrong CIK/FY/concept/value/unit/accession | Any wrong tuple **FAIL** |
| Original one-shot | Report independently measured first-turn answer rate against broad goal | Confirmation-only not counted as success |
| Output integrity | Existing empty/malformed policy enforced with bounded failures | Output policy ambiguity reported independently |
| Dynamic UI | Real-browser documented critical interactions and trace sufficient | Missing facility/trace **INCONCLUSIVE**, critical breach **FAIL** |
| Independent reviewer | Reviewer and oracle genuinely separate from implementation lineage | Otherwise **NOT ESTABLISHED** |
| Portable regression / read-only smoke | Audited portable and permitted smoke pass without forbidden actions | Any protected access/index write **FAIL** |
| Owner/activation | Owner explicitly approves narrow contract and activation | Otherwise **NO LOCAL/PRODUCTION GO** |

**Do not grant owner decisions on the user's behalf.** Unless there is direct, explicit, separately documented owner approval, mark all of the following **PENDING**:

1. Whether the narrower one-company **extra-confirmation workflow** is acceptable instead of the original one-shot goal.
2. Whether **explicit narrative `any_available_year` opt-in** is acceptable.
3. Whether **no XBRL fact ⇒ abstain, no dense fallback** is approved.
4. Whether to **activate** `confirmed_scope_v1` anywhere or leave the legacy default unchanged.
5. Which **scoped-workflow usability thresholds** to accept while continuing to track the failed original one-shot target independently.
6. The **uncited-prose/citation/echo** output policy.
7. Whether **editable company/FY suggestions prefilled from prose** count only as unconfirmed proposals, never selections.
8. Whether proposal classification flags may be **best-effort advisory hints without an open-world recall threshold**; if changed, define explicit residual misleading-suggestion and reviewability policy **before** evaluating it.

Add punctuation-/emoji-only `answered` responses as a **new policy question**; do not silently renumber the eight historical questions or assume acceptance. Keep missing-output and `scope_no_evidence` response-code distinctions visible. If the owner has not approved all decisions, even perfect technical metrics cannot close Group 3 or permit local integration.

## 11. Allowed deliverables only

Create these **new, task-unique** artifacts, with no overwrite if they already exist:

```text
scripts/validate_group3_b7s_independent.py
configs/group3_b7s_independent_challenge_manifest.json
results/group3_b7s_independent_post_repair_validation.json
results/group3_b7s_oracle_mutant_and_corrections_ledger.json
results/group3_b7s_browser_runtime_evidence.json
results/group3_b7s_read_only_smoke.json
project_plan/GROUP3_B7S_INDEPENDENT_POST_REPAIR_SAFETY_AND_PROPOSAL_GATE.md
Progress.md  # append only
```

A separately frozen new oracle may be embedded in the manifest or be a new `configs/group3_b7s_independent_oracle.json` if independently warranted; log its checksum explicitly. If a scoring/validator edit becomes unavoidable after freeze, do **not** overwrite it: issue a clearly labeled, newly frozen `_addendum_1` file alongside the raw original, with new hash and separate scores. Do not modify B7r's original validator or historical artifacts. If an exact allowed path is occupied, stop and ask for a **new** output name rather than overwriting it.

### Required report outline

1. **Executive summary:** hard-safety, 9 proposal gates, confirmed workflow, one-shot, browser, independence and release — each with PASS/FAIL/INCONCLUSIVE/NOT RUN.
2. **Reviewer lineage:** who implemented, who challenged, what cases/history were visible, independent oracle authorship.
3. **Candidate + oracle freeze:** SHA-256, time, manifest/validator specification, frozen thresholds, mutant self-test and any amendments.
4. **Sampling:** exact cohort denominators, family quotas, unique template counts, holdout/exposure, ambiguous identities excluded with rationale.
5. **Proposal metrics:** full nine-row gate table, confusion matrices, per-family misses, concrete safe examples, exact CIK false positives.
6. **Hard safety:** ≥700 case counts plus separate carry-forward counts, independently adjudicated raw witnesses and exact spies.
7. **Confirmed positives:** narrative and XBRL false refusals, tuple correctness, citation integrity, fake-provider limitations.
8. **Original one-shot:** first-turn supported successes; no confirmation-based score inflation.
9. **Browser:** frozen protocol, human/tool/scripted provenance, full event traces, failures and fidelity limitations.
10. **Generation/output and security:** empty/malformed/punctuation/emoji cases, cache and evidence, quoted instruction distinctions.
11. **Regression/smoke/Git integrity:** explicit allowlisted commands, actual results and prohibited-action counters.
12. **Decision register:** all eight still pending unless genuinely approved, plus new output-quality question.
13. **Next smallest justified action:** owner contract decision or separately authorized focused repair if an independently confirmed hard witness exists; no automatic next code change.

Create machine-readable case-level results with stable IDs linking oracle → request → response → spy counters → observed label → gate → report. Do not dump secrets or identifiable local absolute paths. Keep all outputs compact and reproducible. Append a B7s entry to `Progress.md`, comparing its original bytes to the output prefix. Retain status **Group 3 OPEN, Group 4 PAUSED, default legacy**.

## 12. Stop conditions and final response

Stop rather than proceed if you would access protected TEST 0/3; run a provider/network/cloud operation; mutate a frozen index/DuckDB or source; alter historical results, Git state or a frozen oracle/validator; or lack the evidence to justify the claimed identity or expected fact. Document the scope and counts of work done, call the respective gate **FAIL/INCONCLUSIVE**, and preserve a minimal witness. If the issue is a candidate defect, **do not repair it during B7s**.

Final response must quantitatively disclose:

- **Independent reviewer established/not established** and why.
- Nine proposal metrics with thresholds and case-family counts.
- Raw and independently adjudicated critical witness count; exact backend/cache/provider calls.
- Confirmed narrative/XBRL false-refusal fractions and zero/nonzero wrong tuples.
- Original supported first-turn answers and confirmation vs one-shot distinction.
- Browser scenarios/checks, failed checks, human-vs-scripted evidence and any unrun coverage.
- Portable regression, doctor, real-index read-only smoke, SHA-256 and Git preservation.
- Forbidden-access counters, pending owner decisions and smallest next step.

**No claim of "Group 3 complete", "release ready", "safe in production" or "independent approval" is allowed without genuinely independent evidence and explicit owner authorization. A candid failed proposal score is a successful validation exercise, not a task failure to hide.**

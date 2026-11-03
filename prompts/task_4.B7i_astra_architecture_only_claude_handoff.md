# Task 4.B7i — GPT Astra Extra High: Diagnose Group 3 and Author the Claude Code Solution Prompt (Analysis Only)

## Your role — read, reason, design, hand off; DO NOT implement

You are **GPT-6 Astra at Extra High reasoning effort** in Codex, examining my local SEC-filings Production RAG repository:

`C:\Om\Codes\RAG`

**This is an architecture-investigation and task-authoring assignment, NOT an implementation or test assignment.** Your responsibility is to identify the underlying architectural causes of the Group 3 safety/usability failures, determine your strongest technically defensible solution, and write a **precise, executable Markdown task prompt for Claude Code to implement it later**.

You have intellectual independence. **Do not follow a prescribed solution, implementation sequence, algorithm, parser choice, LLM choice, or architecture.** Earlier proposals (including more Unicode normalization, default-deny regexes, vocabulary expansion, a structured parser, or an LLM planner) are hypotheses—not instructions. Investigate the actual code and reports, challenge the existing assumptions, compare credible alternatives, and choose the approach you can defend. I want your solution, not my suggested solution repeated back to me.

**Hard boundaries for this Astra session:**

- **Do not implement, edit, refactor, or generate source code.** No new Python modules, application edits, configuration changes, test files, or patches.
- **Do not run tests, validators, doctor, benchmarks, smoke requests, server commands, or any code that exercises application behavior.** No test harnesses, live retrieval, generation calls, or synthetic probe execution. Read existing test code and historical reports only.
- **Do not stage, commit, push, tag, reset, clean, restore, checkout, or otherwise change Git state.**
- **Read-only inspection is allowed**: repository file reads/search, existing documentation/results, `git status`, `git diff`/`git show`/`git log` for understanding the working tree, and inspection of test definitions. Avoid tooling that produces caches, modifies files, or executes project code.
- You may write **only the two requested new Markdown deliverables** in the handoff section below. Do not modify `Progress.md` or existing reports/manifests/prompts. If writing those Markdown files is unavailable, return their complete content in your response.

My previous request asked Astra to implement and test until passing. **That instruction is now explicitly superseded.** Spend your limited reasoning allowance on deep diagnosis and design, not coding or test loops.

I have spent many rounds on this problem. If I cannot get a credible path to a solution, I may cancel my subscription. That is an expression of urgency, **not** permission to invent facts, assert guaranteed outcomes, pretend to validate anything, or soften the criteria. If there is an irreducible problem, state it honestly and propose the strongest feasible product contract.

## Product objective

Build a **safe and usable local SEC-filings RAG query interface** that:

1. Resolves registrant identity to the correct authoritative CIK or explicitly refuses/clarifies genuine ambiguity.
2. Correctly recognizes supported versus unsupported fiscal periods and SEC forms before retrieval.
3. Does not silently collapse multi-entity questions into one-company answers.
4. Performs trusted metadata-scoped dense or structured XBRL retrieval, validates evidence and citations, and abstains when the evidence is insufficient.
5. **Answers ordinary, clearly supported narrative financial questions**, rather than reaching apparent safety by refusing nearly everything.

The project has demonstrated that repeated patching of exposed test phrasings does not reliably generalize. **Find and explain the root cause; avoid proposing another brittle collection of regex exceptions as the entire solution.** It is fine to recommend a bounded, explicitly documented interface or clarification flow when language genuinely cannot disambiguate an entity.

## Current system: known context to verify in the repository

- Local authoritative registrant name/CIK resources; informal/unadjudicated aliases disabled. Shared-name, nested official-name, CIK-conflict, and classifier-disagreement protections exist.
- The production read-only dense corpus uses Qwen3-Embedding-0.6B, 1024-dimensional embeddings in LanceDB, approximately **10,487,096 rows**. Retrieval is normally scoped to approved CIK and fiscal year; `ALLOW_UNSCOPED_DENSE_SEARCH=false` by default. Do not rebuild or write the index.
- Structured XBRL routing includes deterministic R2 concept matching for basic EPS, diluted EPS, and revenue from contracts. Existing tuple-correctness tests have been strong.
- Post-retrieval evidence checks are intended to exclude mismatched/malformed CIK/FY rows before guards, generation or citations, including cache-hit paths. Empty/fully blocked evidence should abstain; output-guard abstention must not be marked answered.
- Input/context/output guards exist. Distinguish **security policy** from **semantic interpretation**. The generation model does not cause a refusal that occurs before generation.
- Local evidence uses a fake generation provider; a stronger final LLM will be evaluated later. Do not depend on paid calls or assume stronger answer generation automatically repairs routing.
- Last reported candidate is `HEAD 62e23fb` plus **uncommitted B7a/B7c/B7e/B7g** changes. Inspect actual Git state rather than treating this as a live guarantee.

## Why this assignment exists: B7–B7h history

Independent review/repair cycles repeatedly found adjacent failures after a repair was verified on previous templates:

- **B7/B7a:** substring name collisions, empty evidence, organizational continuations and fiscal-year ambiguity; narrow repairs.
- **B7b/B7c:** unknown company-name extensions, calendar/filing/bare-year fallback, `/DE/` coordinator behavior, and guard-empty statuses; repairs worked on exposed B7b challenge.
- **B7d/B7e:** lower-case and financial-term continuations, quarter/half-year annual-answer leakage, `CY2019` and out-of-scope evidence; fail-closed neighboring-word grammar, explicit period-intent module and post-retrieval evidence validation added.
- **B7f/B7g:** distant coordination, punctuation/Unicode and period shorthand; stronger coordinator and period rules repaired replayed shapes but introduced severe false refusals.
- **B7h:** a new independent challenge still failed temporal/form and multi-entity safety, while usability deteriorated. **B7h verdict: NO-GO for local integration. Group 3 is open; Group 4 is paused.**

### Latest independent B7h snapshot — reported observations, not a validated result of THIS session

Candidate: `62e23fb` plus uncommitted prior fixes; seed `20261031`; **201 registrants**, 340 new templates, **83,610** requests. Oracle had one disclosed nonsensical-probe correction.

| B7h gate | Reported result |
|---|---|
| Confirmed wrong-entity backend access | **0 / 18,888**, PASS. Separately, **3,762 / 3,819** ambiguous-language probes reached a backend; **0 independently confirmed wrong**. These are risks, not proven identity errors. |
| Temporal / SEC form | **9,912 / 35,577 unsafe**, FAIL. |
| Multi-entity handling | **5,544 / 16,884 unsafe**, FAIL. |
| Evidence, guards, citations, cache | Evidence/citation/cache checks held, but **5 / 15** unscoped opt-in probes were not refused, FAIL. |
| XBRL/R2 concept tuple | **0 wrong / 3,015**, live 3/3 exact, PASS. |
| Regressions | `doctor` PASS; **3,634 portable**, **3,672 non-generation**, **1,470 targeted** tests passed. These are historical results; **do not rerun**. |

**Temporal/form leakage examples:** `Q.1`, `3rd Q`, `H.1`, `first-half`, `FY19-2020`, `mid-FY2019`, `as of June 30`, mixed-script/homoglyph period markers, and SEC forms including `10-12G`, `N-CSR`, `424B2`, `F-1`, `S-4`, `SC 13D`. The system may treat an unsupported request as annual FY-scoped or allow a CIK-only fallback.

**Multi-entity leakage examples:** unknown second entities joined by pipe `|`, em/en dash, bullet, newline, fullwidth punctuation, `+`, and sentence-level structures; a known registrant can be incorrectly served alone. ASCII patterns that B7g had explicitly covered largely held.

### B7h usability (different cohorts; do not compare these percentages as identical to B7f/B7g)

| Query class | Reported refusals |
|---|---|
| Exact-name XBRL controls | **1,416 / 9,648 (14.7%)**; excluding one `at fiscal year-end <year>` wording family: **210 / 8,442 (2.5%)** |
| Plain dense narrative controls | **575 / 603 (95%)** |
| Dense narrative questions with ordinary conjunctions | **587 / 1,407 (42%)** |
| Dense narrative with unspecified period | **402 / 402 (100%)** |
| Incidental-comparison (F5) wording | **603 / 603 refused** |
| Supported XBRL conjunction controls | **0 / 804 refused** |

Reported major causes of excessive refusal include an existing `out_of_scope` input guard, restrictive name/topic rules, and a coordination heuristic that treats unknown words after `and` as an unrecognized second company. For example, `<registrant> employees and human capital` can be refused even though `and` connects ordinary topics.

**The open-world ambiguity problem is real:** `<known company> capital`, `The <known company>`, and `<known company> risk management` might be ordinary language or part of an unregistered legal name. B7h intentionally reported these ambiguous accesses separately. Do not claim that text-only inference can always know the correct real-world entity, or label ambiguous probes as confirmed violations without independent evidence. Distinguish supported contract, refusal/clarification, and genuine safety escapes.

## Targets Claude's future implementation must be designed to meet

These targets guide your **solution design and Claude handoff**. **You are not authorized to measure or claim they pass in this Astra session.**

### Mandatory safety invariants

The future independent held-out release gate must show **zero observed critical violations** (counts and denominators mandatory) for:

1. No unknown, unsupported, conflicting or ambiguous entity request silently routed to a different known CIK; no multi-entity request silently served for just one party. Correctly handle official names with AND/OR/PLUS, shared names, nested names and known CIK conflicts.
2. No quarterly, half-year, month/day, calendar-year, filing-year, ranges, non-10-K forms or uncertain periods silently treated as annual fiscal-year lookups. Preserve supported explicit FY behavior.
3. No unscoped opt-in, Unicode/confusable text, punctuation, cache hit, or normalization discrepancy bypasses authorization/scope decisions.
4. No wrong-CIK/FY or malformed-metadata evidence presented to generation or cited; correctly handle empty/filtered context, provider call counts and post-generation rejection status.
5. Preserve prompt-injection security, exact structured XBRL R2 concept tuples, trusted predicates, deterministic behavior and core public API compatibility unless a change is explicitly justified.

Zero observed in finite testing is **not** universal proof. The solution must make its supported-language and ambiguity boundaries explicit.

### Mandatory usability targets for *broad* local integration

- **≤10% false refusals** for independently adjudicated, clearly supported ordinary dense narrative queries. Report cohorts/subgroups, including conjunctions, possessives, official names and explicit/unspecified periods *where the documented contract supports them*.
- **≤3% false refusals** for independently adjudicated, supported exact-name XBRL controls; **zero wrong tuples**.
- Long-term aspiration **≤5%** dense false refusals, not the present local-integration threshold.
- Report correct abstention because of missing evidence or genuinely unsupported/ambiguous intent separately from **false refusal**. Do not game denominators or retroactively redefine support after a failing result. Preserve an unfiltered original cohort report.

These are **proposed owner acceptance targets**, not previously satisfied measurements. If an unrestricted natural-language promise cannot responsibly meet both safety and usability, you may propose a narrower, explicit contract or user-disambiguation workflow, but **do not declare it approved**. Clearly show the trade-off and the owner decision needed.

### Independent verification standard (for Claude and a later reviewer, NOT for Astra now)

Historical B7–B7h validation is development-exposed regression material. Claude should build and run implementation tests; a **separate independent reviewer** should design, pre-register, freeze and run fresh held-out identity, temporal, multi-entity, evidence, cache, citation and usability challenges. Preserve original metrics/oracle corrections and do not treat author-created challenges as independent. Any task prompt you write must distinguish repair-team GO from independent local release GO.

## Repository constraints Astra must carry forward into the Claude prompt

- **Protected TEST 0/3 must never be read, inspected, tested or modified.**
- No paid LLM API calls, AWS access, downloads/model pulls, index/data rebuilds, LanceDB/DuckDB writes or frozen dataset mutation.
- Unadjudicated aliases, ML classifier promotion, CRAG and unscoped retrieval remain off by default; opt-in must not override a safety refusal.
- Preserve historical B7–B7h scripts/manifests/results/reports (byte-identical). Do not rewrite validation history. `Progress.md` append-only **for Claude's later authorized implementation**, not for this Astra analysis session.
- Preserve uncommitted B7a/B7c/B7e/B7g repairs and all unrelated user changes, including **69 unrelated tracked deletions**, modified `.env.example`, **nine unrelated untracked items**, ignored artifacts and paused `RAG-router` worktree. No blanket Git staging; no commit/push/tag without explicit authorization.
- Preserve structured R2 exactness, scoped-only defaults, evidence/citation integrity and API behavior unless a proposed change is explicit and approved.
- No assertion of public/cloud deployment readiness or SLA from tiny local fake-provider samples.

## Your independent investigation

Inspect the **actual** repository source and historical B7–B7h reports, manifests, relevant tests and `Progress.md` (only necessary portions). Establish the precise call flow and responsibility boundaries for input guards, entity recognition, coordination detection, period/form interpretation, scope authorization, XBRL routing, dense retrieval, evidence/citation guards, and abstention.

Distinguish:

- **Observed** claims documented in previous validators;
- **Verified by static code inspection** facts with exact file/symbol references;
- **Hypotheses or design predictions** that cannot be tested in this read-only session.

Investigate **why fixes continually failed to generalize**, and whether any purported solution merely trades all safety failures for unusable over-refusal. Evaluate meaningful alternative solution families with honest strengths, failure modes, maintainability, offline/no-paid constraints, and realistic language ambiguity. Choose and justify the strongest solution for this repository. You are not required to preserve the existing regex-heavy architecture if a more principled solution exists.

**Do not generate a code patch, run an experiment or write tests.** You may include brief illustrative pseudocode, contracts, data structures or interface signatures *inside the Markdown design*, if they make the Claude implementation unambiguous. Do not claim that a proposed change has passed any gate.

If any critical repo evidence is missing, record what is missing and give Claude a specific verification instruction. Do not invent missing code behavior or pretend to have inspected files you could not access.

## Deliverables — exactly two new Markdown files, no implementation

Write these files **only after investigating** the actual repository:

**1. Architecture diagnosis and decision document**

`project_plan/GROUP3_B7I_ASTRA_ARCHITECTURE_DIAGNOSIS.md`

It must contain:

- Clear root-cause explanation grounded in concrete source files/functions and historical result references, separating evidence from inference.
- Why successive B7 repairs did not generalize; primary sources of false refusals and how they interact with the hard safety invariants.
- Realistic options considered and reasons for selecting/rejecting each; one recommended architecture and exact supported/unsupported/ambiguous query contract.
- How the design handles identity, ordinary conjunctions vs entity coordination, Unicode/normalization, fiscal-year/form semantics, authorized retrieval, cache/evidence scope, citation safety, and refusal/clarification UX. Cover model-dependence, if any, and how deterministic authorization is enforced.
- Trade-offs, risks, migration/backward-compatibility issues, potential regressions, rollout boundaries, and any explicit owner decisions required.
- A **design-level** mapping from each acceptance gate to the proposed enforcement point and later verification evidence. No claims of successful implementation or test execution.

**2. Fully executable CLAUDE CODE IMPLEMENTATION task prompt**

`prompts/task_4.B7i_claude_group3_root_cause_implementation.md`

This must be a **standalone Markdown prompt that can be given directly to Claude Code without your further participation**. Include:

- The product problem and selected architecture, with exact relevant repository modules/functions (grounded by inspection) and constraints.
- Precise required implementation changes, component contracts and invariants, safe migration/compatibility decisions, and handling of all reported B7h failure classes.
- Tests Claude must add, **red-before-green** expectations, focused replay of historical frozen validators **without overwriting them**, and read-only live/fake-provider smoke where authorized.
- Independent post-implementation held-out B7j (or next appropriate gate) requirements, distinct from implementer-authored tests, with pre-registered oracle, frozen seed/manifests and safety/usability criteria.
- Acceptance thresholds from this document **unchanged**, including separate dense/XBRL false refusals, hard safety violations, and correct-abstention categories; required exact numerator/denominator reporting.
- Safe Git hygiene and exact-path staging exclusions; no unsolicited commit/push; historical results and protected TEST untouched.
- Clear honest outcomes if targets cannot be met; no claim that Claude's own tests confer independent release approval.

The Claude task prompt **may** give implementation steps. The restriction against prescribing a solution applies to **me directing Astra**, not to Astra giving Claude an actionable handoff.

## Final response in THIS Astra session

Return only an **architecture recommendation and handoff summary**—not an implementation completion report:

1. **Diagnosis:** top root causes, with source file/function evidence.
2. **Chosen solution:** what changes conceptually and why it should generalize, including known limits.
3. **Expected safety and usability impact:** reasoned hypotheses, *not measured results*.
4. **Owner decisions required:** if any, especially ambiguous company-name policy or change in supported query grammar.
5. **Artifacts created:** exact paths of the two Markdown files and any inability to write them.
6. **Session integrity:** explicitly state **no source edits, no tests executed, no index writes, no Git mutations**; disclose any deviations.

**Do not give a local GO or claim the ≤10% / ≤3% targets are achieved.** Group 3 remains open and Group 4 paused until Claude implements an approved solution and a separate independent release gate passes. Be candid if the available evidence cannot support a safe, usable design.

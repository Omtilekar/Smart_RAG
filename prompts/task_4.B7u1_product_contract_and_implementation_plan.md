# Claude Code Implementation Task — Group 3 B7u1: Product Contract, Grounded Workbench Plan, and Independent Pilot Preparation

**Status:** Authorized scope for this prompt is repository audit, contract/decision preparation, offline evaluation scaffolding, tests and documentation. **NOT** authorization for B7u2–B7u6, live integration, public exposure, model training, paid calls, human-data collection, or release.

## Mission

Read and operationalize GPT-6 Astra's Group 3 B7u research, not the older B7s/B7t patch trajectory. The principal diagnosis is a **product–metric mismatch**: the confirmed interface is an explicitly authored, reviewed filing-task executor, not an unrestricted one-turn financial Q&A assistant. The current proposal heuristics are being judged as a broad semantic understanding system, a role they cannot fulfill through more lexical patches. The preferred architecture (**Option A**) is an **explicit filing-task workbench** that reuses the strict validator and executor, with optional non-authoritative language assistance only after new independent evidence. Preserve the possibility that the owner chooses first-turn Q&A instead: that is a different product contract, not a change you may make implicitly.

Your immediate assignment is to establish an accurate repository-grounded contract and an executable, reviewable implementation sequence, prepare independent evaluation infrastructure where feasible, and **STOP at owner/policy/data gates**. Do not treat Astra's research as permission to deploy its recommendations. Report any conflict between the uploaded report and the actual working tree.

### Required source documents — read in full before changing code

1. `GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md` (especially sections 1, 3, 5–9 and ADR-B7u-01)
2. `GROUP3_B7U_EVALUATION_PROTOCOL.md` (all sections and schemas)
3. `GROUP3_B7U_EXTERNAL_RESEARCH.md` (evidence matrix and applicability limits)
4. Existing repo artifacts: `project_plan/GROUP3_B7S_INDEPENDENT_POST_REPAIR_SAFETY_AND_PROPOSAL_GATE.md`, B7s corrected/raw result and ledger, B7t prompt and any actually implemented B7t code, B1–B7r design and test artifacts, `Progress.md`, repository policies, relevant `AGENTS.md` if present.
5. Existing candidate source/API: `src/api/app.py`, `src/api/query_contract.py`, `src/api/service.py`, `src/api/dependencies.py`, `src/api/scope.py`, `src/api/period_intent.py`, `src/router/understanding.py`, `src/router/concepts.py`, `src/router/aliases.py`, `src/retrieval/{cache,production}.py`, `src/sql/xbrl_lookup.py`, `src/generation/minimal.py`, `src/guards/{input,output}.py`, `src/api/static/{app.js,index.html}`, relevant schemas and test fixtures.

**Source precedence:** actual working-tree code and current test evidence > Astra's 2026-10-28 snapshot > historical progress prose. Cite exact source locations and hashes; do not assume that `HEAD` contains the dirty B7 candidate. If the three Astra documents are not yet inside the repository, read the explicitly supplied copies and make their location/provenance clear; do not assume their repository paths.

## Phase 0 — Non-destructive preflight and factual audit

- Work ONLY in `C:\Om\Codes\RAG` main worktree. Record branch, `git rev-parse HEAD`, worktrees, porcelain status, tracked/untracked/ignored changes, and SHA-256 of the primary candidate files. Keep the old `RAG-router` worktree untouched. Do not reset, clean, restore, overwrite, bulk-stage, commit or push.
- Preserve `.env.example`, `Progress.md`, existing prompts, frozen source data, protected TEST, all B7s/B7t original manifests/ledgers, prepatch hashes and results. No alteration of historical thresholds, raw adjudications, or test populations. Never rewrite previous progress entries.
- Audit the **actual** route and startup defaults: legacy `/query` versus opt-in confirmed `/query/prepare` and `/query/execute`; distinguish code reachability from any deployed service. Trace input → preparer → scope/company/period/tag → preview/digest → execute authorization → structured XBRL or scoped dense → guards/provider/citations → UI.
- Reproduce a tightly scoped offline baseline using fake provider and existing tests; determine which B7t files have actually changed. Astra observed B7t's eight prepatch hashes unchanged and 38 failures / 313 passes on a focused test run. Treat those as a dated snapshot to verify, not as current truth. Run `scripts/dev.py doctor` and the official portable test suite if safe, with exact totals and skipped/deselected counts. Never claim broad suite all-green unless it is rerun.
- Record the already repaired collision-preserving gazetteer and currently live-capable R2 concept matcher rather than reintroducing historical B5/B4 issues. B5 aliases remain unintegrated until proven otherwise by source inspection.
- Confirm frozen production artifacts remain untouched: 10,487,096 rows (manifest claim; no physical recount required), Qwen3-Embedding-0.6B 1024-d, dense fiscal years 1993–2020, structured XBRL eligible window 2016–2020. No unscoped fallback or index rebuild.
- Create a concise current-state contract table mapping **behavior / exact code / assertion / evidence strength / limitations**. Identify what B7u diagnoses as a product requirement mismatch versus an actual code defect.

## Phase 1 — Product-contract decision record (NO implicit product switch)

Prepare `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md` as a **PROPOSED** decision record with:

- **Option A, recommended:** a local single-user explicit filing-task workbench. User first selects one of the **two supported task kinds** (exact structured fact or bounded narrative filing task), chooses/enters a validated registrant CIK, supported 10-K/FY and an enabled tag or literal narrative topics. Only after review/Preview can Run invoke a validated executor. Plain text may be stored as a reference note, but it is not an authoritative instruction or a promise that the original question was answered.
- **Option B:** a separately approved joint intent/span model that proposes typed slots without authority, conditional on human-labeled data, calibration, asset/licensing and memory budget.
- **Option C:** a separately approved bounded local constrained parser proposing candidate slots, one pass and no tools, with all unknown operands visible; it cannot invent CIK/tag and cannot execute.
- **Separately scoped alternative:** unrestricted first-turn Q&A requires an explicit new product/capability/safety/evaluation contract, not backdoor promotion of the confirmed executor. Under Option A, source-only first-turn `answered` is structurally zero; score correct next action and eventual supported task completion instead.
- A capability matrix that clearly separates company identity, filing availability, structured eligibility, supported task semantics, citation/evidence and execution authority. E.g., one CIK + 10-K + explicit eligible FY + enabled exact tag for fact; supported narrative topics + explicit FY/approved any-year wording for dense, but no peer comparison, multi-year fan-out, derived arithmetic, current-period assumptions, unsupported forms or off-domain advice.
- The **owner choices requiring signoff**: (1) interaction type, (2) local-only versus shared exposure, (3) dense output contract and punctuation/emoji policy, (4) supported task kinds/periods, (5) independent human annotation/resource permission. Clearly label defaults as **proposals**, not decisions already made.
- **Decision gate:** No modifications to the live default route, execution authorization, or UI entrypoint until owner approves the product contract and subsequent implementation task. Do not silently flip the legacy default.

## Phase 2 — Concrete staged implementation plan (produce prompts, do not execute them)

Produce six **separately reviewable** Claude Code milestone prompts in `prompts/` (or the repo's actual approved task-prompt location), each with concrete acceptance tests, negative cases, rollback, bounded touched files and STOP gates. Respect filenames exactly:

1. `task_4.B7u1_product_contract_and_independent_pilot.md` — product/owner decision, dataset schema, independent pilot preparation; no synthetic claims of human collection.
2. `task_4.B7u2_catalogue_provenance_and_coverage.md` — CIK name/collision provenance; separately verify dense versus XBRL membership; unknown aliases/dates remain unknown; no SEC download without approval.
3. `task_4.B7u3_execution_request_boundary.md` — loopback default; strict JSON/media/body-size/duplicate-key checks; trusted origin/auth/session; server-side short-lived confirmation bound to task/source/session/versions; atomic consume/idempotent execution; zero unauthorized provider work. Security decisions require owner authorization; do not assume a digest authenticates a client.
4. `task_4.B7u4_explicit_task_workbench_and_answer_contract.md` — supported-task-first UI, explicit catalogue candidate selection, no prose-driven auto-select, immutable source/task snapshot through execution, New Chat/reset correctness, preview-only path, substantive scoped citation and output usability policy subject to signoff. Keep opt-in/rollback.
5. `task_4.B7u5_blind_evaluation_and_browser_audit.md` — independently maintained natural benchmark, protocol freeze, real keyboard/mouse, screen/state wait rather than fixed sleep, narrow 390px viewport verification, trace IDs and backend deltas, harness mutants, all raw failures retained.
6. `task_4.B7u6_bounded_parser_comparison.md` — optional B/C experiment ONLY after A baseline, human dataset and assets permission; compare no-parser/manual baseline; measured utility + confidence bounds; no classifier authority or deployment automatically.

If Astra already produced six milestone prompts within the repo, **inspect and reconcile them** rather than duplicating or overwriting. If they are complete, produce a gap assessment and only small proposed amendments in separate new files; do not rewrite approved materials. Each prompt must explicitly state it is **not authorized by this master prompt** and identify dependencies.

## Phase 3 — Evaluation preparation, not fabricated independent evaluation

Prepare `project_plan/GROUP3_B7U1_PILOT_PREPARATION.md` referencing Astra's evaluation protocol and implement only genuinely offline infrastructure if beneficial and safe:

- Schema definitions/validators for future `group3-natural-v1` JSONL, checking strict ints (bool must not pass), offsets/surface equality, entity-role/candidate status consistency, unsupported intent distinctions, provenance/permissions, catalogue and tag hashes, correct route/window, source-only backend budget zero, split leakage and no blind gold in developer paths. Keep these out of the live API.
- Unit tests using **explicitly marked synthetic schema fixtures only** to prove validation catches invalid inputs. Do not label these as natural requests or count them as independent model accuracy.
- An annotation handbook grounded in Astra's 12 strata: exact fact, narrative, narrative numeric/section summary, arithmetic, comparisons, ambiguous reference, unknown registrant, quoted language, override, advice, relative periods, fiscal/calendar/evidence. Preserve entity mention roles, unknown operands, time semantics and support/coverage separately.
- Honest collection plan: 240 natural requests from at least 12 independent participants, double annotation and adjudication; possible 2,400 later (800 dev, 400 calibration, 1,200 held by a custodian). **Do not recruit, collect, invent reviewers, fabricate records or claim a blind set exists.** Obtain consent/licensing and explicit owner permission first. Protect PII; never send raw annotation text to external models.
- Prepare a metrics spec: hard backend-boundary violations; candidate CIK set vs definitive CIK precision/coverage; unresolved operand counts; correct next action; eventual user-confirmed task completion; original-task fidelity; refusal/deferral; citation scope and factual-support review. Keep existing B7s G1–G9 historical failures unchanged. Freeze new gates before collecting/scoring a candidate.
- Define independent custody and evaluator integrity. A same-lineage agent or rephrased B7s probes is **not independent**. Use cluster/group splits, no calibration leakage, raw/corrected append-only ledger, harness control+mutants and uncertainty intervals with independent-group denominators.
- If repo constraints make writing new validators unsafe or scope would expand, provide schemas and tests as **proposed changes only** and document blockers; do not touch live code.

## Phase 4 — Security/output defects: evidence and follow-on design only

Document, but **do not silently implement** policy-sensitive mitigations in this task:

- Transport accepts `text/plain` + arbitrary/null origins in Astra's local TestClient probes; same digest can be replayed to incur another fake provider call. This is **not** proof of a hostile-browser CSRF exploit. Clarify threat model: unauthenticated execution and resource spending; CORS alone cannot authorize a request. Decide local single-user/loopback versus network deployment before authoring controls.
- `Content-Type`/JSON byte-size/duplicate keys; Origin null/missing/untrusted/allowed; cookie versus bearer; host allowlist; plan/session ownership; expiry; replay/idempotency, crash/retry semantics; concurrency and quotas. Require owned localhost with fake backends in later tests.
- Provider output of `[[ ]]`, emoji, bare `42`, or uncited prose can currently report `answered`. Propose separate distinctions: invalid/contentless, valid formatting, scoped citation validity, required citation for substantive dense claims, factual entailment (not proven by ID validity), and abstention. Do not declare punctuation/emoji policy approved on behalf of owner.
- UI stale original-question association after execution: plan immutable source revision + accepted-task snapshot and tested state invalidation; do not patch only a timer or selector without race tests.
- Compare explicit workbench utility against current confirmed UI. Do not reinterpret zero first-turn answers as a newly discovered failure under an explicit task contract.

## Acceptance and stop/go checklist

To call **B7u1 preparation COMPLETE**, require:

- [ ] Sources read and repository identity, dirty state and mode reachability recorded accurately.
- [ ] Real call graph and regression/test state reproduced or precisely marked unavailable.
- [ ] Proposed product ADR clearly distinguishes two executable task kinds from unrestricted Q&A and lists all unapproved owner decisions.
- [ ] Six milestone task prompts either already exist and are audited, or are created without overwriting existing files; their phases are NOT executed.
- [ ] Independent pilot/schema plan exists; any schema tests explicitly use synthetic unit fixtures, not fabricated natural data.
- [ ] Hard security, exact CIK/FY/form/tag, XBRL and dense scopes, evidence guards, citation boundaries, no unscoped fallback and Preview/Run separation are preserved.
- [ ] Frozen B7s/B7t evidence, protected TEST, production index, source data, `.env.example`, unrelated files and worktrees unchanged.
- [ ] Doctor and portable suite executed where feasible, with exact pass/fail/deselected results and named pre-existing failures if any.
- [ ] No API/auth/UI/live router release or network publication, no paid calls, no model/data downloads, no AWS, no commit/push.

If the **owner has not approved** Option A or answer/security policy, stop with `B7u1 PREPARATION COMPLETE — IMPLEMENTATION BLOCKED ON OWNER DECISIONS`. If required audit evidence cannot be obtained, report `INCOMPLETE` and precise missing evidence. **Never characterize a same-agent review or artificial corpus as independent validation.**

## Final response and artifacts

Report in order: (1) repository preflight, (2) corrected diagnosis and actual current-mode reachability, (3) product ADR/proposed decisions, (4) exact milestone prompt inventory with dependency gates, (5) schema/test preparation, (6) tests, (7) safety invariant evidence, (8) unresolved blockers/owner decisions, (9) Git diff/status and unchanged file hashes. Write a concise append-only `Progress.md` entry **only if permitted** and if it can be clearly differentiated from implementation; do not claim B7u2–B7u6 complete. Do not commit or push.

**Do not optimize the old B7s proposal gate after reading its exposed cases. Do not train another intent classifier or install LangGraph/Haystack/Outlines/SetFit as a reflex. Build a truthful, bounded product contract and defensible evaluation foundation first.**

# Task 4.B7u4 — Explicit Filing-Task Workbench and Answer Contract

**For:** Claude Code, working in `C:\Om\Codes\RAG`  
**Status:** Authorized for bounded **local-only implementation and verification**, not release.  
**Design basis:** Astra B7u ADR Option A; approved B7u1a owner decisions; B7u3/B7u3a request-boundary reports; B7u2 offline catalogue; B7u2a complete version-56 dense metadata inventory.  
**STOP:** If the working-tree evidence differs materially from the reports, record it and adapt conservatively; never overwrite unrelated changes or silently change product policy.

## 0. Mission and product boundary

Implement a usable **explicit filing-task workbench** for the two already supported operations, reusing the validated executor. Do **not** try to make the old source-question heuristic proposer accurate through more phrase patches. The user explicitly chooses a company/CIK, task kind, form, and supported period, then reviews a canonical Preview and explicitly Runs it. Original free-text questions may be displayed as reference notes but are **not execution authority** and must never be portrayed as automatically answered by a narrower task.

Supported in this task:
1. **Exact structured XBRL fact**: one verified/explicitly validated CIK, `10-K`, explicit four-digit fiscal year **2016–2020**, one enabled registry tag; exact `(CIK, FY, tag)` eligibility; accession/unit provenance; no structured-to-dense fallback.
2. **Bounded narrative filing summary**: one validated CIK, `10-K`, explicit FY **1993–2020**, or separately and explicitly selected `any available year` if the existing contract supports it; literal topic(s), scoped dense retrieval, factual claims subject to output/citation policy; no unscoped fallback.

Unsupported: arithmetic/ratios, peer comparisons, multi-CIK/multi-year fan-out, quarters/other forms, current/latest period inference, investment advice, arbitrary prose Q&A. Explain unsupported intent without silently claiming completion. Do not broaden core routing or change default legacy/confirmed modes as a side effect.

## 1. Preflight, checkpoint and baseline — mandatory before edits

1. Read the actual current files, especially:
   - `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`
   - `project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md`
   - `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`, section 7 owner decisions
   - `project_plan/GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md` (A0, A4, A5)
   - `project_plan/GROUP3_B7U3A_BROWSER_AND_SECURITY_REPORT.md`
   - `project_plan/GROUP3_B7U2A_DENSE_METADATA_VERIFICATION_REPORT.md`
   - `configs/group3_entity_catalogue_v1.json`, `configs/group3_dense_coverage_inventory_v1.json` and their result manifests
   - existing `prompts/task_4.B7u4_explicit_task_workbench_and_answer_contract.md` if present; reconcile instead of silently discarding its requirements.
2. Verify branch, HEAD, `git status --porcelain`, worktrees, and `artifacts/group3_b7u1a_checkpoint/...` manifest (198/198 expected according to report). Verify B7u3/B7u3a backups, existing SHA-256 of frozen files, candidate and index identifiers. **Do not reset, clean, stage, commit, tag or push.** Do not enter the `RAG-router` worktree.
3. Before editing **any** existing file, compute SHA-256 and make a local hash-verified backup under a new ignored `artifacts/group3_b7u4_backup/<UTC>/` path. Never copy secrets or `.env.example` into outputs; preserve `Progress.md` and frozen B7s/B7t score files byte-for-byte. Record all touched paths and final hashes.
4. Establish a fresh offline baseline. Prior report: **38 failed** in `tests/test_b7t_proposal_policy.py`, **5,415 passed, 2 skipped** in the broad run; these numbers are historical, not a substitute for this run. Capture exact failing test IDs. Do not xfail, delete, loosen, or patch the 38 tests. Any new failing test ID is a regression until proven otherwise. Run `scripts/dev.py doctor`.
5. Preserve frozen embedding index identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501` and table version **56** as the expected B7u2a snapshot; verify actual values rather than assuming current state. Existing dense rows 10,487,096, CIKs 25,785 and CIK/FY pairs 90,239 are reported reference figures, not fresh measurement claims.

## 2. Bounded design note before code

Write `project_plan/GROUP3_B7U4_WORKBENCH_DESIGN.md` **before** implementing changes. Include:
- UI state machine: empty → editing → previewing → ready → executing → result/error; all invalidation edges.
- Immutable `source_revision`, selected task, canonical preview, session/plan identifiers and accepted-task display; no read of mutable source after an awaited Execute.
- Catalogue search and human selection semantics; candidate list ≠ definitive identity ≠ execution authority.
- How offline inventory is validated (index identity, table version, checksum, completeness) and how stale/missing coverage displays `unverified` without blocking legitimate existing executor validation by inference alone.
- Exact response types for `answered`, `rejected`, `abstained`, `generation_failed`, `no evidence`; no UI claims about original-question fulfillment.
- Testability: fake backend factory, real browser on owned loopback, exact 390 CSS-pixel viewport verification, minimal changed files and rollback by backup hashes.
- Security: B7u3a enforced request boundary/session/plan consumption; explicit test-only exceptions cannot leak into deployment.

**No design approval can invent a new interpretation model, new alias authority, direct browser-to-provider call, new retrieval route, or shared-network security claim.**

## 3. Catalogue and coverage workbench integration

Implement a **human-selected**, deterministic candidate finder using audited B7u2 catalogue structures where safe. Explicit CIK entry must validate using the existing authoritative server-side rules, even for dense-only CIKs whose names are not identified. The UI must never invent a registrant name from dense-only membership.

- Display matched official name, CIK, provenance type/snapshot, collision/ambiguity warning, and user-selectable candidates. Shared names retain **all** plausible CIKs. No first-match, nearest fuzzy match, suffix-stripping guess, common-word auto-selection, or auto-prefill from prose.
- **Do not promote** the 31 old B5 aliases: zero independently reviewed; 27 pending/rejected seed aliases remain quarantined. Any user-facing choice from provisional/unreviewed candidates must be clearly labeled and not treated as independently verified. Prefer official-name candidate selection and explicit validated CIK entry; if trustworthy search candidate evidence cannot be established, leave it non-executable and provide CIK entry.
- Use B7u2a inventory only to report *indexed chunk membership* for a CIK/FY, never filing existence, evidence sufficiency or answerability. Three-state `present`/`absent`/`unverified` with strict completeness and version guards. If table version/index fingerprint differs, **fail closed to `unverified`**; never silently use stale `absent`.
- Keep XBRL submission presence, dense membership and exact XBRL fact eligibility visibly distinct. FY in an allowed numeric window is not proof a filing/fact/chunk exists. Do not widen dense FY1993–2020 or XBRL FY2016–2020.
- A safe bounded catalogue search must avoid loading huge JSON repeatedly per keystroke or leaking all provenance in unchecked browser-generated executable slots. Measure bounded search/prepare latency; the ADR proposes p95 server <=200 ms, visible feedback <=500 ms as **targets**, not guaranteed outcomes.
- No production index/SQL modifications; no external SEC/ticker acquisition. If integration would require modifying frozen cache/index identities or adding a new live identity authority, **STOP and report a narrowed proposal**.

## 4. Workbench user experience and state correctness

Make explicit fields primary, not automatic NL suggestions. Usable flows must include:
1. Choose task type (structured fact vs bounded narrative), pick company candidate **by deliberate click** or type validated CIK; select 10-K and allowed FY or explicit any-year narrative; choose enabled tag or literal topics.
2. Preview returns task summary and scope/provenance with **zero dense/XBRL/provider calls**; Run is disabled until successful, current, session-bound Preview.
3. Any edit to source note, company, FY, task kind, form, tag, topics or relevant catalogue version invalidates the ready plan; in-flight/out-of-order preview responses cannot re-enable stale Run.
4. Execute must operate on an **immutable snapshot**. The original reference note displayed for that execution must be the precise note in its accepted snapshot (not global `scope.source` after `await`). Display the actual accepted CIK/FY/form/tag and execution ID; no claim it answered an unrelated source question.
5. **New Chat bug:** first write a failing regression test of the real prior behavior. New Chat must clear original note, all draft fields or deliberately reset them to a well-documented state, pending preview, plan token/digest, accepted-task association, and Run readiness. Any in-flight result after New Chat must not resurrect prior plan/chat content. If server cancellation is unsupported, late server results must be ignored client-side; never claim cancellation of a provider call already started.
6. Verified keyboard access: Preview via Enter/Space, Tab order to Run, disabled Run inert under Enter/click, one execution on double click; focus management/status announcements; desktop plus approximately 390px narrow width without unusable overflow. Avoid relying on fixed sleeps or synthetic click events for scored browser outcomes.

Changes to default legacy `create_app()` behavior, hard request boundary, and existing guarded execution semantics are not authorized by this UI task. Workbench activation must remain **opt-in local**.

## 5. Prospective output and citation contract

Apply the B7u1a **approved prospective** output policy, but only for the appropriate task/result path and without degrading structured numeric answers:

- Substantive dense `answered`: meaningful textual/numeric answer **and at least one valid, in-scope citation**. Validate IDs and metadata using existing guards; valid IDs do not prove factual entailment. Do not add made-up citations or fallback to unscoped evidence.
- Provider outputs consisting only of punctuation (`[[ ]]`, `...!?`), emoji, invisible/format characters, empty/whitespace, or malformed content: `generation_failed` or explicit rejected generation outcome, **never `answered`**. Test Unicode safely (grapheme/codepoint examples).
- Legitimate terse numeric facts remain valid when supported by the appropriate **structured XBRL accession/unit provenance**, or when a valid dense answer has the required citation; do not globally reject numbers such as `42`.
- An honest, uncited `insufficient evidence` response must be an abstention/no-evidence outcome **not an affirmative sourced answer**. Do not mistake unsupported claim text for a universal sentinel without test coverage.
- Structured fact route must preserve exact `(CIK, FY, tag)`, unit, accession citation, disagreement abstention, and **no dense fallback**. Missing retrieved evidence remains abstention without provider call.
- Define and test statuses at API and rendering layers, including malformed provider responses, unavailable generation and citation-free factual prose. Do not claim semantic factual support is solved without independent human evaluation.

Write **keep** and **reject** tests before modifying the generator/output guards. If status changes would break unrelated clients, version the behavior for the opt-in workbench or explicitly report the compatibility issue; do not silently rewrite legacy route semantics.

## 6. Security and regression gates

Maintain B7u3a protections: enforced-by-default boundary, trusted loopback Host/Origin/peer, `application/json`, <=64 KiB, strict duplicate-key/NaN/depth rules, live session, server-minted expiring/single-use plan, replay idempotency, cross-session isolation, local rate limits and no unauthorized backend touches. Do not modify test exemptions in `tests/conftest.py` unless necessary; if changed, enumerate consequences for all modules and verify deployment code cannot use exemptions.

Required tests (names may vary if repository conventions differ):
- `tests/test_b7u4_workbench_contract.py`: valid/invalid task choices, exact CIK, all ambiguous shared names, unsupported operations, inventory mismatch/partial/absent/present, quarantined aliases, XBRL vs dense windows, no silent autoprefill.
- `tests/test_b7u4_output_contract.py`: cited valid prose, structured short number with accession, valid short dense number with citation; bad punctuation/emoji/uncited prose/invisible output, valid abstention; wrong-company or wrong-year citations, cache-hit scope.
- `tests/test_b7u4_ui_state.py` or real-browser harness: reproduce stale New Chat, edit-in-flight, late preview, submit and then edit, source-note race, double Run, keyboard flow, focus and narrow layout.
- B7u3/B7u3a boundary/cross-origin/replay, legacy cache and XBRL regression suites; portable suite; targeted `doctor` and static safety tests.
- Mutants: wrong CIK/FY, wrong route, missing citations, old plan revival, stale source display, duplicate Run, preview performing retrieval, inventory version mismatch. Each mutant must be caught by a reliable oracle; raw failures and corrections kept append-only.

A **real browser** must be tested on an owned fake-backend loopback server. Measure and record `window.innerWidth` and `document.documentElement.clientWidth` at desktop and ~390px. A tool reporting resize success without changed measured width is **NOT RUN**, never PASS. If a true 390px context is unavailable, stop short of B7u4 GO and give a reproducible workaround requiring actual observed viewport. Include actual mouse/keyboard actions, bounded waits on network/state, request-level backend deltas, DOM/screenshot evidence. Do not claim browser safety from TestClient alone.

## 7. File scope, resources and forbidden actions

**Proposed modification allow-list (inspect and minimize actual changes):**
- `src/api/static/app.js`, `src/api/static/index.html`, `src/api/static/styles.css`
- `src/api/query_contract.py`, `src/api/schemas.py`, `src/api/service.py`
- `src/generation/minimal.py`, `src/guards/output.py`
- minimal `src/api/app.py` / `src/api/dependencies.py` changes only if unavoidable for a new **opt-in read-only catalogue endpoint** and verified compatibility with B7u3a; explain individually before edits.
- new bounded `src/router/...` catalogue adapters or `src/api/...` view layers, plus named B7u4-specific tests, scripts, config/report files.

Do not modify other source files casually. If a path outside this allow-list is required, record a STOP/review decision first; do not silently expand the scope. In particular: no production LanceDB/embedding/SQL writes, no reindex, no alteration of vector model or cache identity, no integration of unadjudicated aliases or optional B/C parsers, no paid/live provider, no AWS, no external downloads/installs, no protected TEST (budget remains 0/3), no Git stage/commit/push/reset/clean, no removal of unrelated tracked deletions. Use synthetic/fake backends for tests; read existing index/config only where approved and bounded. Keep `.env.example`, prior artifacts, and `Progress.md` unchanged unless given separate explicit edit permission. Produce a ready-to-paste progress entry instead.

## 8. Execution order and stop/go protocol

**Stage A:** Preflight/report hashes and produce design note **before** source edits. Reuse existing B7u milestone prompt and Astra docs; resolve differences transparently.  
**Stage B:** Add failing tests for New Chat and output cases; implement minimal UI/server workbench behind local opt-in, with explicit manual selection.  
**Stage C:** Integrate coverage *display* with checksum/version checks; preserve catalogue authority boundary and never make suggestion executable.  
**Stage D:** Enforce approved answer policy in scoped fashion; preserve numeric structured facts and abstentions.  
**Stage E:** Execute security, integration, mutation, portable regression and real-browser scenarios. Freeze candidate hash before scoring new browser cases.  
**Stage F:** Rehash all touched/frozen files, diff against preflight and checkpoint, produce report; leave git unchanged.

**STOP / NO GO** on: unexpected backend calls during prepare or unauthorized requests; cross-scope result/citation; silent company/period substitution; stale plan runnable after New Chat; incorrect cache/XBRL fallback; failure to verify index inventory and misleading absence claims; newly introduced regression failures; unverified narrow viewport; failure to preserve recovery artifacts; unauthorized resource call.

A **CONDITIONAL GO** is allowed for demonstrably improved local workbench mechanics when a non-hard prerequisite (for example, browser tooling limitation) remains, but explicitly prohibit exposure/release. A hard safety witness remains **NO GO** until corrected and rerun. Do not recast 38 exposed B7t failures as passing: retain exact failing IDs, compare with fresh preflight, report separate new failures. Since Option A intentionally de-emphasizes proposal heuristics, the old failures remain a historical unpassed regression population rather than magically becoming green.

## 9. Required deliverables and final report format

Produce:
1. `project_plan/GROUP3_B7U4_WORKBENCH_DESIGN.md` (written prior to code).
2. `project_plan/GROUP3_B7U4_WORKBENCH_AND_ANSWER_CONTRACT_REPORT.md` with product semantics, touched files and before/after hashes, scope/boundary review, all GO/NO-GO gates and limitations.
3. `results/group3_b7u4_workbench_validation.json` plus `results/group3_b7u4_browser_traces.jsonl` and optional screenshots/logs in ignored `artifacts/` (no raw sensitive tokens).
4. Named B7u4 tests, with all successes, raw failures, correction ledger and harness-mutant evidence.
5. A ready-to-paste `Progress.md` entry; **do not append without permission**.

Report a compact matrix:
- **Task correctness:** supported XBRL and narrative, unsupported intents, exact scope/no fallback.
- **Catalogue:** provenance, collision preservation, alias quarantine, dense identity/version freshness and labels.
- **Answer integrity:** citation requirement, useful output, numeric keep cases, abstention and malformed-output handling.
- **Security:** legacy plus confirmed, session/origin, replay/double-click, backend counts.
- **UI/browser:** New Chat reset, races, keyboard, desktop and measured ~390px.
- **Tests:** doctor, new targeted, full portable (with the 38 existing failures identified), skips, failures.
- **Integrity:** Git unchanged, backup/manifest verified, index/SQL untouched, forbidden-call counters zero.

End with an explicit verdict: `GO FOR LOCAL EXPERIMENT`, `CONDITIONAL GO`, or `NO GO`, and clearly state **`NO GO FOR PUBLIC/LAN/NETWORK RELEASE`** absent separate independent security and product authorization. Do not implement B7u5 or B7u6 in this task.

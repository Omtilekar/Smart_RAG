# Task 4.B7u3a — Request Boundary Hardening and Real-Browser Verification

**Project:** Production RAG / Group 3  
**Executor:** Claude Code in `C:\Om\Codes\RAG`  
**Status:** Authorized for bounded local implementation and verification only. **Not** authorization for network exposure, production release, paid calls, or further B7u milestones.  
**Source of requirements:** Reported B7u3 completion and owner-approved recommendations in the preceding review. Treat those reports as leads to reproduce; inspect actual working-tree code and tests before asserting facts.

## 0. Mission and decision

Close the three B7u3 conditions before B7u4: (1) an injected-dependencies app must not silently lose the request boundary under `auto`; (2) the existing cache integration test that now opts out of the boundary requires a justified, independently covered test split; (3) real Chrome or another real browser must validate session initialization, Preview/Run authorization, replay, and UI behavior. Keep B7u3's confirmed and legacy execution mechanics and security guarantees intact.

**Design choice approved for this task:** enforce the request boundary by default for any execution-capable application, including when dependencies are injected. Permit an explicit, narrowly constrained test-only opt-out for fake-backend unit tests; never silently derive exemption from injection. Preserve the current **64 KiB** request cap, **30 requests/minute** legacy cap, and **4 concurrent legacy** cap as configurable local defaults. No network exposure. If a real browser is unavailable, report **BROWSER NOT RUN** and **NO GO** for completing B7u3a; do not replace browser evidence with TestClient or simulated DOM calls.

## 1. Standing invariants / STOP rules

1. Work only in `C:\Om\Codes\RAG`; confirm branch, HEAD, worktrees and dirty state before edits. Do not enter or alter `RAG-router`.
2. Preserve the non-committing B7u1a checkpoint under `artifacts/group3_b7u1a_checkpoint/20261028T061125Z/`, its `results/group3_b7u1a_checkpoint_manifest.json` and hash (reported `fc93bfa4…8da3`), and any B7u3 pre-edit backups. Rehash and verify before/after. Create new rollback copies and a file-level manifest before edits. Never overwrite a checkpoint.
3. Protect existing `.env.example`, `Progress.md`, index manifest/config, B7s/B7t frozen manifests, test cases, ledgers, scores, and unrelated user changes. Do not rewrite historical verdicts.
4. No `git add`, commit, tag, push, checkout, reset, restore, clean or worktree manipulation. No blanket formatting. Keep an explicit allow-list of edited paths and report before/after SHA-256.
5. No external access, package/model/dataset download, installation, paid/live provider, AWS, protected TEST access (remaining budget 0/3), production index write/rebuild, or DuckDB/SQL write. Use fake retriever, fake XBRL and fake provider, and owned **127.0.0.1** test server only.
6. Preserve company/CIK, fiscal-year, form, tag, XBRL exact tuple, no structured-to-dense fallback, no unscoped dense fallback, retrieval-row rechecks, cache scope identity, citations and abstention behavior. Do not refactor unrelated query-understanding heuristics or address the 38 B7t failures in this task.
7. **Known baseline:** last reported portable suite `38 failed, 5,290 passed, 39 deselected`, with all 38 failures in `tests/test_b7t_proposal_policy.py`; focused `38 failed, 313 passed`; doctor passes. Re-establish actual baseline. Never call the suite green or add `xfail`/skip/test edits to make failures disappear. Any newly failing test requires investigation and correction before GO.
8. Any security gate that cannot be implemented without changing default/exposure behavior unexpectedly requires stopping, documenting the conflict and returning a partial NO GO. Do not quietly turn off protection.

## 2. Preflight and evidence reconciliation

Read the actual code and tests, at minimum:

- `src/api/app.py`, `src/api/request_boundary.py`, `src/api/local_server.py`, `src/api/static/app.js`, `src/api/static/index.html`;
- `src/api/query_contract.py`, `src/api/service.py`, `src/api/dependencies.py`, `src/retrieval/cache.py` (read only unless a tightly justified minimal change is essential);
- `tests/test_api_retrieval_cache_integration.py` and all B7u3 boundary tests and existing confirmed-mode API/UI fixtures;
- `project_plan/GROUP3_B7U3_EXECUTION_BOUNDARY_DESIGN.md`, `project_plan/GROUP3_B7U3_EXECUTION_BOUNDARY_REPORT.md`, `results/group3_b7u3_request_boundary_validation.json`, `results/group3_b7u3_request_boundary_cases.jsonl`;
- `project_plan/GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md`, `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`, `project_plan/GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md` and B7u ADR/protocol, as needed.

Record whether the B7u3 report accurately describes `auto`, explicitly enforced `local_server`, boundary bypass, transport, replay and session binding. Inspect actual CLI entrypoints and import/factory routes; identify every application-construction path that can reach either `POST /query` or `POST /query/execute`. Distinguish default `legacy` from opt-in `confirmed_scope_v1`. Confirm the documented server command is loopback-only or amend local documentation rather than claiming `0.0.0.0` is safe. Record all existing test fixtures that inject dependencies and why they did so.

Before changing anything, write a short **implementation decision note** identifying the default policy, explicit test opt-out semantics, migration of tests, and permitted files. This time the design note **must be written before source edits**.

## 3. Default-enforcement repair

### Required contract

- Every execution-capable app constructed through the ordinary public factory enforces the request boundary by default, regardless of whether dependencies are injected. `auto` must not equate `dependency injection` with `test/trusted`.
- `python -m src.api.local_server` explicitly enforces the boundary and binds only `127.0.0.1` by default. If a caller attempts non-loopback binding without an independently approved network profile, fail closed; do not silently expose a local-token scheme to the LAN.
- There is one explicit test-only boundary opt-out mechanism (e.g. `request_boundary="off"`), tightly documented and disallowed for real deployment entrypoints. Prefer a fail-fast check preventing the opt-out in `local_server` and other production entrypoints. If full disallowance for arbitrary in-process callers is impossible, document precisely that Python callers can bypass in-process controls and do not claim otherwise.
- Do not break fake-backend isolated tests simply to improve a nominal security metric. Update their fixtures explicitly only where their contract intentionally tests internals below the HTTP request boundary. Record each exception by file and reason. Keep at least one enforced HTTP integration path for each execution-capable mode.
- Require server-side enforcement, not JS button state, to block calls missing session/origin/host/media type/confirmation and to avoid chargeable backend work.

### Characterization-first tests

Before the fix, add a narrowly scoped regression reproducing that ordinary `create_app` with injected dependencies and default policy could execute without boundary. After repair, this test must demonstrate denial with **0 dense, XBRL and provider calls**. Test explicitly opted-out fake fixtures separately, and verify real entrypoints refuse opt-out. Include both legacy `/query` and confirmed execute paths, including a valid-but-unprepared digest attempt.

Preserve and reverify B7u3 security behavior: loopback peer/Host/Origin, JSON and UTF-8, 64 KiB maximum, duplicate-key/depth/nonfinite rejection, token validity, expiry, session binding, single-use prepared plans, sequential replay returns the stored result with no second provider call, concurrent duplicate gets defined retryable response, and the legacy rate/concurrency limits. Existing policies for missing Origin and CLI clients must be explicitly documented, never silently relaxed. Check configurations at the 64 KiB boundary and rate/concurrency edges. Test error response confidentiality and ensure tokens are never exposed in logs.

## 4. Review the changed cache integration test

Inspect the **exact diff** in `tests/test_api_retrieval_cache_integration.py` that introduced `request_boundary="off"`. Determine what the original test asserted, whether it requires raw cache mechanics or exercises a deployment-like HTTP path, and why 403 occurred after B7u3.

- Preserve cache-hit/miss/filter semantics, including no cross-CIK/FY cache contamination and no extra provider calls caused by the security patch.
- If the isolated cache test appropriately bypasses HTTP auth, keep the exception with a precise reason and scope; if it tests deployment HTTP behavior, remove the bypass and supply valid session/headers/prepare instead.
- Add a **distinct boundary-on integration test** that constructs an injected-dependency app under the ordinary default factory, obtains appropriate local session/plan, calls the real HTTP endpoints, and proves cache correctness and that bad requests touch **zero** backend services.
- No production cache implementation changes unless a reproduced security bug requires them; in that case stop and seek scope approval.

Produce a small diff-review table: original intent, B7u3 edit, accepted/revised decision, new test(s), and observed results. Do not erase the prior failure history.

## 5. Real-browser verification (mandatory for GO)

Launch only the owned local fake-backend server on loopback. Use a **real Chrome/Chromium browser with actual mouse and keyboard events**, preferably via the browser capability available to Claude Code. If tooling cannot start a real browser, do not synthesize a success. Browser DevTools/network traces, screenshots and recorded request IDs are welcome; avoid exposing session tokens in reports.

Prepare a scripted scenario matrix **before running it**, then run all of the following as applicable to confirmed mode:

1. Load page and establish local session; verify origin/Host and content-type handling through observed real network requests, not inferred JS behavior.
2. Type an original question; confirm source-only submission or Preview cannot reach dense/XBRL/provider. Observe disabled Run.
3. Fill a supported single-company/10-K/FY task using fake-data fixtures; Preview creates a valid plan, Run executes exactly once and reflects accepted CIK, FY and task.
4. Real keyboard: Enter on Preview previews only; Tab sequence and Enter on Run perform one authorized execution; verify focus and accessible status where feasible.
5. Real mouse double-click on Run: only one execution/provider call (or one completed result and an idempotent replay), with request-level server counters.
6. Change task or question after Preview: old authorization invalid, no backend work; re-Preview required.
7. New Chat while a plan is ready and while a request is pending: no stale confirmation, source text or result incorrectly attributed to the new question. Record any pre-existing bug without silently broadening scope to fix unrelated product issues.
8. Sequential resend of the same confirmed request: no duplicate provider call; concurrent duplicate: one execution, second receives documented in-flight behavior.
9. Reject untrusted/null Origin and wrong Host/peer/media-type requests with no backend calls; browser delivery and server acceptance are separate claims.
10. Verify session expiry/reinitialization behavior and stale-plan response are comprehensible; verify no raw secret/token in UI text or logs.
11. Verify a **narrow viewport** approximately 390 CSS px and a wide viewport; record actual `innerWidth`, screenshot, horizontal overflow, focus and control reachability. If viewport resizing is ineffective, mark narrow **NOT RUN** and block complete browser PASS.
12. If a provider error is simulated, ensure the UI displays the correct failure linked to the exact request and does not display a stale answer as current.

**Harness controls:** actual trusted events for scored interactions; wait for explicit state/network completion, not arbitrary short sleeps; isolate per-case backend counters (dense/XBRL/provider/cache), not cumulative totals; preserve raw traces and correction ledger with explanations. Include at least a known-correct control and seeded wrong-scope/duplicate-call mutant in test infrastructure, when feasible, to demonstrate the scoring harness detects them. Record actual viewports, request statuses and backend deltas. Use no third-party website or live provider.

If browser interaction finds a code defect, implement only the smallest fix inside the permitted boundary/UI scope after adding a reproducing test, or mark it as an explicit blocker for B7u4. Do not claim a visual pass from static source inspection.

## 6. Bounded edits, artifacts and regression

Expected source edit allow-list (adjust only with clear documented necessity):

- `src/api/app.py`
- `src/api/request_boundary.py`
- `src/api/local_server.py`
- `src/api/static/app.js` **only** for a reproduced boundary-session/UI bug
- `tests/test_api_retrieval_cache_integration.py` **only** after exact diff review
- B7u3 request-boundary and relevant confirmed API tests; add `tests/test_b7u3a_*` as appropriate
- New report/design/results files under `project_plan/` and `results/`; new browser trace under ignored `artifacts/group3_b7u3a_*` if needed.

Do not touch retrieval, generation, facts, router, dense-index config, XBRL source, unrelated tests, policy decisions, or B7s/B7t frozen artifacts. Preserve file hashes for anything not edited.

Run, using offline/fake settings, (a) targeted new and legacy/confirmed API/cache tests, (b) B7u3 security matrix and mutants, (c) `python scripts/dev.py doctor`, (d) the portable suite with the repository's existing exclusion expression and no cache writes. Compare **sets of failing node IDs**, not just counts, with the B7u1a/B7u3 baseline. A pre-existing 38 failure suite is still red. Do not claim browser or real-index validation based on unit tests.

Suggested output filenames:

- `project_plan/GROUP3_B7U3A_REQUEST_BOUNDARY_DESIGN_AND_TEST_EXCEPTION_REVIEW.md`
- `project_plan/GROUP3_B7U3A_BROWSER_AND_SECURITY_REPORT.md`
- `results/group3_b7u3a_security_matrix.json`
- `results/group3_b7u3a_browser_cases.jsonl`
- `results/group3_b7u3a_baseline_and_integrity.json`

Keep JSON/JSONL well-formed and machine-readable; never append multiple top-level JSON documents to a `.json` file. Report real values only. `Progress.md` may be appended only if explicitly permitted in this task's currently approved scope; otherwise include a ready-to-paste section in the report without editing it.

## 7. Acceptance gates and verdict

**GO for B7u3a completion / B7u4 prerequisite** only if all are true:

1. Default app with injected dependencies enforces the same request boundary as the ordinary app in both execution-capable modes. A test-only off switch is explicit, documented and not silently enabled by injection or the local server.
2. The existing cache-test edit is justified or revised, and a separate boundary-on cache integration test passes.
3. Real-browser wide **and narrow** tests complete with trusted interactions, verified session/Preview/Run, edit invalidation, correct task/source association, double-click and replay behavior. No unauthorised calls.
4. B7u3 security matrix and mutants remain sensitive, including body/transport/session/origin/Host/replay/limits; all observed unauthorized requests incur **0 backend calls**.
5. No new failure nodes beyond the 38 named, historical failures; no policy or security degradation; doctor passes.
6. B7u1a snapshot and frozen artifacts are byte-identical; any source edits are minimal, listed, reversible and hashed. No forbidden action.

If any fail: **CONDITIONAL GO or NO GO** with exact blocked criterion; especially mark **BROWSER NOT RUN** rather than treating TestClient as equivalent. In all cases: **NO GO for public/LAN/network release** and no approval to execute B7u4 or any other milestone automatically.

## 8. Final Claude Code handoff format

Return a concise, independently reviewable completion report containing:

- Verdict (GO / CONDITIONAL GO / NO GO) and reason.
- Branch/HEAD, dirty status, snapshot verification, exact files edited and SHA-256 before/after.
- Default-enforcement before/after reproduction including backend spy counts.
- Cache-integration diff disposition, boundary-on test and any retained opt-outs.
- Full security matrix with before/after, mutant outcomes, request/client details and replay/concurrency call counts.
- Real-browser scenario count, raw versus adjudicated failures, actual viewport dimensions, trusted events, screenshots/trace locations and unanswered browser issues.
- Doctor, targeted, portable test results, exact baseline failure IDs and newly failing IDs if any.
- Known limitations (in-process malicious client, local process trust, browser delivery vs server behavior, crash-after-provider, network exposure).
- Zero/nonzero accounting for Git writes, protected TEST, paid API, external access, index/SQL writes, installs.
- Next recommendation: B7u2 only after review; B7u4 prerequisite only if B7u3a GO; neither task is started automatically.

**STOP after reporting.** Do not expand into B7u2, B7u4, proposal quality, new parser experiments, or release work.

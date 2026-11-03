# Task 4.B7u3 — Execution Request Boundary (Loopback-Only, Safety-Gated)

## Role and authority

You are Claude Code working in `C:\Om\Codes\RAG`. **Implement B7u3 security hardening only**, based on the owner-approved B7u1a decisions and B7u ADR. This is an implementation task, **not** approval for LAN/public exposure, production release, parser experiments, alias rollout, new task kinds, or broad refactoring.

Read the actual local sources before acting. Repository state, hashes, and source code outrank task summaries. If the repo differs from the reported state, document the difference; do not silently restore or overwrite it. Work in the existing working tree without entering `RAG-router`.

### Inputs to read first

1. `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md` (approved decisions in section 7)
2. `project_plan/GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md`
3. `results/group3_b7u1a_checkpoint_manifest.json` and its referenced snapshot under `artifacts/group3_b7u1a_checkpoint/20261028T061125Z/` (verify actual path/manifest, do not assume it exists)
4. `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`, especially security section 7
5. `project_plan/GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md` (apply A0 and A3 as requirements for this task)
6. Existing `prompts/task_4.B7u3_execution_request_boundary.md` if present. Treat this document as the authorized, expanded execution specification; preserve that earlier prompt unchanged.
7. `results/group3_b7u1_reproduction_probes.json`; `tests/test_confirmed_query_api.py`, `tests/test_confirmed_query_contract.py`, `tests/test_b7t_proposal_policy.py`; `src/api/app.py`, `src/api/query_contract.py`, `src/api/service.py`, `src/api/static/app.js`, `src/api/static/index.html`, plus actual related config and test infrastructure.

## Source baseline and non-interference (A0)

Reported baseline at B7u1a: `main` HEAD `62e23fb`; 69 tracked deletions, 14 tracked modifications, large untracked B7 candidate; non-Git checkpoint of 198 files and manifest; `doctor` PASS; **portable 5,120 passed, 38 failed, 39 deselected**, all 38 in `tests/test_b7t_proposal_policy.py`; focused **313 passed / 38 failed**. These are historical numbers to reproduce or explain, NOT permission to suppress failures.

Before any edit:

- Record `git status --porcelain=v1`, branch/HEAD, worktrees, file SHA-256 for every anticipated touched path, and SHA-256 for `.env.example`, `Progress.md`, index config, B7s/B7t manifests/results/ledgers and B7u1a checkpoint manifest. Validate checkpoint manifest and sample file recovery in a temporary directory; **never restore onto live sources**.
- Make a local, ignored, path-preserving **pre-edit backup** of affected working-tree files with a machine-readable hash manifest; verify copied bytes. This is necessary because uncommitted files have no Git rollback point. Do not alter the B7u1a snapshot.
- Preserve tracked deletions, unrelated untracked files, `.env.example`, `Progress.md`, and separate worktree. No `git add`, `commit`, `tag`, `push`, `reset`, `restore`, `clean`, or blanket formatting.
- No package/model/data download, installation, protected TEST access (budget remains 0/3), paid/live provider calls, AWS, index/SQL write, crawl, or network exposure. Use fake retriever/provider and owned loopback TestClient/browser only. Prevent pytest cache/bytecode where practicable.
- Existing 38 B7t failures remain **visible and failing**; do not edit, delete, skip, `xfail`, relax their assertions, alter frozen test oracles, or mislabel the suite green. Every other unexpected failure is a new regression. If any of the 38 changes status, report explicitly and investigate rather than normalizing it.

## Objective, architecture, and security contract

Secure **all execution-capable API routes** under the approved local-only, single-user deployment profile:

- Default **legacy `POST /query`**, which consumes original prose and can reach dense/XBRL/provider.
- Opt-in confirmed **`POST /query/execute`**, which consumes canonical typed task plus confirmation.
- `POST /query/prepare` must remain backend-side-effect-free, and needs defensive input controls appropriate to the chosen transport/session design.
- Do not change the factory's default `legacy` setting, turn legacy into confirmed mode, block legitimate loopback use unexpectedly, or silently fall back between modes. Both modes must share a well-tested pre-backend request boundary, with their substantive routing semantics unchanged.

**Threat model:** unauthenticated clients, arbitrary Origin/Host, cross-origin browser requests, non-JSON simple content types, forged/replayed digests, crafted/oversized/duplicate-key JSON, racing execute calls, stale UI state, and potentially proxied/LAN exposure. A plain digest is only a stale-content checksum; it is not permission, identity, human-click proof, session binding, or replay control. CORS alone is insufficient. Distinguish HTTP acceptance, browser ability to deliver request, browser ability to read response, and real backend/resource costs. No claim of an existing full CSRF exploit is authorized by TestClient-only observations.

### Phase 1 — Characterize, then write failing tests (A3)

Build an explicit route-by-route behavior matrix **before changing behavior**. Fake backends, per-request counters, response status/body, error and cache effects. Include for both modes where applicable:

- `application/json`, `text/plain`, `application/x-www-form-urlencoded`, `multipart/form-data`, missing/incorrect Content-Type and charset; OPTIONS/preflight; content-type parameter variations.
- Same-origin valid Origin, untrusted Origin, `Origin: null`, absent Origin; Host mismatch, localhost aliases, `127.0.0.1`, IPv6 loopback if supported; `Host: evil.invalid`; `Origin` spoofing limitations for non-browser clients.
- Large bodies (bytes cap checked **before** JSON allocation), invalid UTF-8, malformed JSON, top-level primitive/list, duplicate JSON keys at any depth, excessive nesting, surprising types including bool-as-int, unknown fields.
- Confirmed execute without preceding prepare; digest minted on another instance; forged/stale/edited digest; replay sequentially and concurrently; expiration; cross-session plan; multiple browser tabs; in-flight retries; restart (where meaningful).
- Legacy direct retrieval attempt from outside the accepted local/request boundary.
- Verify preparation has **0 dense, XBRL, provider and cache mutations**, and rejected execute/legacy requests have **0 backend calls**. Record exact observations, not conjecture. Maintain frozen snapshots of characterization outputs separately from candidate results.

Implement deterministic tests using the existing pytest/FastAPI fixtures. Avoid fixed-delay timing assertions; inject barriers/events for races. Tests must first demonstrate pre-patch acceptance or a missing control, then pass with controls. Clearly label any not reproducible in test tooling.

### Phase 2 — Design note and narrow architecture choice

Before implementation write `project_plan/GROUP3_B7U3_EXECUTION_BOUNDARY_DESIGN.md` describing:

- Local-only deployment: loopback bind requirement, explicit accepted Host set, origin policy, CLI/missing-Origin policy, reverse-proxy/non-browser bypass assumptions; never claim Host/Origin alone authenticate a script. No network/shared exposure authorized. Document unsafe existing `--host 0.0.0.0` example and provide a safe `127.0.0.1` local command; choose how to prevent accidental non-loopback binding (fail-closed startup validation or an explicit non-default opt-in gate, without silently breaking test factories).
- Request content policy: strict `application/json` for state-changing POST, byte cap before parsing, duplicate-key rejection, bounded nesting, consistent 4xx transport errors, no raw echo or secret leakage. Explain JSON error handling at middleware/app boundary, including both modes and prepare.
- Single-user local session mechanism: unpredictable server-issued secret/capability bound to an owned loopback client; secure delivery/retention to same-origin UI, rotation/expiration, failure on cross-session replay. Decide whether a cookie-bound session plus CSRF token or an equivalent header-bound non-cookie local capability is simpler; demonstrate that the header cannot be sent by a hostile simple cross-site form and that same-origin UI can supply it. `Origin` policy is defense in depth, not sole auth. Account for CLI integration explicitly without allowing missing Origin to bypass all authorization. Do not create an unsolicited multiuser login system.
- Confirmed plan: short-lived server-issued random plan ID/token bound to canonical task hash, source revision/hash, catalogue/tag/contract/template versions, session and creation time. Keep digest for stale detection but not as an auth token. Preparation must be mandatory for confirmed execute. Design server-side storage and bounded retention with no secrets in logs or API responses other than the minimal client capability.
- Atomic consume/idempotency: two simultaneous execute requests must invoke provider **at most once**; duplicates return the same in-flight/completed result or a defined retryable status, never re-execute. Define behavior on network failure and process restart; **do not promise exactly-once external billing after crash**. Bound cache, TTL, pending state and memory. Do not use a process-local lock to claim multi-worker safety: fail closed for unsupported multiworker mode or explicitly implement safe shared storage only if already approved and available. Define legacy request replay behavior separately: legacy cannot require a confirmed preview without a product redesign, but it **must** have an authenticated/authorized request boundary and bounded rate/concurrency; state clearly what duplicate legacy submissions can still do under a single-user local profile.
- Preserve observability: redact secrets/PII; associate request ID, plan/execution ID, task hash, backend deltas, route and refusal reason. Avoid duplicate backend action on rejected requests.

If a sound local session/confirmation mechanism cannot be designed within existing dependencies and constraints, STOP with a NO GO and tests/design evidence; do not install a framework or fake security using only SHA-256, CORS, or a UI-disabled Run button.

### Phase 3 — Narrow implementation

Implement the approved design with small shared request-boundary code reused by both modes. Prefer a new targeted module under `src/api/` plus necessary adjustments to `src/api/app.py`, `src/api/query_contract.py`, `src/api/static/app.js` and minimal configuration/docs/tests. Touch `src/api/service.py`, schema, or `index.html` only if justified by the design and captured in file allowlist. Do not change `src/router/*`, retrieval, caches, vector index, XBRL SQL, financial-answer semantics, prompt templates, alias resolver, or unrelated generation/output behavior. **Output punctuation/emoji policy is for B7u4, not this task.** Do not claim content/citation fixes here.

Preserve:

1. Explicit CIK, FY, 10-K, enabled tag, supported separate year windows; no bool/coercion escape.
2. No unscoped dense search or fallback on zero hits; structured XBRL never falls through to dense.
3. Per-row scope/evidence verification on retrieval and cache hits; citation and input guards.
4. `prepare` never calls retriever/XBRL/provider; legacy route stays legacy, confirmed route stays confirmed.
5. UI preview/Run edits invalidate confirmation; backend revalidates same canonical task, source and scope at execute time.
6. Existing `status/reason` semantics wherever feasible; security/transport errors are separately typed and documented, without exposing secrets.

Do not expand task capability, auto-select companies, trust natural-language proposal fields as authority, add another model, or address B7t failures by altering their tests. Any required change to a frozen contract must be called out in a compatibility table with tests and rollback behavior.

### Phase 4 — Adversarial validation (must be runnable offline)

Provide targeted tests for:

- Request transport and boundaries: content types, encodings, body bytes, duplicate keys (nested too), nesting, malformed payloads, Host/Origin including null/absent, headers, credential/session behavior, and legacy vs confirmed mode.
- Execution: same-session happy path; missing/expired/edited/foreign/consumed plan; no prepare; changed version identity; sequential replay; concurrent execute from two requests; UI double-click; retry after timeout; server restart; multiworker fail-close or documented supported storage.
- Browser-visible security: fake-backend local browser tests if possible; trusted keyboard/mouse; CORS preflight vs simple request delivery; no resource use from disallowed requests; no false assurance from response unreadability alone. If real browser automation is unavailable, report NOT TESTED and keep exposure NO GO, don't invent a pass.
- Legacy positive path with bounded local client and forbidden/negative legacy requests. Legacy must not become accidentally unreachable or have its financial routing altered.
- Fault injection: producer/provider errors, cancel during in-flight, expired pending entries, unsupported origin, spoofed Host, cache hit replay, malformed auth token. Verify counters from server-owned instrumentation, not accumulated client spy totals.
- Re-run existing scope, XBRL, dense, citation, and confirmed-mode integrity tests, plus full portable suite. Mutation-test at least: removed session check, removed Content-Type check, removed plan consumption, removed byte limit, and duplicated provider invocation. Test suite must detect each mutation; revert mutants to the local B7u3 implementation without touching historical frozen artifacts.

Keep raw and corrected outcomes distinct in **valid JSONL** or explicitly documented single JSON structure, not concatenated JSON objects disguised as one `.json`. Test harness state must wait on actual network/state completion, not arbitrary sleep. Treat a failed test as failure; distinguish defective harness with independently reproducible server trace.

## Acceptance gates — independent verdicts

| Gate | Required result |
|---|---|
| G0 baseline | B7u1a checkpoint verified, pre-edit backups intact, old 38 failures explicitly enumerated |
| G1 transport | Untrusted/invalid transport cannot invoke dense/XBRL/provider; all execution routes share required controls |
| G2 auth/session | No execution with missing/invalid/foreign client authority; legitimate local same-origin/approved CLI path works |
| G3 confirmed plan | No execute without server-issued matching, unexpired prepared plan; digest alone never sufficient |
| G4 replay/concurrency | At most one provider invocation per accepted confirmed execution, including concurrent duplicate requests; transparent fail-close on unsupported multiworker/restart cases |
| G5 legacy compatibility | Authorized legacy `/query` still works and retains scope/route behavior; untrusted legacy requests rejected pre-backend |
| G6 data safety | No altered scope, citation integrity, vector/SQL data, caches' security keys, or structured-to-dense fallback |
| G7 regressions | Zero **new** portable failures; baseline 38 B7t failures remain disclosed. Doctor PASS. No mass baseline rewriting |
| G8 preservation | Frozen inputs, `.env.example`, `Progress.md` unless explicit authorized append, B7u1a manifest/snapshot and unrelated Git state unchanged |
| G9 external/browser | Exact test coverage and limitations stated; local-only validation never called public-deployment certification |

Any gate failure => **B7u3 NO GO** for promotion; you may report isolated successful subparts, but do not bypass the failing gate. If request boundary cannot be secured for legacy without changing its contract, STOP and present alternatives rather than leaving it exposed while declaring success.

## Deliverables and audit report

Create only necessary new files and tests, with meaningful names, including:

- `project_plan/GROUP3_B7U3_EXECUTION_BOUNDARY_DESIGN.md` (threat model, mechanisms, supported profiles, limitations)
- `project_plan/GROUP3_B7U3_EXECUTION_BOUNDARY_REPORT.md` (before/after matrix, diff, test results, security caveats, component GO/NO GO)
- `results/group3_b7u3_request_boundary_validation.json` (machine-readable summary, valid one-document JSON)
- `results/group3_b7u3_request_boundary_cases.jsonl` (append-only per-case traces including raw errors and adjudications)
- `tests/test_b7u3_execution_request_boundary.py` and additional named test modules only if necessary.

Before editing, list the exact permitted production files in the design document; at the end report every touched, created or deleted path with pre-/post-hash, and justify scope deviations. Verify expected frozen hashes and B7u1a checkpoint at the end. Do not append `Progress.md` without separate permission: provide a ready-to-paste entry in the report instead.

Final response in this exact order:

1. **B7u3 verdict**: GO for local-only candidate integration / CONDITIONAL GO / NO GO; explicitly **NO GO for public/network release**.
2. Preflight and checkpoint hashes, changed and preserved files, implementation boundary.
3. Design and security guarantees versus limitations (do not claim protection that tests do not establish).
4. Security test table with denominators, backend counters, replay/concurrency traces, test environment.
5. Focused + portable + doctor results; list remaining **38 known B7t failures** separately from new failures.
6. Browser verification actually done/not done; legacy route actually tested/not tested.
7. No-paid-call/no-protected-TEST/no-index-write/no-Git-write accounting.
8. Remaining owner/security decisions and next approved milestone candidate; **do not start B7u2 or B7u4 automatically**.

STOP if instructions conflict with immutable sources or user policy and explain the conflict. Otherwise implement and test within the authorized local-only scope.

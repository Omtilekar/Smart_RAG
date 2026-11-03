# Group 3 B7u3a — Browser and security report

Date 2026-10-29. Same agent lineage as B7u3; **not independent**. Companion: [design and test-exception review](GROUP3_B7U3A_REQUEST_BOUNDARY_DESIGN_AND_TEST_EXCEPTION_REVIEW.md). Machine-readable: `results/group3_b7u3a_security_matrix.json`, `results/group3_b7u3a_browser_cases.jsonl` (JSONL, 20 records, raw + reruns + adjudications), `results/group3_b7u3a_baseline_and_integrity.json`.

## Verdict: CONDITIONAL GO — not GO. NO GO for public/LAN/network release.

| Gate | Result |
|---|---|
| 1 default enforcement, both modes | **MET** |
| 2 cache-test edit justified; boundary-on cache test | **MET** |
| 3 real browser, wide **and narrow**, correct task/source association | **NOT MET**: narrow viewport **NOT RUN**; New chat leaves a ready plan and the old question (pre-existing) |
| 4 B7u3 matrix/mutants sensitive; unauthorised requests 0 backend | **MET** |
| 5 no new failure nodes; doctor passes | **MET** (38 identical IDs) |
| 6 snapshot/frozen files identical; edits minimal and hashed | **MET** |

B7u4 prerequisite: the boundary itself is ready for B7u4 to build on; the two unmet gate-3 items need a working viewport method and B7u4's reset fix. Nothing was started beyond B7u3a.

## 1. Default enforcement (before / after, fake backends, injected dependencies, ordinary `create_app(...)`)

| Probe | Before (B7u3 `auto`) | After |
|---|---|---|
| Legacy `/query`, plain client, no session | 200 `answered`; dense 1, provider 1 | 401 `session_invalid`; **0/0/0** |
| Confirmed execute, valid digest minted elsewhere, `text/plain`, `Origin: null` | 200 `answered`; dense 1, provider 1 | rejected (401/403/415); with a session: `plan_invalid`; **0/0/0** |

Mechanism: `create_app(request_boundary=None)` → `DEFAULT_REQUEST_BOUNDARY="enforce"` regardless of injection; `"auto"` removed. The one opt-out `"off"` is explicit, warns, and is refused when `dependencies is None` (so `uvicorn --factory`, real-dependency starts and `local_server` cannot run without the boundary). `local_server` always enforces, binds loopback, has no opt-out flag. **Residual:** an in-process caller that injects its own dependencies can still pass `"off"`; that cannot be prevented inside one interpreter.

Test migration: one named table in `tests/conftest.py` (15 modules, a reason each) gives those modules the explicit test-only default `"off"`; `test_b7t_proposal_policy.py` and 14 others stayed byte-identical. Enforced HTTP paths for both modes: `test_b7u3_*` (170 tests) and `test_b7u3a_*` (19).

## 2. Cache integration test review

| Original intent | B7u3 edit | Decision | New tests | Result |
|---|---|---|---|---|
| Real factory + lifespan, legacy `/query` ×2: one dense call (cache hit), provider ×2, status shows 1 miss | added `request_boundary="off"` after a 403 | **Revised**: it is a deployment-like HTTP path; it now uses a loopback client, mints a session and sends the token, every original assertion unchanged; `"off"` is impossible there | `test_boundary_on_cache_integration_with_injected_dependencies_is_scoped_and_bad_requests_cost_nothing`: 2 identical queries → 1 dense + 2 provider; different FY → new dense call; filters `[2019, 2018]`, cik 111; citations `d1.htm`/`d2.htm` only (no cross-FY reuse); 5 bad requests (401/415/403/403/400) → counters and plan store unchanged | pass |

The B7u3 403 and the `"off"` edit remain documented in the B7u3 report.

## 3. Security matrix

B7u3's 105 pre-patch / 109 post-patch matrix cases are unchanged evidence. B7u3a adds, all with per-test spies (0/0/0 on every rejection): default-enforcement characterization before/after; exactly **64 KiB passes transport** and **64 KiB + 1 → 413** (declared and chunked); exec-rate edge (N ok, N+1 429, prepares not counted; defaults 65,536 B / 30 per min / 4 concurrent asserted); loopback entrypoint behaviour; GET-navigation rule. **Mutants:** B7u3's 10/10 still detected; two new (default enforcement removed; `"off"` allowed on the real-dependency path) detected 2/2.

## 4. Real browser run

Real Chrome (Claude-in-Chrome extension) against an owned fake-backend server on 127.0.0.1:8000, counters on :8001 (separate process port, not the app). Scenario matrix and expectations were written **before** the first action (`artifacts/group3_b7u3a_logs/browser_matrix_plan.txt`). Scored interactions used real mouse and keyboard events; page-origin `fetch` was used only where a human cannot do the thing (identical resend, simultaneous duplicates, cross-origin attempts) and is counted separately; `javascript_tool` only read state. Counters and the request trace come from the server, per scenario after a reset. Viewport actually measured: **innerWidth 1023, innerHeight 1018, DPR 1.25**.

| # | Scenario | Result |
|---|---|---|
| S01 | load + session | PASS: `POST /session` from page (same-origin, no token) 200; later calls carry token, `application/json`, Host 127.0.0.1:8000, peer loopback |
| S02 | source-only question | raw FAIL on the "Run disabled" expectation because the form was still pre-filled from earlier input (scenario precondition defect); **rerun on a clean page PASS**: Run disabled, prepare only, 0 backend. Both kept |
| S03 | Preview → Run | PASS: 1 execute, dense 1, provider 1, filter `{cik:111, fiscal_year:2019}`, accepted scope shown, citation `d1.htm::chunk1` |
| S04 | keyboard | PASS: Enter on Preview previews only (focus stays); Tab to Run + Enter → 1 execution |
| S05 | real double-click on Run | PASS: 1 execute request, provider entered once (second click swallowed by the UI) |
| S06 | edit after Preview | PASS: Run disabled at once ("Edited. Preview the scope again."); clicking it sent no request |
| S07a | New chat with a ready plan | **FAIL (pre-existing)**: messages clear but the scope panel, the old original question, the readback and the ready plan persist, and **Run stays enabled** |
| S07b | New chat while pending | PASS for attribution (late result discarded, 1 execution); **but** Run re-enables for the stale consumed plan (same defect) |
| S08 | resend ×3; 2 concurrent | PASS (scripted): provider once; replay headers `false,true,true`, same execution id. Concurrent: second returned `replay=true`, **not 409** — the single-worker server serialises the requests (the 409 path needs real parallelism; unit-tested only) |
| S09 | hostile delivery | PASS: from `http://localhost:8000` to `127.0.0.1:8000`, Chrome **delivered** the simple POSTs (`/session`, no-cors text/plain and form `/query`) and the server answered 403 (`Sec-Fetch-Site: cross-site`), 0 backend; the `/session` reply was **unreadable** to the foreign page (`Failed to fetch`); JSON/custom-header attempts died at preflight (OPTIONS 403, the POST was never delivered). Shell probes with `Origin: null`, untrusted Origin, `Host: evil.invalid` → 403, `text/plain` → 415, no token → 401. Delivery, acceptance and readability are therefore three separate observations |
| S10 | session loss | PASS: after a server restart Run → 401, 0 backend, clear message, no token text in the page; next Preview refreshed the session and retried; the following Run executed once |
| S11 | viewports | **NARROW NOT RUN**: `resize_window` reported success twice (390 and 600 wide) but `innerWidth` stayed 1023. Wide: only 1023 CSS px was measured (no horizontal overflow, scrollWidth 1023); not ~1280 |
| S12 | provider error | PASS: UI showed "generation provider is temporarily unavailable", no stale answer; retry on the consumed plan showed "previous run … failed … preview again"; provider entered once |

**Harness controls:** `scripts/score_group3_b7u3a_browser.py` scores the records against the frozen expectations; the known-correct control passes and 6 seeded mutants (duplicate provider call, wrong FY, wrong CIK, unauthorised backend work, double execute, dense fan-out) are all flagged. Its only three violations on the real records are S02-raw, S07a and S07b-stale. Raw records are never rewritten; adjudications are separate lines.

**Defects found by running things (history kept):**
1. *Browser:* top-level navigation to `/` returned 403 `cross_site_request` — my `Sec-Fetch-Site` check covered GETs. Reproducing test failed 2 of 4 params; fixed to apply only to state-changing methods.
2. *Full suite:* my first final portable run was red with 408 failures (370 beyond the known 38) because the conftest exemption was function-scoped while five exempted modules build apps in module-scoped fixtures; corrected and rerun.
3. *Earlier in the task:* two regressions from B7u3 (an AST `.get(` guard, and the 403 in the cache test) — see the B7u3 report.

## 5. Test results

| Run | Result |
|---|---|
| `dev.py doctor` | all required PASS |
| Focused (B7t, contract, API, B7n) | 38 failed / 313 passed |
| Portable | **38 failed / 5,309 passed / 39 deselected** (start of task: 38 / 5,290 / 39) |
| B7u3 + B7u3a + cache test | 190 passed |

The failing node IDs are identical to the start-of-task baseline (and to B7u1a): all 38 in `tests/test_b7t_proposal_policy.py`; **new failing IDs: none**. The suite is not green.

## 6. Files (SHA-256 first 16, before → after)

Edited: `src/api/app.py` 0bcc4f08… → cfee9a6b…; `src/api/request_boundary.py` 13e3834b… → f858a10b…; `src/api/local_server.py` 4bcc3710… → 7c6d1951…; `tests/conftest.py` 8a6c0e27… → 57210fa2…; `tests/test_api_retrieval_cache_integration.py` 9d5c0f53… → b3f84197…; `tests/test_b7u3_execution_request_boundary.py` (my own B7u3 tests that pinned `auto`) c5471c2e… → 1cb560cf…. **Not changed:** `app.js` (7e16d2cd…), `index.html`, `schemas.py`, `query_contract.py`, `service.py`, `tests/test_b7t_proposal_policy.py`. Created: `tests/test_b7u3a_default_enforcement.py`, `scripts/serve_b7u3a_fake_backend.py`, `scripts/score_group3_b7u3a_browser.py`, this report, the design review, three results files. Allow-list deviation: `tests/conftest.py` was not on the list; it is the single place that keeps the other test files untouched. Backups: `artifacts/group3_b7u3a_preedit_backup/20261029T171838Z/` (verified); B7u3 backup and the B7u1a snapshot (198/198, manifest `fc93bfa4…`) verified intact; `.env.example`, `Progress.md`, index config and B7s/B7t artifacts unchanged. Saved wide-viewport screenshot (local): `C:\Users\omtil\AppData\Local\Temp\claude-chrome-screenshots-KoMUYn\screenshot-1793295498278-0.jpg`. Server traces and logs: `artifacts/group3_b7u3a_logs/`.

## 7. Limitations

Another local process can mint a session (single-user local profile). An in-process caller that injects dependencies can pass `"off"`. A crash after the provider call leaves `execution_outcome_unknown`; exactly-once billing is not claimed. A real single-worker server serialises requests, so duplicates replay rather than getting 409. Browser findings are from one Chrome at 1023 px, one run, by the implementing agent; narrow viewport, other browsers, a real network stack (rebinding), reverse proxies and multi-worker were not tested. This is not a certification for public or LAN deployment.

## 8. Ready-to-paste `Progress.md` entry (not applied)

```text
## 2026-10-29 — Group 3 B7u3a: default enforcement + real-browser verification
- Request boundary is now ON by default for every app (injection no longer exempts); "off" is explicit, warns, and refused on the real-dependency path; local_server always enforces. Tests migrated via one named exemption table in tests/conftest.py; cache integration test revised to use a real session.
- Real Chrome run vs fake backends: S01-S06, S08-S10, S12 pass; found and fixed a Sec-Fetch-Site GET-navigation bug. NARROW VIEWPORT NOT RUN (resize ineffective). Pre-existing: New chat leaves a ready plan and the old question (B7u4 blocker).
- Portable 38 failed (same 38 B7t IDs) / 5,309 passed. CONDITIONAL GO local-only; NO GO public/network.
```

## 9. Next

B7u2 only after review. B7u4 needs: a working narrow-viewport method, and the New-chat/source/confirmation reset it already owns. Neither is started.

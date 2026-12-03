# Group 3 B7u3a — Default-enforcement design and test-exception review

Written **before any source edit** (the pre-edit backup `artifacts/group3_b7u3a_preedit_backup/20261029T171838Z/` and the baseline portable run were taken first; no `src/` or `tests/` file had changed when this note was written). Same agent lineage as B7u3; not independent.

## 1. What B7u3 actually did (checked against source)

- `create_app(request_boundary="auto")`: enforce iff `dependencies is None`. So any caller that injects dependencies — including a caller injecting *real* ones — silently loses the boundary. The B7u3 report states this caveat accurately; the problem is the default, not the report.
- `python -m src.api.local_server` passes `"enforce"` explicitly and refuses non-loopback `--host`. It has no opt-out flag.
- App-construction paths that can reach `POST /query` or `/query/execute`: `create_app()` (and its uvicorn `--factory` use), `local_server.main`, 16 test modules with fakes, and 13 historical `scripts/*` (replay/smoke/validate_group3_*), which build fake-backed apps with plain TestClients. Those frozen scripts are not edited; after this change they would need `request_boundary="off"` to be re-run (documented limitation, not a regression in a test).
- Default mode is still `legacy`; `confirmed_scope_v1` is opt-in. Unchanged.

## 2. Decision

1. **Default is enforce for every app.** `create_app(request_boundary=None)` resolves to the module constant `DEFAULT_REQUEST_BOUNDARY = "enforce"` at call time. Injection no longer matters. The value `"auto"` is removed and raises `ValueError` (so no one assumes the old meaning).
2. **One explicit opt-out: `request_boundary="off"`.** It logs a WARNING at construction ("request boundary DISABLED; test-only"). It is **refused when `dependencies is None`** (the real-deployment build path), raising `ValueError`, so `uvicorn --factory`, `local_server` and any real-dependency start cannot run without the boundary. `local_server` additionally has no flag for it and always passes `"enforce"`.
3. **Residual, stated plainly:** an in-process Python caller that injects its own dependencies can still pass `"off"`; there is no way to forbid that inside the same interpreter. It must be explicit at the call site.
4. **Test migration without editing 15 frozen-ish test files.** A single autouse fixture in `tests/conftest.py` sets `DEFAULT_REQUEST_BOUNDARY = "off"` only for the modules in one named table, `BELOW_BOUNDARY_MODULES`, each with its reason (they test routing, scope, guard, output or UI-serving logic with injected fakes through a plain TestClient, below the HTTP request boundary). Modules not in the table — `test_b7u3*`, `test_b7u3a*`, and the cache integration test — get the real default. This keeps `tests/test_b7t_proposal_policy.py` and the other 14 files byte-identical (the alternative, editing each fixture, would touch the B7t file; an environment-variable opt-out was rejected because it is invisible at call sites and could leak into a real process). Every execution-capable mode keeps an enforced HTTP path: the B7u3 module and the new B7u3a module.
5. **Cache integration test: revise, not exempt.** See section 4.
6. **Everything else from B7u3 is unchanged:** 64 KiB cap, 30/min and 4 concurrent legacy caps, session, plan, replay, headers, error shapes.

## 3. Permitted files

Edit: `src/api/app.py`, `src/api/local_server.py`, `tests/conftest.py` (additive fixture; not in the original allow-list, needed for decision 4), `tests/test_api_retrieval_cache_integration.py` (revision after diff review), `tests/test_b7u3_execution_request_boundary.py` (my own B7u3 tests that asserted `auto`), `src/api/static/app.js` **only** if the browser run reproduces a boundary/session UI defect. `src/api/request_boundary.py` only if a test reveals a defect. Create: `tests/test_b7u3a_default_enforcement.py`, `scripts/serve_b7u3a_fake_backend.py` (owned loopback fake-backend server for the browser run), reports/results under `project_plan/` and `results/`, traces under ignored `artifacts/group3_b7u3a_*`. Nothing under retrieval, generation, router, XBRL, index, B7s/B7t artifacts.

## 4. Review of the `tests/test_api_retrieval_cache_integration.py` edit

| Item | Finding |
|---|---|
| Original intent | Build the app through the **real factory and lifespan** (`create_app(settings=...)`, dependencies produced by the patched `build_production_dependencies`), POST the same legacy `/query` twice, and assert: first and second are `answered`/dense; exactly **one** retriever instance and **one** dense call (second is a cache hit); the provider is called **twice** (cache skips retrieval, never generation); `/status` shows cache enabled with 1 miss. |
| B7u3 edit | Added `request_boundary="off"` to the one `create_app` call (backup `f25f3edc…` in `artifacts/group3_b7u3_preedit_backup/20261029T162052Z/tests/`). Cause of the original 403: deployment path + plain TestClient (Host `testserver`, peer `testclient`, no session). |
| Is it below the HTTP boundary? | No. It uses HTTP `/query` through the real factory and lifespan, i.e. a deployment-like path. It never needed the boundary to be off; it needed a valid local client. The B7u3 opt-out was too blunt. |
| Decision | **Revise**: remove the bypass; construct the client as a loopback client, mint a session, send `X-Session-Token` and JSON content type; keep every original assertion unchanged. Under decision 2, `"off"` with `dependencies is None` is now impossible, so the test cannot regress to bypassing. |
| New tests | `tests/test_b7u3a_default_enforcement.py`: a separate **injected-dependency** cache test under the ordinary default factory (session → two legacy queries → one dense call, two provider calls, filters scoped, no cross-CIK/FY reuse across different scoped questions) and bad-request variants that touch **zero** backends. |
| Failure history | Kept: the B7u3 report documents the 403 and the `"off"` edit; this note supersedes the edit rather than erasing it. |

## 5. Characterization first

Before changing `app.py`, `tests/test_b7u3a_default_enforcement.py` includes a regression marked `pre_fix_characterization`: with the current code, `create_app(dependencies=fakes, query_contract=...)` plus a plain TestClient executes legacy `/query` and a valid-digest unprepared confirmed execute with the spies showing backend calls. It is run once against the unchanged code and its output recorded in `results/group3_b7u3a_security_matrix.json`; after the fix the same assertions are inverted (0 dense/XBRL/provider calls).

## 6. Outcome appendix (added after the run; sections 1-5 above are unchanged)

- Implemented as designed, with two corrections found by running things: (1) the conftest exemption had to be **module-scoped**, because five exempted modules build their app in `scope="module"` fixtures — the first full portable run was red with 408 failures (370 beyond the known 38) until fixed; (2) the real-browser run found that `Sec-Fetch-Site` was applied to GET navigations, returning 403 for the static page; it now applies to state-changing methods only (reproducing test first).
- The exemption table has 15 modules; `tests/test_b7t_proposal_policy.py` and 14 others stayed byte-identical. The cache integration test was revised, not exempted.
- `src/api/static/app.js` was **not** edited: the browser run found no boundary/session UI defect. The stale New-chat state it did find is a pre-existing product issue, recorded as a B7u4 blocker.
- Historical scripts (`scripts/validate_group3_*`, `smoke_*`, `replay_*`) that build fake-backed apps with a plain TestClient were not edited and would now need `request_boundary="off"` to be re-run.

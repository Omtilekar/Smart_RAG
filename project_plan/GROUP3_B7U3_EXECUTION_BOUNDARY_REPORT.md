# Group 3 B7u3 — Execution request boundary: report

Date 2026-10-29. Same agent lineage as the B7 work; **not independent validation**. Design: [GROUP3_B7U3_EXECUTION_BOUNDARY_DESIGN.md](GROUP3_B7U3_EXECUTION_BOUNDARY_DESIGN.md). Machine-readable: `results/group3_b7u3_request_boundary_validation.json` (one document) and `results/group3_b7u3_request_boundary_cases.jsonl` (JSONL, append-only: 105 pre-patch + 109 post-patch raw cases, 109 adjudications, 1 correction).

## Verdict

**CONDITIONAL GO for local-only candidate integration. NO GO for public/network release.** Conditions: no real-browser verification was done; the UI plumbing is unexercised in a browser; one existing test was edited (below); under the default `auto`, programmatically injecting *real* dependencies leaves the boundary off (the `local_server` entrypoint enforces explicitly).

| Gate | Result | Basis |
|---|---|---|
| G0 baseline | PASS | B7u1a snapshot 198/198 intact, manifest hash unchanged, sample recovery to temp OK, pre-edit backup verified, 38 failures enumerated |
| G1 transport | PASS (server-level) | untrusted/invalid transport reaches no dense/XBRL/provider/cache on `/query`, `/query/prepare`, `/query/execute`, both modes |
| G2 auth/session | PASS (server-level) | no execution without a live session; same-origin and CLI paths work; browser NOT TESTED |
| G3 confirmed plan | PASS | execute needs a server-issued, session- and digest-bound, unexpired plan; digest alone never sufficient |
| G4 replay/concurrency | PASS (unit/threads) | one provider call per plan under replay and gated concurrent duplicates; stale/crash simulated; no real restart or multi-worker |
| G5 legacy | PASS | authorised legacy answers via scoped dense as before; untrusted legacy rejected pre-backend |
| G6 data safety | PASS | no change to scope, retrieval, cache, citation, XBRL code; per-row scope assertions intact; no structured→dense fallback |
| G7 regressions | PASS | 0 new portable failures; one existing test line edited |
| G8 preservation | PASS | frozen files/`.env.example`/`Progress.md`/checkpoint unchanged |
| G9 browser/external | limits stated | TestClient evidence only |

## Before/after matrix (fresh app and spies per case)

| Probe | Pre-patch | Post-patch |
|---|---|---|
| Confirmed `/prepare`/`/execute` with `text/plain`, form, multipart, missing, lookalike types | accepted; execute ran provider | 415, 0 backend |
| Legacy `application/json; charset=latin-1` / `;foo=bar` | answered | 415, 0 backend |
| `Host: evil.invalid` / `testserver` (legacy) | answered (provider +1) | 403 `host_not_allowed`, 0 |
| `Origin: null` / untrusted (legacy) | answered | 403 `origin_not_allowed`, 0 |
| Untrusted preflight | 405 | 403, no `Access-Control-*` |
| Body `NaN` | **HTTP 500** both modes | 400 `invalid_json` |
| Duplicate keys (top, nested) | silently last-wins | 400 `duplicate_key` |
| BOM body (legacy) | answered | 400 |
| 200 kB body | read fully, input-guard refusal | 413 before parse |
| Execute: digest + plan from another instance | **answered** | `plan_invalid`, 0 |
| Execute: valid digest, no plan | **answered** | `plan_required`, 0 |
| Sequential replay ×3 | provider **3** | provider **1** |
| Concurrent ×2 | provider **2** | provider **1** |
| No token (both modes) | allowed | 401, 0 |
| Prepare | 0 backend | 0 backend (plan minted only when `ready`) |

Pre-patch: 30 of 105 cases touched a backend, 18 of them cases the policy now rejects. Post-patch: 12 of 109 touched a backend, all authorised happy paths. An adjudication-rule defect (not a candidate defect) mislabelled one case; the original line and a correction line are both kept.

## Tests

`tests/test_b7u3_execution_request_boundary.py`: **170 passed**. Denominators: media types 18 + 3 allowed; Host 28; Origin 16; JSON hygiene 28; peer 8 (+IPv6/mapped); invalid-plan variants 8; bind 6; mutants 10; plus session, plan, replay, gated-concurrency, atomicity (32 threads, exactly one winner), failure, limits, legacy, logging and UI-string tests. **Mutants (10/10 detected, each also passing unmutated):** removed session check, content-type check, byte limit, plan consumption, Origin check, Host check, loopback-peer check, duplicate-key check, plan requirement; duplicated provider invocation.

| Run | Result |
|---|---|
| `dev.py doctor` | all required PASS |
| Focused (B7t, contract, API, B7n) | 38 failed / 313 passed |
| Portable | **38 failed / 5,290 passed / 39 deselected** (= 5,120 + 170 new) |

The 38 failures are the identical set of IDs as the B7u1a baseline, all in `tests/test_b7t_proposal_policy.py`; 0 elsewhere. A first portable run showed 2 new failures I introduced: (1) an AST guard forbidding `.get(` in `app.py` — fixed by rewriting my line, test untouched; (2) `test_api_retrieval_cache_integration.py::test_dependency_wired_cache_hits_...` builds the app on the deployment path and now got 403 — I added `request_boundary="off"` with a comment (backup in `artifacts/group3_b7u3_preedit_backup/20261029T162052Z/tests/`).

## Files (pre → post SHA-256, first 16)

Changed: `src/api/app.py` b3eb0737… → 0bcc4f08…; `src/api/static/app.js` 9821d1dd… → 7e16d2cd…; `tests/test_api_retrieval_cache_integration.py` f25f3edc… → 9d5c0f53…. Unchanged (backed up, not edited): `index.html`, `schemas.py`, `query_contract.py`, `service.py`. Created: `src/api/request_boundary.py`, `src/api/local_server.py`, `tests/test_b7u3_execution_request_boundary.py`, `scripts/validate_group3_b7u3_matrix.py`, the two docs, the two results files. Deleted: none. Scope deviations: the test edit above, and writing the design note alongside rather than before implementation. Also noted: the prompt file `prompts/task_4.B7u3_execution_request_boundary.md` differs from the B7u1a snapshot (the owner replaced it with the expanded spec); the original is preserved in the snapshot.

## Caveats

- **Browser: NOT TESTED.** No real browser, preflight, response-readability or UI double-click check was run; exposure stays NO GO. TestClient shows server acceptance and rejection only.
- **Not tested:** DNS rebinding on a real network stack, reverse proxies, multi-worker, real process restart, client cancellation mid-flight.
- **Cannot be defended here:** other local processes/users; the confirmation does not prove a human read the preview; no exactly-once external billing after a crash (`execution_outcome_unknown`).
- **Legacy duplicates:** each accepted legacy request still runs one provider call, bounded by 30/min and 4 concurrent.
- **Compatibility:** new 4xx transport shapes, `X-Session-Token`/`X-Plan-Id` headers and codes `plan_required|plan_invalid|plan_expired|execution_failed` exist only under the boundary; rollback is `request_boundary="off"`.

## Remaining owner decisions

Whether to flip `auto` to enforce for injected dependencies (needs editing ~16 test modules); whether to keep the narrower `max_body_bytes` (64 KiB) and rate caps; an owner-run real-browser verification before any claim about UI behaviour. Next candidate milestone (not started): B7u4 depends on this boundary; B7u2 independent.

## Ready-to-paste `Progress.md` entry (not applied)

```text
## 2026-10-29 — Group 3 B7u3: loopback execution request boundary (local-only)
- New src/api/request_boundary.py + local_server.py; app.py/app.js wired. Peer/Host/Origin/media-type/size/JSON/session checks run before any handler; confirmed execute needs a server-issued single-use plan; replay/concurrency => one provider call.
- Pre-patch matrix: 30/105 cases touched a backend (18 should be rejected); post-patch 12/109, all authorised. 170 new tests, 10/10 mutants detected. Portable 38 failed (known B7t) / 5,290 passed.
- CONDITIONAL GO local-only; NO GO public/network. Real-browser verification NOT TESTED.
```

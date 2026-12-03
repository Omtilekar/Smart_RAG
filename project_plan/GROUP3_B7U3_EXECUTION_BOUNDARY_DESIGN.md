# Group 3 B7u3 — Execution request boundary: design

Date 2026-10-29. Scope: **single-user, loopback-only** (owner decisions 7.2 and 7.6 in [the product contract](GROUP3_B7U1_PRODUCT_CONTRACT.md)). This is not a LAN, shared or public design, and nothing here certifies one. Written by the implementing agent; **process note:** the mechanism choices below were fixed before coding, but this document was written alongside the implementation rather than strictly before it, contrary to the task's ordering.

## 1. Permitted production files (allow-list)

| Path | Change |
|---|---|
| `src/api/request_boundary.py` | **new** — middleware, session store, plan store, limits, bind validation |
| `src/api/local_server.py` | **new** — loopback-only entrypoint |
| `src/api/app.py` | `request_boundary` option, middleware install, `/session`, plan handling in prepare/execute, safe run docs |
| `src/api/static/app.js` | session token + plan header plumbing, messages for new typed errors |

Not touched: `query_contract.py`, `schemas.py`, `service.py`, `index.html`, `src/router/*`, retrieval, caches, index, XBRL SQL, generation/output guards, prompts. One existing test line was changed (section 9).

## 2. Threat model

In scope: unauthenticated callers; any `Host`/`Origin`; cross-origin browser requests including *simple* (no-preflight) ones; DNS rebinding; forged, replayed or foreign digests; oversized, duplicate-key, deeply nested or non-UTF-8 JSON; racing execute calls; stale UI state; a mistaken `0.0.0.0` bind or reverse proxy.

Out of scope / not defended: another process or OS user on the same machine (any local process can fetch a session and call loopback); malware; a reverse proxy on loopback (it makes every client look like loopback — unsupported); multi-worker or multi-host deployment; denial of service beyond the simple caps; the human actually reading the preview (a confirmation proves a client confirmed, not that a person looked).

`Origin` and `Host` are forgeable by non-browser clients and are **never** the authentication. The SHA-256 digest remains a stale-content checksum.

## 3. Mechanisms (all run before any route handler)

Order, cheapest first, each failure typed and body-free: **peer → Host → Origin → Sec-Fetch-Site → (guarded POST only:) media type → declared length → session → rate → in-flight → bounded body read → strict JSON**.

| Control | Rule | Failure |
|---|---|---|
| Peer | TCP client address must be loopback (`127.0.0.0/8`, `::1`, IPv4-mapped). A LAN client cannot forge its source address, so this holds even if the server is bound to `0.0.0.0`. | 403 `client_not_loopback` |
| Host | exactly one `Host`; hostname ∈ {`127.0.0.1`, `localhost`, `[::1]`}; malformed, trailing-dot and look-alike names refused. Defeats DNS rebinding. | 403 `host_not_allowed` |
| Origin | if present: exactly `http://<Host header>`; `null`, other ports, other schemes refused. Absent is allowed (CLI) **but the session is still required**. | 403 `origin_not_allowed` |
| Sec-Fetch-Site | if present: `same-origin` or `none` only | 403 `cross_site_request` |
| Media type | `application/json`, optional `charset=utf-8` only; single header | 415 `unsupported_media_type` |
| Size | `Content-Length` ≤ 64 KiB checked before reading; streamed bodies counted while read (chunked bodies too) | 413 `body_too_large` / 400 `invalid_content_length` |
| JSON | strict UTF-8 (BOM refused), bracket depth ≤ 12 checked **before** `json.loads`, duplicate keys at any depth, `NaN`/`Infinity`, top level must be an object | 400 `invalid_encoding` / `json_too_deep` / `duplicate_key` / `invalid_json` / `json_not_object` |
| Session | header `X-Session-Token` must be a live capability | 401 `session_invalid` |
| Rate | per session: 30/min on `/query` + `/query/execute`, 120/min on `/query/prepare`; 20 session mints/min | 429 `rate_limited` + `Retry-After` |
| Concurrency | ≤ 4 in-flight execution requests | 429 `busy` |

Transport errors use `{"status":"error","error":<code>}` — a separate shape from the business `status`/`reason_code` responses, so existing semantics are unchanged. No error echoes input, tokens or exception text.

## 4. Session capability (header, not cookie)

`POST /session` (hidden from OpenAPI) mints `secrets.token_urlsafe(32)`; only its SHA-256 is stored; TTL 8 h; at most 16 live; per-process memory only. The UI keeps it in a JS variable (never `localStorage`) and sends it as `X-Session-Token`.

*Why a header, not a cookie + CSRF token:* nothing is ambient, so there is no CSRF surface to patch. A hostile page can add a custom header only via a cross-origin `fetch`, which triggers a preflight; the server never sends `Access-Control-*`, and the preflight's untrusted `Origin` is refused anyway. A hostile simple `<form>` POST cannot set the header, carries an untrusted `Origin`, and cannot use a JSON content type. The hostile page also cannot *read* `/session`'s reply (no CORS headers; and its `POST /session` is refused on `Origin`). Same-origin UI code can do all three. Cookies would add SameSite/Secure/CSRF-token obligations for no benefit in a single-user profile.

*CLI:* `POST /session` with no `Origin`, then send `X-Session-Token`. Missing `Origin` bypasses nothing.

*Honest limit:* any process on the machine can mint a session. That is inherent to a no-login local service and is why the profile is "single user, loopback".

## 5. Confirmed plans (single-use, idempotent)

`/query/prepare` returning `ready` mints a server-side plan bound to {session, confirmation digest, task hash}; its opaque id is returned in the **`X-Plan-Id` response header** (headers, not new body fields, so no response schema changes). `/query/execute` requires, in order: valid session → `authorize()` (full re-validation and digest compare, unchanged) → plan lookup → atomic transition under one lock.

| State | Meaning | Next request with the same plan |
|---|---|---|
| prepared | minted, TTL 10 min, ≤ 16 pending per session, ≤ 256 total | `ok` → becomes executing |
| executing | provider/XBRL running | 409 `execution_in_progress` (+ `Retry-After`), **no second call** |
| done | result stored (until TTL) | same result, `X-Execution-Replay: true`, same `X-Execution-Id`, new `request_id`, **no backend call** |
| failed | exception during execution (e.g. provider error) | `execution_failed` — consumed; retrying needs a **new preview** |
| executing, older than 300 s | process died mid-flight or hung | 409 `execution_outcome_unknown`; not re-run |

Rejections that happen before the transition (missing/foreign/expired/edited/unknown plan, stale digest) do not consume the plan. Digest alone never suffices: no plan header → `plan_required`. A plan from another session or app instance → `plan_invalid`.

*Crash and billing:* a crash after the provider call but before `finish()` leaves the plan `executing` → `execution_outcome_unknown`; a deliberate new preview is a new execution and may bill again. **Exactly-once external billing is not claimed.** Replay protection lasts one plan TTL; after expiry the plan is gone (`plan_invalid`).

## 6. Legacy `/query`

Legacy consumes prose and has no preview, so it cannot require a plan without a product redesign. It does get the **full shared boundary** (peer/Host/Origin/media type/size/JSON/session) plus the rate and concurrency caps. What a duplicate legacy submission can still do under the single-user profile: each accepted request runs retrieval and one provider call; repeated identical prose is bounded only by 30/min and 4 concurrent, with retrieval-cache hits reducing but not eliminating cost. Its routing and financial semantics are unchanged.

## 7. Enabling and bind safety

`create_app(request_boundary=...)`: `"auto"` (default) enforces when real dependencies are built (`dependencies is None`) and is off when a caller injects fakes; `"enforce"`/`"off"` force it; a `RequestBoundary`/`BoundaryConfig` enforces with that state. **Caveat:** injecting real dependencies programmatically leaves it off under `auto`; `python -m src.api.local_server` passes `"enforce"` explicitly. `local_server` refuses any non-loopback `--host` (exit 2), runs one worker, disables proxy-header trust. The old documented `--host 0.0.0.0` command was removed from `app.py`. Raw `uvicorn --host 0.0.0.0` can still be typed; the peer and Host checks then reject non-loopback clients, but that is a backstop, not an endorsement.

*Multi-worker:* the stores are process-local. Under several workers a token or plan from one worker is unknown to the others and is rejected (`session_invalid` / `plan_invalid`) — it fails closed and cannot double-execute — but the service would be unusable, so it is **unsupported**.

## 8. Observability

Existing `request_completed` log lines gain `plan_ref`, `execution_ref` (8-hex SHA-256 prefixes) and `task_hash` (12 hex); a replay logs `execution_replayed`. Tokens, full plan ids, digests, prompts and question text are not logged (tested).

## 9. Compatibility table

| Item | Before | After | Rollback |
|---|---|---|---|
| Deployment path (`create_app()` with real deps) | no checks | boundary enforced; clients need `POST /session` + `X-Session-Token` (+ `X-Plan-Id` for execute) | `create_app(request_boundary="off")` |
| Fake-injected callers (16 test modules) | no checks | unchanged (`auto` → off) | n/a |
| `application/json; charset=latin-1`, `;foo=bar`, missing/other media types | accepted on confirmed routes | 415 under the boundary | `off` |
| Duplicate keys / `NaN` / BOM | last-key-wins / HTTP 500 (`NaN`) / accepted | 400 typed | `off` |
| Confirmed execute without prepare | ran | `plan_required` / `plan_invalid` | `off` |
| Replay of one confirmed plan | each replay ran the provider | one provider call | `off` |
| `tests/test_api_retrieval_cache_integration.py:126` | `create_app(settings=...)` | + `request_boundary="off"` (one argument, comment added) | restore from `artifacts/group3_b7u3_preedit_backup/20261029T162052Z/tests/` |
| Business `status`/`reason_code` semantics, response schemas, openapi paths | — | unchanged (new codes `plan_required`, `plan_invalid`, `plan_expired`, `execution_failed` only appear under the boundary) | — |

## 10. Not established

Real-browser behaviour (request delivery, preflight handling, response readability, rebinding on a real network stack); behaviour behind any proxy; multi-worker or restart-with-in-flight-work beyond the unit-level simulation; cancellation of a client mid-flight; public or LAN deployment of any kind. **NO GO for public/network release.**

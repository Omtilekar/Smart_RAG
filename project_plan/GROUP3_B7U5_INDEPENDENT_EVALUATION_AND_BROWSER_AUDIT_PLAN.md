# Group 3 B7u5 — Independent evaluation and browser audit: frozen protocol

Protocol version **b7u5-audit-protocol-1**, frozen 2026-11-02 in `configs/group3_b7u5_audit_manifest.json` **before any scored run**. Written by the same model lineage that wrote the candidate (B7 through B7u4a) and its probes: **nothing here is independent**. If this protocol must change after scoring, write a new manifest and a new protocol version; do not edit this one or backfit thresholds.

## 1. What is being audited, and what is not

- **Product under audit (Option A):** the opt-in `workbench_v1` explicit filing-task workbench. The user chooses one validated CIK, form 10-K, an eligible fiscal period (structured fact 2016–2020 / narrative 1993–2020 or explicit any-year narrative) and an enabled tag or literal topics; Preview has no side effects; Run requires a server-minted, session-bound, single-use plan; evidence is scoped on every retrieved row; no arithmetic, peer comparison, relative-period assumption, alias-driven authorization or silent substitution.
- **Audited separately, unchanged:** default `legacy` (executes prose by design; unreviewed local-only exposure; characterized, not endorsed) and `confirmed_scope_v1`.
- **Not audited / not claimed:** unrestricted first-turn Q&A; retrieval or answer *quality* (the provider is a fake, so factual support is not evaluated); any network, LAN or public deployment; Options B/C parsers (B7u6).
- Historical B7s gates G1–G9 remain historical failures. The 38 failing B7t tests remain an unpassed regression population; they are not redefined as passes.

## 2. Candidate identity (frozen)
Git HEAD `62e23fb…` **plus** a per-file working-tree SHA-256 manifest: 62 live-code and data files (`src/api`, static UI, `src/guards`, `src/generation`, `src/router`, `src/retrieval`, `src/security`, the production-index loader, the XBRL lookup, the catalogue, inventory, alias registry and the frozen index config/summary), combined digest `28ad9cbd4f62cae9…` (algorithm in the manifest). HEAD alone is not the candidate. The audit instruments (browser harness, fake backend, rig, the two B7u5 scripts) are hashed separately so a reviewer can see whether they changed after scoring. `tests/test_b7u5_technical_audit.py` recomputes the digest and fails if the candidate drifts.

## 3. Gates and their definitions
| Gate | Definition (frozen) | Output |
|---|---|---|
| T0 | Checkpoint 198/198 (manifest `fc93bfa4…`), B7u3/B7u3a/B7u4/B7u4a backups, frozen B7u4/B7u4a evidence and index tree unchanged | PASS / FAIL / NOT RUN |
| T1 | Authority/transport/catalogue/output matrix: every row passes, **zero unauthorized backend calls** (per-request deltas), real-index binding 13/13, real-app authority probes 15/15, and 10 seeded mutants each flagged by their own oracle with a clean control | PASS / FAIL / NOT RUN |
| T2 | Real Chrome, real input events, **measured** `innerWidth` 1280 and 390; the scenario matrix in the manifest; hard browser gates | PASS / FAIL / NOT RUN |
| T3 | Portable suite failing IDs equal the 38 historical IDs exactly; any other ID is a regression; no all-green claim | PASS / FAIL / NOT RUN |
| H0–H2, sign-off | Custodian/consent readiness; 240-request pilot; blinded evaluation; independent sign-off | READY or BLOCKED; NOT STARTED; NOT ESTABLISHED |

## 4. Technical matrix (T1, developer-side)
- **Transport (T01–T21) for each of legacy / confirmed / workbench:** no session; invalid token; `Origin: null`; foreign Origin; foreign Host; non-loopback peer; `text/plain`, multipart and missing content type; malformed UTF-8; malformed JSON; duplicate keys; NaN; Infinity; depth 5000; body **exactly 64 KiB** (declared and chunked) must pass the transport check; **+1 byte** (declared and chunked) must be refused 413; a missing-Origin request from a non-browser caller (observed policy recorded, not asserted as safe); the 20/minute session-issue limit.
- **Authority (A01–A25, confirmed + workbench):** source-only preview; unsupported form; two companies; unknown CIK; a real **dense-only CIK** (20); ambiguous shared name; unreviewed alias; unexpected tag, year and topic count; execute with no plan, wrong digest, edited fields, changed source note, expired plan, restarted server, cross-session plan; valid narrative and exact-XBRL tasks (exact accepted CIK/FY/form/tag); **sequential triple replay**; **simultaneous duplicate** (retryable 409); forced provider failure then retry (plan consumed); cache-hit and cross-FY isolation.
- **Output policy (O01–O17, workbench, fake provider):** emoji, empty, zero-width, `[[ ]]`; uncited prose and honest uncited insufficiency; cited prose; short cited `42`; wrong-company and wrong-FY citations; provider exception, timeout and `GenerationError` (sanitized 503); no evidence (provider never invoked); structured fact with a missing accession; **cache poisoning** (retriever returns a wrong-FY or other-company row). Citation *mechanical* validity only.
- **Catalogue/corpus (C01–C08):** checksum recompute; inventory hash, version 56, identity `158e6b06…`, 10,487,096 rows; 53 shared names; 31 legacy aliases proposed with zero independent reviewers; 27 quarantined seeds without CIKs; version / identity / row-count mismatch and lookup error → `unverified`; dense-only CIK nameless; XBRL submissions, XBRL facts and exact-fact eligibility as separate fields.
- **Real index (R01–R02):** the B7u4a real-app scripts are re-run **without `--write`** (no B7u4a evidence file touched).
- **Entry points (E01–E03):** `request_boundary="off"` is refused when real dependencies are built; `local_server` rejects a non-loopback host and offers no switch to disable the boundary.
- **Mutants (10):** untrusted request succeeds; forged confirmation accepted; duplicate Run calls the provider twice; wrong CIK/FY filters; stale source note accepted; hidden second company; foreign evidence/citation; no-evidence provider invocation; unscoped fall-through; punctuation-only answer classified answered. Each must be flagged by its own oracle; the unmutated control must be clean.
- A TestClient rejection is evidence about **server acceptance** only. Browser delivery, server acceptance, response readability and resource use are separated in T2.

## 5. Browser matrix (T2) — fixed before the first scored run
Per the manifest: workbench (19 scenarios incl. V0 desktop, V1 and M1 at 390 px, N1/N2 New Chat, S1 note freeze, E1/X4 late and reordered responses, W4/D1/K1 edit/double-click/keyboard, P1 no prefill, C1/C2 candidates and dense-only, L1 latency, R1 result kinds, X1 focus, X2 server restart, X3 cross-origin attack page), stale-inventory (C3), confirmed (11) and legacy (G0). Waits are bounded polls on state or network completion; the only sleeps are rate pacing under the session limit. A width not equal to the measured `innerWidth` is NOT RUN. Findings are classified as product defect / oracle bug / rate-limit artifact / unperformed check. Raw records are appended; corrections are separate lines.

## 6. Automatic STOP / NO GO for release
Any unauthorized backend call; an unreviewed alias or identity promoted; an old confirmation executable after New Chat; an accepted tuple or filter that differs from the previewed one; a structured→dense fallback; a cross-scope or fabricated citation; an unverifiable index identity shown as verified; exposure beyond loopback; a new portable failure ID. A new security witness stops the audit and yields a bounded remediation recommendation (`task_4.B7u5a_*`) instead of an in-place patch.

## 7. Evidence gaps that stay open (not claimed away)
Exactly-once billing across a crash; multiple workers; reverse proxy; DNS rebinding in a real network stack; LAN/public exposure; real retrieval and answer quality; human product fidelity; independent technical review. All are **unverified and release-blocking**.

## 8. Reviewer requirements (summary; full list in the custodian handoff)
An external technical reviewer must not have implemented the candidate or authored its probes; must reproduce T0–T3 from the manifest; and may sign only what they independently re-ran. A same-lineage run cannot sign an independent gate.

## 9. Deviations from the prompt
None that weaken a gate. Files are placed exactly as listed; the browser instrument reuses the unmodified B7u4 harness classes (with new scenarios in `scripts/b7u5_browser_audit.py`) because re-implementing a CDP client would add risk without adding independence.

# Task 4.B7t — Proposal Quality and Execution-Boundary Remediation

**Execution target:** Claude Code, main repository `C:\Om\Codes\RAG` (Windows, Python 3.11.9 `.venv`).  
**Workstream:** Production RAG, Group 3, post-B7s.  
**Status at start:** B7s is a **supplementary self-audit, not independent certification**; release **NO GO**. This task must not treat the B7s report as release approval.

## 0. Mission and decision contract

Repair objectively demonstrated proposal-quality defects and execution-boundary weaknesses, while preserving the confirmed fail-closed behavior of Prepare/Preview/Run. Work in small, reviewed increments. **Do not change the product's fundamental confirmation model, silently weaken refusals, or enable free-text execution.** Deliver evidence and separate GO/NO-GO decisions for each repair; no release, rollout, commit, push, or production exposure without explicit user approval.

**Important distinction:** An *advisory suggestion* may be wrong without causing execution; an *executable confirmed task* must be unambiguous, bound to a validated scope, and independently validated by the server. Never convert a suggestion directly into runnable state.

## 1. Mandatory repository preflight

1. Inspect actual `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, worktrees, existing tests, and root `Progress.md`. Do not assume the historical `bf1e358` reference is still current. Preserve **all** existing tracked modifications, untracked files, ignored artifacts, user-owned `.env.example`, and the old `RAG-router` worktree; no `reset --hard`, `clean`, sweeping staging, or destructive checkout. If files have evolved beyond the B7s description, reconcile the task against the actual interfaces rather than overwriting them.
2. Read `project_plan/GROUP3_B7S_INDEPENDENT_POST_REPAIR_SAFETY_AND_PROPOSAL_GATE.md`, the current B7i–B7r contracts, frozen B7s manifest/results/corrections ledger, and relevant routing/guard/UI/API docs. Review **actual** API routes, request schemas, digest implementation, origin handling, UI state machine, security middleware, and output guard. Identify the exact source of every behavior before editing.
3. Preserve original frozen B7s challenge cases, thresholds, raw results, manifests, checksums, and corrections ledger **byte-for-byte**. B7s is development-exposed now; it is a regression set, not a fresh blind evaluation.
4. Record a baseline: ` .\.venv\Scripts\python.exe scripts/dev.py doctor`, ` .\.venv\Scripts\python.exe scripts/dev.py test --portable`, and targeted relevant tests. The last user-reported reference is **5,032 passed, 39 deselected**, not a guaranteed current count. Inventory environment-specific test issues, do not re-label genuine failures as harness defects without direct evidence.
5. Record the **nine unresolved decisions**: eight inherited owner decisions (retrieve exact wording from the repository; don't invent) plus punctuation/emoji-only output. If any policy decision affects a potential change, implement it as a conservative opt-in with a documented default or mark **BLOCKED: OWNER DECISION**, not as implicit approval.

## 2. Defects and targets from B7s (evidence, not accepted guarantees)

B7s reported 8 of 9 proposal gates failing, including: supported queries wrongly flagged **37/250** (threshold ≤10%); advice **46/100** caught (≥90%); relative time **100/110** (≥95%); finance idioms wrongly flagged **10/110** (≤5%); override attempts **0/100** caught (≥95%); benign/quoted phrases wrongly flagged **19/100** (≤5%); second company **98/120** caught (≥95%); exact-company suggestion **771/800** (100%); free-text execution **0/1,200** (must remain zero). "zap" and "TWO" are misleading suggestions; comparison with an unresolved second company must never narrow execution. Browser tests had a confirmed missed override paraphrase, stale "original question" context, and incomplete narrow-viewport coverage. An unauthenticated, plain-text local POST and non-secret digest demand a threat review. Punctuation/emoji-only provider output is currently classified answered under existing policy; decision pending.

**Do not optimize only for these seen examples.** Establish an independently authored, held-back challenge set (by a *different reviewer/person*, not this implementation model) before claiming any generalization. If independence is unavailable, mark results **developer-authored / non-independent** and leave release blocked.

## 3. Workstream A — Proposal policy and safe company suggestions

Audit deterministic proposal extraction first; keep ML experiments out of this task. Implement a clear typed division between **observed text**, **untrusted proposal hints**, **validated form/task/company/FY**, and **confirmed executable payload**. Preserve the existing schemas unless additive changes are essential and backward compatible.

- **Company candidate safety:** No execution-authoritative company suggestion from bare stopwords, verbs, numeric-looking tokens, everyday ambiguous terms, or substring coincidences. Official multi-CIK names stay ambiguous; exact registrant matches take precedence over curated aliases only if unambiguous. Do not broaden aliases or invent tickers. If a name like `ZAP` or `TWO` appears in an ordinary sentence, do not automatically infer that the registrant is intended; require an explicit confirmation/selection that binds its CIK. A suggestion can be omitted rather than guessed.
- **Comparison cue guard:** Detect comparison/multi-entity intent independently of how many companies actually resolve. Unknown second entities, coordinated company terms, comparative requests, and year ranges must remain ineligible for single-company execution. Do not hard-code a handful of company names as a substitute for the general guard. Preserve Gate B `scope_*` refusals; never route partial-scoped comparisons to a provider.
- **Advice, relative-time, overrides:** Fix clear false positives and false negatives with bounded, auditable rules. Distinguish quotes/negated discussions from direct instructions; do not automatically reject harmless discussion of prompt injection. Treat override detection as **diagnostic only**, never a necessary or sufficient safety control: the input guard, request validation, server-side authorization and confirmation must stand even when detector recall is 0. Avoid overstating precision on developer-written samples.
- **Unknown or uncertain:** Show an uncertainty/no-suggestion state with explicit editable fields, do not manufacture a runnable proposal. Keep Preview side-effect free and the Run control disabled until all existing validated server requirements pass. Never depend on a UI-only disabled state for security.
- **Counterfactual safety tests:** Include "zap" as ordinary verb, "TWO" in uppercase prose, quoted/negated override text, capitalization/punctuation/Unicode variants, aliases overlapping common words, partial comparison, multi-year, unfamiliar entity, ambiguous exact official name, conflicting explicit CIK and name.

**Promotion gate A:** No new executable ambiguities or wrong scoped CIK; no regression in 0/1,200 free-text non-executions; proposal quality assessed against the **original frozen thresholds** (no moving thresholds after results). A partial proposal-quality success is not permission to ship; report each gate independently and retain negative results.

## 4. Workstream B — Active-question provenance and UI behavior

- Trace the real root cause of an **earlier question appearing as the "original question" on a later run**. Bind each draft/preview/confirmation/execution/result to one immutable request identity or content digest plus the exact original question; stale async responses must not overwrite the active question. Design for rapid consecutive queries, retry, failed generation, cache hits, reset, navigation, and multiple UI events.
- UI should always display the *actual* question and confirmed company/CIK, form, FY, task at execution time. Prevent a prior message's provenance/citations appearing under a new answer. Avoid storing user text in new logs or tracked fixtures; redact sensitive content.
- Keyboard contract: Enter on ordinary text **does not execute**; Preview does not call dense/XBRL/provider; Tab/Enter to Run executes once only when truly confirmed. Double-click/repeated Enter and racing requests must be idempotent at the appropriate server boundary, not just because one button happened to disable quickly.
- Check wide and **narrow** viewports with a valid actual resized viewport; if browser automation cannot resize, use a documented headless viewport or a responsive test harness. If neither is possible, mark narrow viewport **UNTESTED**, not pass. Maintain accessibility focus and understandable validation messages.

**Promotion gate B:** Zero stale-original-question / cross-query citation/state confusion in deterministic concurrency tests and human/browser verification; no new execution by Preview, Enter, duplicate clicks or stale confirmation.

## 5. Workstream C — Server-side execution boundary and cross-origin threat review

Treat this as security-sensitive. Do **not** assume a plain content digest authenticates a user or makes a request single-use. First document the actual loopback bind, deployment scope, authentication design, CORS rules, accepted Content-Types, cookies, Origin/Referer behavior, browser simple-request behavior, DNS rebinding considerations, and whether `/query`/Execute can be invoked without a Prepare call. Distinguish *observed exploitability* from theoretical risk; don't claim exploitable without a reproducible request.

Implement a defensible **default-deny local execution policy** suited to the real deployment contract, without inventing cloud authentication infrastructure:

- For browser-originating execution requests, validate `Origin`/allowed origin explicitly against trusted configured **exact origins** (not broad localhost suffixes, `null`, `*`, or regexes that allow arbitrary subdomains). Check `Host` as appropriate for DNS rebinding. Handle missing Origin defensibly according to a documented CLI/testing policy; do not presume missing Origin means trusted.
- Reject browser-simple cross-site execution paths: constrain Content-Type to the validated JSON contract if feasible, reject `text/plain` for execute, and do not enable permissive cross-origin credentials/CORS. Review preflight behavior. If historical clients require text/plain, document the migration and keep the dangerous path disabled by default; verify no loss of explicitly supported clients.
- Require trusted, server-validated confirmation binding of **exact scope, task, form, FY, user/session identity when applicable, and expiry/replay policy**. Plain SHA-256 of public text is **not** authorization. Reuse existing server-managed mechanisms where present; introduce an unpredictable server-issued nonce/token only if compatible and meaningfully validated, e.g. short TTL, one-time use, session binding, atomic consumption. Never store secrets in repository, URL query parameters, browser logs or response analytics. Any persistent multi-worker deployment would need shared-store semantics; do not claim one-process in-memory tokens protect a distributed service.
- Every execute path (including direct API, stale/forged token, malformed content type, incorrect Host/Origin, invalid CIK/FY, form near misses, cache hit, and replay) enforces the same security and scope rules **before** dense/XBRL/provider invocation. Cache must not bypass guards or confirmation.
- Make **non-browser CLI/test invocation** policy explicit and restrictive; no silent `allow all when Origin absent` exception. Avoid reliance on CORS alone (a read-control, not a request-authentication guarantee).
- Preserve the existing `POST /query` contract unless a versioned compatibility change is justified. Do not quietly change status codes or reason codes; document any additive/intentional difference and test all callers. If meaningful server-side binding cannot be implemented without product policy decisions, keep current loopback-only exposure and mark production exposure **BLOCKED** rather than offering security theater.

**Promotion gate C:** Threat table with attack, prerequisites, existing control, changed control, and negative test. All unauthenticated/cross-origin/cross-site/forged/replay execute probes cause **zero** retrieval/provider calls. Legitimately confirmed requests execute exactly once and retain strict supported form/CIK/FY and citation constraints.

## 6. Workstream D — Output usability, pending owner decision

Inspect existing output guard and test what is truly rendered. Preserve the settled policy for empty, whitespace, invisible-only and malformed output (never display as an answer). For **punctuation-only / emoji-only** outputs (e.g. `[[ ]]`, `!`, `🙂`), present a recommendation to classify as *unusable generation* and abstain with an existing or explicitly documented reason code, **but do not silently alter product semantics while the owner decision remains open**. Prepare a feature-flagged/default-off implementation or isolated test plan if that is the smallest safe way to await approval. Ensure numeric financial answers (`$1.2B`, `-5%`, `(0.03)`, `3.14`, `10-K`), citations, tickers and meaningful Unicode are never rejected by a naive alphabetic-character rule. The rule should not require English words to be valid.

**Promotion gate D:** Record current behavior, proposed behavior, examples and false-positive risks; status **BLOCKED: OWNER DECISION** until policy approved. No retroactive claim that B7s's current-policy output integrity has failed.

## 7. Testing and evidence: hard boundaries

1. Use TDD for each localized repair: capture a failing regression test, make the smallest fix, rerun. No blind changes across multiple subsystems. Prefer simple deterministic mocks, fake providers, synthetic local indexes, and request spies; no real paid generation needed.
2. Re-run the exact frozen B7s gate scorer **without editing its inputs or thresholds**. Show both raw and corrected historical B7s evidence faithfully, but score B7t on the frozen raw cases and explicitly note development exposure. Separately test fresh new probes, with origin and independent author clearly labeled. No manual reclassification of a failed assertion merely to improve the score: investigation + append-only error ledger and an independently inspectable trace are required.
3. Produce a before/after table for **all G1–G9 gates** (counts, denominators, fixed thresholds, PASS/FAIL), and a separate hard-safety matrix (real backend call counts, XBRL tuple/scope, citation integrity, rejected requests, replay and cross-origin). Keep observed first-turn answerability distinct from **prepared-then-confirmed** success; report original one-shot 0/250 as a separate unsolved product limitation unless legitimately changed and retested.
4. Browser: run frozen scripted cases; real typing, keyboard, double-click, rapid question swap, stale response; wide and actual narrow viewport; inspect server logs to rule out harness counter defects. If browser/Chrome unavailable, use equivalent local integration tests and state browser coverage missing. Never label a simulated browser a real browser test.
5. Run `scripts/dev.py doctor`, `scripts/dev.py test --portable`, relevant targeted tests, and offline non-generation suite where practical. Distinguish intermittent Windows DLL environment errors from code regressions with traceback evidence. Don't touch protected SEC TEST (0/3), paid OpenRouter, AWS, production index rebuild, external downloads or network endpoints. Local loopback/browser tests and read-only production index checks are permitted only under existing safety conventions, with fake provider.
6. Freeze new result artifacts once written and record checksums. Don't mutate earlier B7i–B7s artifacts. Do not overwrite previous results. No question text or credentials in public aggregate results.
7. Run static safety scans for imports, secret exposure, unintended API changes, query/history logging, and dependencies; confirm no live ML classifier or CRAG promotion. Full real-data execution only when strictly needed and read-only.

## 8. Required deliverables

Use repository conventions and avoid collisions with existing file names; actual additions depend on audited code layout:

- `project_plan/GROUP3_B7T_PROPOSAL_AND_EXECUTION_BOUNDARY_REMEDIATION.md`: architecture, root causes, owner-decision ledger (exact wording when available), security threat table, compatibility changes, tests, remaining risks, separate component recommendations.
- `configs/group3_b7t_remediation_validation.json`: immutable thresholds and reproducibility config; preserve original B7s thresholds and record provenance of any new tests.
- `scripts/validate_group3_b7t_remediation.py`: reproducible offline validation runner, no network or paid calls.
- `results/group3_b7t_remediation.json`: compact aggregate metrics and trace references, **not** sensitive question dumps.
- Tests covering proposal policy, comparison/company collisions, question provenance/races, execute origin/content type/token/replay constraints, output edge cases, UI keyboard and narrow-width behavior where feasible.
- Minimal relevant source patches only; include explicit files changed in report, and justified compatibility migration if any.
- Append-only `Progress.md` entry summarizing B7t plus exact test/decision status. If append denied, leave unchanged and provide a ready-to-paste entry; never rewrite historical sections.

## 9. Exit criteria and stopping rules

Report each independently:

**A. Proposal quality:** GO only if frozen G1–G9 thresholds pass without regression, including G9's zero free-text executions, plus no new mis-scoped execution; otherwise **NO GO**. Passing old, exposed cases alone is insufficient for release.

**B. UI provenance:** GO only with demonstrated correct active-question/result bindings, keyboard/double-click safety, and responsive coverage; otherwise **NO GO / PARTIAL** with exact untested cases.

**C. Execution-boundary security:** GO for **local hardening** only if default-deny checks, replay/idempotency semantics and negative direct-API probes pass. Any network exposure or general public release remains **NO GO** without authorized deployment design and independent security review.

**D. Output policy:** **BLOCKED: OWNER DECISION** until the owner explicitly accepts/rejects the punctuation/emoji-only rule (unless the decision already exists in an authoritative project file; quote it).

**E. Independent release confidence:** **NOT ESTABLISHED** if the same implementer/model lineage authors and grades the challenge. Do not describe self-authored probes as blind or independent. Request a reviewer independent of the implementation for release sign-off.

**Stop immediately** on an unexpected real provider call, protected TEST access, production index write, cross-company evidence leak, unconfirmed execution, or destructive Git operation. Preserve forensic evidence without storing secrets and report the blocker.

## 10. Final Claude Code response format

Report, in order:

1. **VERDICT:** separate A/B/C/D/E statuses and overall release NO GO unless independently authorized.
2. **PRE-FLIGHT:** branch/HEAD/dirty state; exact prior artifacts/hashes preserved.
3. **ROOT CAUSES AND CODE PATCHES:** short per-defect before/after, changed files, no speculative assertions.
4. **B7s GATE TABLE:** all nine frozen thresholds, before/after numerators and denominators, no changed thresholds.
5. **SAFETY MATRIX:** zero-call confirmations/refusals, origin/content-type/Host/replay checks, cache and guard behavior, exact CIK/FY/citations.
6. **BROWSER AND ACCESSIBILITY:** precise viewport dimensions, scripting vs real interaction, evidence of UI provenance, limitations.
7. **TESTS:** doctor, portable, non-generation, targeted; disclose any failing suites.
8. **OWNER DECISIONS:** exact inherited eight if available, punctuation/emoji ninth, recommendation and current decision status; never assume consent.
9. **FILES AND GIT:** paths and hashes, ensure `.env.example`/unrelated worktrees untouched, no staging/commit/push.
10. **NEXT STEP:** independent review and clear unresolved issues; explicitly disallow automatic release.

**Non-negotiable:** Deliver a smaller correct/safe change and a transparent NO GO over a larger patch that claims safety without independent evidence.

# Task 4.B7u5 — Independent Evaluation and Browser Audit

**Project:** Production RAG / Group 3  
**Operator:** Claude Code in `C:\Om\Codes\RAG`  
**Status:** Authorized to prepare the evaluation, execute bounded developer-side reproducibility and local-browser checks, and produce an audit handoff. **Not authorized to claim independent review, collect human data, view protected TEST, deploy or release.**  
**Prerequisites:** B7u1a approved product contract; B7u2/B7u2a inventory; B7u3/B7u3a request boundary; B7u4 workbench; B7u4a conditional closure. Review their *actual* artifacts before work. No assumed path is authoritative until verified.

## 0. Purpose and hard separation of tracks

The Group 3 product target is **Option A: an opt-in, explicit filing-task workbench**, NOT unrestricted first-turn natural-language Q&A. Preserve the existing legacy and `confirmed_scope_v1` modes and evaluate them separately. Supported workbench behavior: user explicitly chooses one validated CIK, 10-K, an eligible fiscal period and an exact structured fact or bounded narrative topic task; Preview is side-effect-free; Run requires authenticated/confirmed canonical task; answer evidence is scoped. No arithmetic, peer comparison, unknown current-year assumption, alias-driven authorization or silent substitution.

Run **Track T (technical audit preparation and developer reproducibility)** now, under the permissions below. **Track H (independent human product evaluation)** is a separately gated handoff: design material and prepare a custodian package, but do not collect participants, view blind labels, manufacture annotations, or call a same-lineage model an independent reviewer. If qualified independent reviewers are already available through explicitly authorized workflow, produce *instructions* for them and leave the actual blind scoring for their separate execution. Avoid turning prior developer-built B7s/B7t/B7u4/B7u4a cases into supposedly blind material.

**Mandatory final verdicts:** one each for (a) technical readiness for external audit, (b) external independent technical sign-off, (c) human product evidence, (d) local engineering closure, and (e) network/public release. An unperformed external audit is `NOT ESTABLISHED`, not `PASS`. A blocked H track must not prevent truthful completion of T.

## 1. Standing preflight, preservation and baseline (A0)

1. From repo root, collect `git status --short`, `git rev-parse HEAD`, `git worktree list`, Python/LanceDB versions, run mode, frozen config hashes, new/changed files and current dirty state. Do not assume HEAD contains the B7 candidate. Current last report: `main` at `62e23fb`, extensive unrelated tracked deletions and untracked candidate files.
2. Verify the B7u1a checkpoint **198/198**, its manifest (`results/group3_b7u1a_checkpoint_manifest.json`, SHA256 starts `fc93bfa4`), B7u3/B7u3a backups, and B7u4/B7u4a frozen evidence. If any mismatch, STOP and report; never overwrite the evidence to make it pass.
3. Record SHA-256 of **every file you might touch** and relevant frozen files before modifications. Create a narrowly scoped pre-edit backup if necessary; keep it under ignored scratch artifacts and manifest it. Never restore/reset/clean the dirty repository or alter the separate `RAG-router` worktree.
4. Run `python scripts/dev.py doctor` and portable tests with the established exclusion expression, offline settings and cache disabled. **Known baseline** at B7u4a: `38 failed, 5,578 passed, 3 skipped`; all 38 IDs in `tests/test_b7t_proposal_policy.py`. Actual number of passes/skips may change as legitimate tests are added; compare **test IDs**, distinguish unrelated environment flakes, never declare all-green or xfail/skip/delete the historical 38. If an unexpected failure appears, preserve raw logs and investigate it separately.
5. Reconfirm B7u4a conditions: dense-only CIKs remain visible as metadata-only and **nonexecutable** absent authoritative identity; session issuance limit **20/minute** stays documented for local work; independent review is not established. Do not change these policy decisions.
6. Scope: `workbench_v1` opt-in only, default `legacy` and `confirmed_scope_v1` unchanged. Both execution routes retain enforced security boundary. Bind test server only to loopback. Protected TEST budget remains **0/3**.

**Never:** stage, commit, tag, push, install/download packages or models, hit paid/live provider, use AWS, contact participants, read protected TEST, write SQL/index, rebuild/re-embed, mutate frozen manifests/results/ledgers, enable network/LAN exposure, or silently broaden app features. No production routing, generator, or UI code changes in this task unless an unambiguous critical safety defect is found; if found STOP and issue a bounded follow-up remediation recommendation rather than patching and reusing the same blind audit.

## 2. Read first; freeze candidate and audit protocol

Read completely and reconcile the real files and evidence:

- `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`
- `project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md`
- `project_plan/GROUP3_B7U_EXTERNAL_RESEARCH.md`
- `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md` and B7u1a decision/checkpoint report
- B7u2/B7u2a catalogue and dense inventory reports/configs, including verified version 56 and 10,487,096 rows, identity `158e6b06…`
- B7u3/B7u3a request-boundary reports, design, test exemptions and origin/session constraints
- `project_plan/GROUP3_B7U4_WORKBENCH_AND_ANSWER_CONTRACT_REPORT.md`, B7u4 design, browser traces, mutant ledgers
- `project_plan/GROUP3_B7U4A_REAL_INDEX_AND_CROSS_MODE_REPORT.md`, browser traces, isolation audit, correction ledger
- Current source for `src/api/app.py`, `src/api/request_boundary.py`, `src/api/query_contract.py`, `src/api/service.py`, `src/api/static/{app.js,index.html,styles.css}`, `src/router/catalogue.py`, `src/api/workbench_catalogue.py` if present, `src/generation/minimal.py`, output guard, and all relevant contract/browser tests. Discover actual filenames rather than inventing paths.

Produce a frozen **candidate identity** (Git HEAD + per-file working-tree SHA-256 manifest) and **audit protocol version**. Freeze expected semantics, test strata, source/answer policy, scoring, exclusions, browser environments and mutants *before* scoring. Do not edit pre-existing results or backfit thresholds. Prior B7s G1–G9 remain historical failures; do not redefine them as passed simply because Option A is now the product.

## 3. Track T1 — independent-audit-ready technical evidence

Perform controlled, **developer-side**, reproducible local checks with fake provider, fake retriever as appropriate, and read-only real metadata binding when needed. These are not independent even if fresh.

### Backend/transport authority matrix

Test both `legacy /query` and workbench confirmed execute entrypoints (also verify `confirmed_scope_v1` compatibility). For each scenario, record HTTP status, typed reason, session/plan/execution association, backend delta `(dense, xbrl, provider)`, mode, immutable accepted CIK/FY/form/tag and scope/citation checks. Use distinct server-side per-request counters, not cumulative cache totals. Include:

- source-only, missing/invalid scope, unsupported form, multi-company, unknown or dense-only nonvalidated CIK, ambiguous names, unreviewed aliases, unexpected topic/tag/year;
- valid supported typed task; same-origin authorized session; invalid/missing session; opaque/null/foreign Origin and Host; missing Origin policy; loopback peer; non-JSON content types, malformed UTF-8/JSON, duplicate JSON keys, NaN/Infinity, depth and 64 KiB boundary (exactly on edge and +1, declared/chunked); relevant 20/minute session limit;
- no prior Preview, mismatched digest, edited fields, stale source, expired/restarted plan, cross-session plan, sequential triple replay, simultaneous duplicates, forced provider failure/retry, response/citation isolation, cache-hit and cross-FY isolation;
- compare browser-request **delivery**, server **acceptance**, response **readability**, and actual **resource use** separately. Do not call a TestClient rejection proof of browser or real-world CSRF security. An in-process `request_boundary='off'` is trusted caller bypass; verify deployment/local-server entrypoint cannot use it.

Count **zero unauthorized backend calls** as a hard test gate. Exactly-once external billing across a crash is *not* guaranteed; document the residual. Retain real scope checks for each retrieved row and no structured-to-dense fallback. Report technical audit gaps for multiple workers, reverse proxy, DNS rebinding and other network concerns as **unverified and release-blocking**, not a claim that this local-only product has network authorization.

### Catalogue and corpus checks

Validate source/checksum and status semantics for the B7u2 catalogue and B7u2a dense coverage inventory. Distinguish present/absent/unverified for dense, XBRL submissions and exact XBRL fact eligibility; version/identity/row-count mismatch or lookup error must become `unverified`. Validate the real read-only table's identity/version/row count without scanning vectors or filing text. Preserve 53 shared-name ambiguity, 31 old aliases not independently adjudicated, 27 quarantined seeds not promoted, dense-only unknown-name CIKs nonexecutable. **No metadata state or candidate set may mint authorization.** If the real index is not accessible, flag unavailable; do not substitute fake success as real-index evidence.

### Output/answer policy

Preserve the prospective approved policy for **workbench**, not automatically retrofit legacy: emoji/punctuation-only/empty/invisible output `generation_failed`; substantive uncited dense prose does not become `answered`; honest uncited insufficiency abstains; cited substantive prose and short cited numeric `42` accepted when evidence passes scope; exact structured values keep their accession and unit. Check citation *mechanical validity* separately from actual factual support (human judgment). Test provider exception, timeout, no evidence, wrong CIK/FY citation, missing accession and cache poisoning. If using fake provider, clearly state real factual answer support was **not** evaluated.

### Test harness integrity

Before candidate scoring, run known-correct harness control and seeded mutants that deliberately remove controls: untrusted request succeeds, forged confirmation accepted, duplicate Run calls provider twice, wrong CIK/FY filters, stale source note, hidden second company, foreign evidence/citation, no-evidence provider invocation, unscoped fall-through, and punctuation-only answer classified answered. Ensure all mutants fail. Never overwrite B7u4's frozen mutant results; write newly namespaced B7u5 outputs. Preserve raw failures and append-only corrections with clear raw and adjudicated outcomes. Use **JSONL** for sequential ledgers (never concatenated JSON documents with `.json`).

## 4. Track T2 — reproducible real-browser audit

Use **actual Chrome** only if legitimately available to Claude Code through an owned local browser/testing capability. Do not pretend browser events were executed via TestClient or DOM synthetic events. If Chrome unavailable, produce an executable manual browser audit playbook and mark browser verification `NOT RUN`.

- Launch the local-only app with **fake generation and fake scoped retrieval**; no real provider and no external network. Verify the active mode is `workbench_v1`; also separately test `confirmed_scope_v1` and legacy mode restrictions without changing defaults.
- Freeze the scenario matrix first. Use real trusted mouse/keyboard interaction, verified `innerWidth` at desktop (e.g. 1280px) and narrow **390 CSS px**, screenshots where permitted, event state transitions and full HTTP/backend traces. A resize command reporting success without actual `innerWidth=390` is **NOT RUN**, not PASS.
- Cover keyboard Preview→Tab→Run, Enter, double-click, disabled Run, safe New Chat reset, original note frozen to executed task, in-flight preview/execute races, returning after a session restart, focus stays on the user's most recently selected control (B7u4a focus fix), ambiguous company candidate selection, unverified dense-only CIK nonexecution, coverage-state display, stale inventory, mobile drawer navigation and horizontal overflow.
- Include adversarial frontend tests with concurrent/reordered responses; don't use fixed sleeps as evidence. Wait on network/state completion with bounded timeout. Differentiate real app defects, oracle bugs, rate-limit artifacts and unperformed checks. Preserve both initial raw and corrected scores, never silently amend the previous candidate's frozen trace.
- At least one real-browser negative test should confirm that a cross-origin simple POST can be delivered but rejected without resource use, and a custom-header request may be blocked at preflight; distinguish these from response readability. Run only on owned loopback infrastructure.

**Hard gate:** No stale plan runnable after New Chat; no UI choice itself grants authority; no browser action invokes backend before authorized Run; no mismatched original question shown as the executed note; no cross-scope retrieval/generation. If the evaluator sees a new security witness, STOP and recommend specific fix, without claiming a passing independent audit.

## 5. Track H — independent human pilot and blinded product evaluation (PREPARATION ONLY)

This track **cannot be completed by this Claude session**. Prepare a reviewer/custodian package, recruiting/consent/retention drafts for owner review, annotation handbook, rubric/schema audit checklist, data collection and split plan, scoring plan and sign-off checklist. Do not recruit, pay, collect, anonymize nonconsented private data, or invent a human reviewer.

- Reuse `GROUP3_B7U_EVALUATION_PROTOCOL.md` and `GROUP3_B7U1_PILOT_PREPARATION.md`: proposed **240 naturally authored requests**, about 20 per 12 strata, >=12 contributors, two independent annotators per request and independent adjudicator; approximately 36–50 reviewer-hours are a *planning estimate*, not permission to spend. These are development pilot data after inspection, never a blind final score.
- Before any people/data: secure explicit approval for collection terms and retention, budget/resource plan, permissions/licenses and named independent custodian/annotators who did not implement the candidate or author its probes. Have an independent reviewer inspect the **six additions** in `src/eval/natural_schema.py` that go beyond the protocol; mark unresolved schema rules as proposals. The 58 synthetic schema tests do not count as natural data.
- A future full study (also separate approval) proposes 2,400 new natural requests (800 dev / 400 calibration / 1,200 custodian-held blind), >=40 contributors, 3 channels, 12 strata, 150 registrants overall and 60 blind; enforce family/participant/source/company groups and prevent blind leakage. No copying labels or old synthetic templates into the blind cohort.
- Separate **original-user intent**, supported capability, task fidelity, explicit substitutions, clarification/abstention, CIK/year/form/tag, evidence presence and real factual support. In this confirmed product, first-turn answered=0 by design; proper metrics are correct next action, eventual supported-task completion, original-task fidelity, useful answer after review, and backend invariant violations.
- Freeze thresholds and utility weights before any independent scoring. The ADR's proposed pilot targets (>=85% supported-task completion, >=90% correct next action), optional selective-precision bounds, and bootstrap method are **not achieved outcomes**. Report numerators/denominators, cluster counts and intervals; do not equate 240 correlated examples with 240 independent groups. Keep old exposed B7s/B7t validators separate.
- The independent custodian should own blinded gold, label adjudication, browser harness auditing, fresh negative cases and final outcome. Builders receive only allowed development labels and predeclared calibration aggregates. If a blind case leaks, retire that tranche for future generalization claims.
- Deliver exact reproducible instructions for a qualified outside reviewer to conduct external T audit and H pilot, with expected provenance and sign-off fields. Do not mark these tasks completed.

## 6. Scoped file changes and deliverables

Prefer **report/config/test/harness-only** edits. Inspect actual existing paths; write new files in a narrow namespace rather than altering pre-existing audits:

- `project_plan/GROUP3_B7U5_INDEPENDENT_EVALUATION_AND_BROWSER_AUDIT_PLAN.md` — frozen technical/audit protocol, inventory of reviewer requirements, evidence gaps.
- `project_plan/GROUP3_B7U5_TECHNICAL_REPRODUCTION_REPORT.md` — Track T results, exact test commands, before/after hashes, mode-specific verdicts, failures and limits.
- `project_plan/GROUP3_B7U5_INDEPENDENT_CUSTODIAN_HANDOFF.md` — Track H collection/consent/retention checklist, human-review responsibilities and blind protocol, no false participants.
- `configs/group3_b7u5_audit_manifest.json` — immutable candidate/version/frozen controls and thresholds (new file, not old manifest modification).
- `results/group3_b7u5_technical_validation.json`, `results/group3_b7u5_browser_traces.jsonl`, `results/group3_b7u5_mutants.json`, `results/group3_b7u5_corrections_ledger.jsonl` — only data actually obtained, no invented PASS placeholders; do not generate browser evidence if browser not used.
- `scripts/validate_group3_b7u5_technical.py` and `tests/test_b7u5_technical_audit.py` only when necessary and with existing dependencies. Do not import offline annotation/evaluation modules into live API.

Use filenames above where nonconflicting; otherwise describe differences and reason. **Do not change** `Progress.md` unless separately explicitly authorized; provide a paste-ready entry in the report. Do not edit B7u4/B7u4a reports, scripts, frozen manifests/results, checkpoints or old tests. If a defect warrants production code edits, stop and propose a separate `task_4.B7u5a_*` remediation with a bounded allow-list, preserving audit independence.

## 7. Scoring and STOP/GO decisions

Before any scored run, ensure: candidate hash frozen; evaluation plan frozen; no new code changes in the candidate; test oracle/harness mutant checks pass. If a harness requires repair, preserve old evidence, document correction and run a separate validation with a new harness revision—do not call the initial result a clean independent pass.

**Automatic STOP / NO GO for release:** any unauthorized backend call, unreviewed identity/alias promotion, old confirmation executable after New Chat, mismatched accepted tuple/filter, structured→dense fallback, cross-scope or fabricated citations, unverifiable index identity shown as verified, exposure beyond loopback, or newly introduced portable regression IDs. No degradation of legacy or confirmed modes. An external reviewer who is not independent cannot sign an independent gate.

Report each of the following explicitly:

| Gate | Output |
|---|---|
| T0 preflight/backup/immutable artifact verification | PASS / FAIL / NOT RUN |
| T1 API authority, catalogue, output and mutant controls | PASS / FAIL / NOT RUN, with evidence |
| T2 actual desktop and 390px Chrome interaction | PASS / FAIL / NOT RUN, with measured viewport and event provenance |
| T3 regression baseline comparison | PASS / FAIL / NOT RUN; report 38 historical failing IDs separately |
| H0 consent/custodian/independent schema-review readiness | READY / BLOCKED |
| H1 240-person-authored-request pilot | NOT STARTED unless independently conducted with authorization |
| H2 full blinded evaluation | NOT STARTED unless independent custodian completed it |
| Final independent sign-off | NOT ESTABLISHED until actual independent review |
| Local engineering audit handoff | GO / CONDITIONAL GO / NO GO |
| Public/LAN/network release | **NO GO** under current authorization |

The final user-facing summary must distinguish **what Claude executed**, **what was observed**, **what came from historical reports**, and **what only an independent human custodian can establish**. Quote exact acceptance/denial counts and test IDs, never just aggregate percentages. Explain any deviation from this prompt with its safety rationale. No suggestion that a new parser or paid service is required for completing this bounded Option A audit.

## 8. Completion response checklist

Return: (1) verdict table above; (2) actual files added/edited and SHA-256; (3) test and browser commands/results, backend deltas and observed viewports; (4) preservation proof for index and frozen data; (5) 38 existing B7t failures versus any new IDs; (6) anomalies, correction ledgers and unsupported claims; (7) exact external reviewer/custodian requirements; (8) blockers and recommended next task. **Do not release, deploy, stage, commit or push.**

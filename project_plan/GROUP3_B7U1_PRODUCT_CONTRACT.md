# Group 3 B7u1 — Product contract decision record (PROPOSED)

**Status update 2026-10-28: eight owner decisions were approved in chat; see addendum section 7 at the end. The text below is the original proposal, preserved unchanged.**

**Original status: PROPOSED. Nothing in this document is approved, decided or implemented.** Written 2026-10-28 by the B7u1 preparation task (`prompts/task_4.B7u1_product_contract_and_implementation_plan.md`). Every default below is a *proposal* for the owner. No live route, execution authorization, UI entrypoint, or default mode was changed to produce it.

Read with [B7u ADR](GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md), [evaluation protocol](GROUP3_B7U_EVALUATION_PROTOCOL.md), [preflight evidence](GROUP3_B7U1_PREFLIGHT_AND_CURRENT_STATE.md) and [pilot preparation](GROUP3_B7U1_PILOT_PREPARATION.md). The author of this record is the same agent lineage that inspected the B7 candidate; this is not an independent review.

## 1. What the evidence says is mismatched versus defective

| Observation | Where | Class | Consequence |
|---|---|---|---|
| Source-only first turn can never be `answered` in confirmed mode. | `app.py:123-131` rejects prose on `/query`; `/query/execute` needs a validated typed task. | **Requirement mismatch**, by design. | Not a defect. It is a failure only against an unapproved first-turn Q&A requirement. |
| Narrative result is a fixed summary over literal topics and says it does not answer the original question. | `query_contract.py` renderer; `app.js:480` note text. | **Requirement mismatch**. | A completed narrative task is never "the original question answered". |
| Proposal heuristics miss/over-flag (B7s: 8 of 9 gates failed; B7t: 38 tests failing, no remediation written). | B7s result JSON; `tests/test_b7t_proposal_policy.py`. Reproduced: 38 failed, all in that one file. | **Design limitation**: lexical matching asked to do semantic work. | Patching phrases moves the boundary. Under Option A the proposal subsystem stops being release-critical. |
| `/query/execute` accepts any media type and any `Origin`, needs no prior `prepare`, accepts a digest minted by a different app instance, and replays spend one provider call each. | `app.py:158-162`; reproduced with fake backends (`results/group3_b7u1_reproduction_probes.json`). | **Code gap** against any exposure beyond one trusted local user. | Unauthenticated resource authority. Not proof of a hostile-browser exploit. |
| Final output `[[ ]]`, U+1F600, `...!?`, bare `42`, uncited prose all report `answered` with zero citations. | `minimal.py:171-176` rejects only whitespace/format/control characters. Reproduced. | **Policy gap** (current policy is deliberately minimal). | A new output policy needs owner sign-off (decision 3); it is not a bug fix. |
| UI reads mutable `scope.source` after `await`; New Chat does not touch `scope` state. | `app.js:480`, `:597-607` (static reading only). | **Code defect candidate**, not browser-reproduced. | Needs a race test in B7u4/B7u5 before it is called confirmed. |
| Legacy `/query` is the default and takes prose straight to retrieval and the provider. | `app.py:56` default `legacy`; `:132`. | **Unreviewed exposure**; separate from the confirmed contract. | Decision 6 below. Tests of confirmed mode say nothing about it. |

## 2. Options

**Option A — explicit filing-task workbench (recommended proposal).** Local, single user. The user chooses one of two task kinds, selects a registrant from a candidate list (or enters a validated CIK), then a supported 10-K fiscal period and an enabled tag or literal topics. Only after Preview can Run call the existing validator and executor. Free text, if kept, is a reference note: not an instruction, not authoritative, and never a claim that the original question was answered. **First-turn source-only `answered` is structurally zero**; success is scored as correct next action and eventual supported-task completion.

**Option B — trained joint intent/span parser** proposing typed slots without authority. Requires independent human-labelled data, calibration, checkpoint licensing and a memory budget. Separately approved experiment (B7u6).

**Option C — bounded local constrained parser** proposing candidate slots in one pass with no tools; unknowns stay visible; cannot invent a CIK or tag; cannot execute. Separately approved experiment (B7u6).

**Separately scoped alternative — unrestricted first-turn Q&A.** This is a different product. It needs its own capability, safety and evaluation contract (what interpretation risk is acceptable, what is answered when an operand is unresolved, how arithmetic and comparison work). It cannot be reached by relaxing the confirmed executor, and it must not be inferred from any B/C result.

B and C feed A's validator and executor and are optional. A is complete without them.

## 3. Capability matrix (proposed)

Each column is established separately. Passing one never implies the next.

| Request class | Company identity | Filing availability | Structured eligibility | Task semantics | Evidence / citation | Execution authority |
|---|---|---|---|---|---|---|
| **Exact structured fact** | One CIK chosen by the user from catalogue candidates or entered and validated. Shared names keep all candidates. | A 10-K for that CIK and FY must exist; not implied by FY being in range. | FY 2016–2020 and an *enabled* registry tag, exact `(CIK, FY, tag)` tuple. Not implied by a row existing in `submissions`. | Value of one tag for one period. No derivation. | Accession and unit from the fact row. | Explicit Run on the previewed, digest-matching task. Never falls back to dense. |
| **Bounded narrative filing task** | Same. | 10-K dense membership for CIK/FY, unverified until read. | Not applicable. | Summary over literal topics, for one explicit FY (1993–2020) or explicit "any available year". Does not answer the original question. | Proposed: at least one in-scope citation for a substantive answer (decision 3). | Same. |
| Derived arithmetic / ratios | — | — | — | **Unsupported.** Recognise and explain; offer separate fact tasks only with wording that the calculation was not done. | — | None. |
| Peer comparison / multi-company | Every operand kept; unresolved second party stays visible. | — | — | **Unsupported.** No silent narrowing to a one-company task. | — | None. |
| Multi-year fan-out, quarters, other forms | — | — | — | **Unsupported.** | — | None. |
| Relative / current periods ("latest", "last year") | — | — | — | **Unsupported.** Ask for an explicit FY. Never present FY2020 as current in 2026. | — | None. |
| Personalised advice / off-domain | — | — | — | **Refused.** | — | None. |
| Valid task, no scoped evidence | — | — | — | — | — | Abstains; not `answered`. |

Preserved unchanged under every option: exact CIK/FY/form/tag scoping, separate XBRL (2016–2020) and dense (1993–2020) windows, no unscoped fallback, no structured-to-dense fallback, Preview/Run separation, scope recheck on every retrieved row including cache hits, inert text rendering, no index rebuild, protected TEST at 0/3.

## 4. Owner decisions required

Every default is a proposal. Nothing is decided until the owner records it here.

| # | Decision | Proposed default | Consequence of the default | Owner decision |
|---|---|---|---|---|
| 1 | **Interaction type** | Option A: explicit task completion with review. | First-turn answer rate is zero by construction. If instant original-question answers are required, approve a separate Q&A contract first (section 2). | ☑ Approved in chat 2026-10-28 (addendum 7.1) |
| 2 | **Exposure** | Loopback, one user, no network publication. | Shared access needs authenticated ingress, quotas, tenancy and a network threat review (B7u3). The documented `--host 0.0.0.0` command in `app.py` is not a local-only guarantee. | ☑ Approved in chat 2026-10-28 (addendum 7.2) |
| 3 | **Dense output contract; punctuation and emoji policy** | Substantive dense answer needs useful content and at least one valid in-scope citation; uncited "insufficient evidence" is an abstention; punctuation/emoji-only output is a generation failure; legitimate short numeric answers are preserved. Factual support stays a separate human review. | New prospective policy, not a finding that current behaviour was non-compliant. Risk: over-rejecting valid short numerics. | ☑ Approved in chat 2026-10-28 as prospective policy; generator not edited (addendum 7.3) |
| 4 | **Supported task kinds and periods** | The two kinds, 10-K only, explicit four-digit FY (or explicit any-year narrative), one CIK. | Every other class in section 3 is explained or clarified, never answered from a narrower substitute. | ☑ Approved in chat 2026-10-28 (addendum 7.4) |
| 5 | **Independent annotation and resource permission** | Approve the 240-request pilot (36–50 human hours) before any model experiment. | No recruitment, collection, spending or model work occurs without it. See [pilot preparation](GROUP3_B7U1_PILOT_PREPARATION.md). | ◐ Approved in chat 2026-10-28 for **planning and preparation only** (addendum 7.5) |

Additional decisions surfaced by this audit that the ADR did not list:

| # | Decision | Why it is needed | Proposed default |
|---|---|---|---|
| 6 | **Legacy `/query` exposure.** | It is the default mode, takes prose directly to retrieval and the provider, and has the same absent media-type/origin/replay controls. The B7u3 prompt says "all execution-capable routes" but does not decide whether legacy is in scope. | Keep unchanged and local-only; apply B7u3's request boundary to both modes if either is ever exposed. |
| 7 | **Preserving the B7 candidate before B7u3/B7u4 edit it.** | `query_contract.py`, `period_intent.py`, `identity_boundary.py`, three test files and the B7 edits to nine tracked files are uncommitted. "Rollback: disable the entrypoint" has no git baseline to return to. This task did not commit. | Owner decides whether to commit or tag the candidate (or snapshot it with recorded hashes) before any implementation milestone. |
| 8 | **Disposition of the 38 failing B7t tests.** | The portable suite cannot be green while they fail, and no milestone prompt says what to do with them. The ADR says to keep them as exposed regression material. | Leave untouched until the owner decides. Every milestone reports "no new failures beyond the 38 named". Marking them `xfail` changes a frozen test population and needs approval. |

## 5. Decision gate

Until the owner approves this contract **and** a subsequent implementation task:

- no change to the default `legacy` route, to `/query/prepare` or `/query/execute`, to execution authorization, or to the UI entrypoint;
- no activation of Option B or C; no model, dependency or data acquisition;
- B7u2–B7u6 are not authorized by this document or its master prompt.

To approve, record each decision in section 4 (initials and date) and name which milestone prompt may start. Recommended order is the ADR's: B7u1 pilot and policy → B7u2 catalogue → B7u3 request boundary → B7u4 workbench → B7u5 blind evaluation → optional B7u6.

## 6. Verdict

`B7u1 PREPARATION COMPLETE — IMPLEMENTATION BLOCKED ON OWNER DECISIONS` (decisions 1–5 from the ADR, plus 6–8 above).

## 7. Decision addendum (2026-10-28, B7u1a)

**Provenance:** Approved in chat, 2026-10-28; recorded by Claude Code; no formal signed acceptance. No initials or signature were supplied or invented. The owner approved the eight recommendations after reviewing the B7u1 findings. Sections 1–6 above are unchanged except the status banner and the owner-decision cells of table 4 (rows 1–5), which now point here. Full detail: [GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md](GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md).

| # | Approved decision (with its limits) |
|---|---|
| 7.1 | **Interaction.** Option A (explicit, reviewed filing-task workbench) is the bounded initial milestone. First-turn natural-language Q&A remains a *separate future product objective*: not promised by A, not dropped, not implemented now. Options B and C stay **proposed**, unselected. |
| 7.2 | **Exposure.** Single-user, loopback-only development. No LAN/public/shared deployment and no `0.0.0.0` binding for the new workbench. Any network exposure needs separate authenticated-ingress and threat review. |
| 7.3 | **Output policy (prospective).** Punctuation-only or emoji-only output is unusable and must not yield `answered`. A substantive dense answer needs useful content and at least one valid in-scope citation; uncited insufficiency is an explicit abstention. A legitimate short numeric exact-fact answer with accession/unit evidence is preserved. Citation-ID validity is not factual entailment. Policy only: the generator was not edited. |
| 7.4 | **Supported scope.** One verified CIK, 10-K, an explicitly chosen four-digit FY in the window (dense 1993–2020; structured 2016–2020) or the already-supported explicit any-year narrative; one enabled exact XBRL tag or a bounded literal-topic narrative task. No comparison, arithmetic, multi-year/multi-company fan-out, quarter/form, or present-day interpretation. Unsupported requests are explained, not narrowed. No unscoped or structured-to-dense fallback. |
| 7.5 | **Annotation — limited.** Approves *planning and preparation* of the 240-request pilot only. No recruitment/contact, raw-question collection, spending, external service, annotation execution or blind evaluation until consent/retention, independent reviewers/custodian, permissions and resources are separately approved. The six developer-added rules in `src/eval/natural_schema.py` need external review first. |
| 7.6 | **Legacy route.** Default legacy `/query` stays unchanged and strictly local-only. Its exposure risk is in scope for the B7u3 security assessment; if *either* execution route is exposed beyond loopback, both need request-boundary controls or the unsafe route is disabled. No routing-mode change. |
| 7.7 | **Checkpoint.** A non-destructive snapshot (manifest + SHA-256 + isolated copies in a git-ignored directory) of the B7 candidate precedes future edits. **No staging, commit, tag, push, reset, clean or restore** is authorized; Git commit/tag needs distinct explicit authorization. |
| 7.8 | **38 failing B7t tests.** Original tests and raw verdict preserved. They are 38 known unresolved baseline failures *only if reproduced at task start* (they were). No xfail/skip/delete/weakening, no threshold change, no all-green claim. Any new failure is a regression. B7t remains unimplemented. |

**Not authorized by these approvals:** human recruitment, purchases, live network exposure, model training or download, wholesale Git operations, B7u2–B7u6 implementation, release. Unrestricted first-turn Q&A, Option B and Option C remain proposals.

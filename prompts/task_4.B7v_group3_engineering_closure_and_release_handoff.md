# Task 4.B7v — Group 3 Engineering Closure and Release Handoff

**Executor:** Claude Code, in `C:\Om\Codes\RAG`  
**Scope:** Local-only engineering-closure documentation, reproducibility, integrity verification, and handoff. **NOT** an implementation expansion or release authorization.  
**Task-prompt file:** `task_4.B7v_group3_engineering_closure_and_release_handoff.md`  
**Decision basis:** B7u product contract (owner-approved local Option A), B7u1a checkpoint, B7u2/u2a catalogue and metadata evidence, B7u3/u3a request boundary, B7u4/u4a workbench and browser regression, B7u5 technical reproduction and independent-evaluation handoff.

## 0. Mission and non-negotiable distinction

Create a **reviewable, reproducible Group 3 local engineering closure package** without claiming independent validation, a green full test suite, production readiness, general question-answering capability, or network security certification.

The product completed for local experimentation is **Option A: an explicit, reviewed SEC filing-task workbench**. This is not unrestricted natural-language Q&A: source-only questions cannot answer on the first turn; narrative tasks are bounded summaries over selected literal topics, not guaranteed answers to the original question. Preserve the default legacy route and opt-in modes as actually implemented; do not quietly change mode defaults.

**Three distinct verdicts must be reported:**
1. Local engineering closure: GO / CONDITIONAL GO / NO GO, based on evidence.
2. Independent technical and human product evaluation: ESTABLISHED / NOT ESTABLISHED, based on independently signed evidence only.
3. LAN/public/network release: **NO GO** under current authorization, regardless of local test results.

A report from the same Claude/model lineage is **developer-side evidence**, not independent sign-off. Do not ask an agent from the same workflow to impersonate an independent custodian.

## 1. Authoritative starting facts: verify, never blindly assume

Read the actual working tree and available project reports. Relevant starting claims, which must be rechecked:

- `main` at `62e23fb` historically; candidate is **largely uncommitted/untracked**. `HEAD` alone does not reproduce it. Preserve the pre-existing dirty tree, including unrelated deletions and `.env.example` modifications. A separate `RAG-router` worktree exists; leave it alone.
- B7u1a checkpoint manifest: `results/group3_b7u1a_checkpoint_manifest.json`, ignored snapshot under `artifacts/group3_b7u1a_checkpoint/20261028T061125Z/`, originally **198/198 files** verified. B7u3/u3a/u4/u4a backups also exist. Verify hashes; don't alter the originals.
- B7u5 frozen candidate includes **62 files**, combined digest reported as `28ad9cbd…`; find and verify the full digest in its real manifest, rather than using the abbreviated value as an equality check.
- B7u5 developer-side results: **117** T1 requests, **101/101** requests requiring zero backend calls satisfied that condition, 16 permitted executions; **17/17** output checks, **8/8** catalogue checks, **10/10** mutants after two documented harness revisions; **32/32** Chrome scenarios at measured **1280px and 390px**. Earlier failed harness revisions and correction ledger must remain intact.
- Latest reported portable regression: **38 failed, 5,586 passed, 3 skipped**. The 38 failing IDs were reported unchanged and confined to `tests/test_b7t_proposal_policy.py`. **The suite is NOT green**. Do not assume the next run will be identical; compare exact test node IDs and report any discrepancy.
- Index: reported **10,487,096 vectors**, identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`, table version **56**, dense FY **1993–2020**; XBRL structured eligibility FY **2016–2020**. B7u2a complete metadata inventory: **25,785 dense CIKs**, **90,239 (CIK,FY) pairs**. Such membership is not a guarantee of filing availability or relevant evidence.
- Shared names preserve candidate CIK sets; 31 legacy aliases are **not independently adjudicated and not promoted**. Dense-only CIKs lacking verified catalogue identity remain **nonexecutable** by owner decision; expose only accurate metadata descriptions.
- Confirmed/workbench execute requires a validated task, session/plan confirmation and scope controls; `Preview` is side-effect-free. Default request-boundary enforcement exists; explicit in-process test bypass is a trust limitation. Local session issuance limit is **20/minute**. The legacy route can execute prose by design, so it needs distinct disclosure and test evidence.
- Prior reproduction used fake provider and retrieval spies, so **real retrieval relevance, provider factual support, independent human task success and external-network security remain unverified**.
- `Progress.md` was not appended in the latest tasks. Owner has not authorized rewriting it or indiscriminate staging/committing.

Read these files where present; do not fabricate missing ones:

- `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`
- `project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md`
- `project_plan/GROUP3_B7U1_PRODUCT_CONTRACT.md`
- `project_plan/GROUP3_B7U1A_DECISION_AND_CHECKPOINT.md`
- `project_plan/GROUP3_B7U2A_DENSE_METADATA_VERIFICATION_REPORT.md`
- `project_plan/GROUP3_B7U3A_BROWSER_AND_SECURITY_REPORT.md`
- `project_plan/GROUP3_B7U4_WORKBENCH_AND_ANSWER_CONTRACT_REPORT.md`
- `project_plan/GROUP3_B7U4A_REAL_INDEX_AND_CROSS_MODE_REPORT.md`
- `project_plan/GROUP3_B7U5_TECHNICAL_REPRODUCTION_REPORT.md`
- `project_plan/GROUP3_B7U5_INDEPENDENT_CUSTODIAN_HANDOFF.md`
- `configs/group3_b7u5_audit_manifest.json`
- `results/group3_b7u5_technical_validation.json`
- `results/group3_b7u5_corrections_ledger.jsonl`

Use actual code, hashes and fresh verification over report prose if they conflict. Record conflicts without silently resolving evidence in favor of a preferred verdict.

## 2. STOP conditions, approvals and integrity boundaries

**Before all actions:** enumerate branch/HEAD/worktrees, `git status --porcelain=v1`, untracked and ignored categories, relevant manifests, existing backup paths, intended output filenames, and SHA-256 hashes of relevant code and artifacts. Create an **append-only preflight record**. Never alter or normalize original manifests or frozen baselines.

Allowed: read repository, compare hashes, run existing offline tests against **fake backends**, inspect local read-only inventory and configuration, prepare documentation and a **non-mutating, portable closure package**. If source-level fixes appear necessary, **document a proposed separate remediation** and STOP; do not patch routing, API, UI, model, generator, test or security behavior in this closure task.

Forbidden without separate explicit authorization:

- `git add`, `commit`, `tag`, `push`, `reset`, `clean`, `checkout`, restore, branch mutation, or copying checkpoint files over live source. No blanket staging; no Git write operations at all.
- Modify `.env.example`, secrets, `Progress.md` (provide a paste-ready append only), unrelated deleted/modified/untracked files, archived reports, frozen B7s/B7t/B7u4/B7u4a/B7u5 evidence, source/UI/runtime/tests or the other worktree.
- Read protected TEST data (**0/3 accesses remain**), use AWS, paid or live provider, external network calls, download/install dependencies/models/datasets, recruit humans, spend annotation budget, modify SQL/LanceDB/index, regenerate embeddings or perform unscoped retrieval.
- Build a runnable deployment artifact that implicitly exposes services, switch `create_app()` defaults, publish to LAN/public hosts, or assert production authorization.

If any existing file is unexpectedly missing or modified, state precisely which verification failed; do not silently re-create it. If the closure package cannot be made portable without copying secrets, prohibited data, or excessive artifacts, produce a **manifest-only handoff with explicit reconstruction prerequisites**, not a misleading portable archive.

## 3. Workstream A — Auditable version and candidate reconstruction

Create a **candidate bill of materials** for all code, UI, config, test, relevant evidence and index-manifest dependencies needed to reproduce the reviewed local candidate:

- Relative path, role, tracked/untracked/ignored status, size, SHA-256, source of provenance, whether present in HEAD, and whether supplied by B7u1a checkpoint or later task.
- Verify candidate against B7u5's 62-file freeze and prior checkpoints. Explain legitimate differences due to generated handoff documents versus actual candidate-code changes.
- Include effective `create_app()` mode defaults, documented loopback server entrypoint and boundary settings, version/hash of approved catalogue, inventory and tag registry. Never conflate code bytes with HEAD commit.
- Explicitly record how to reconstruct the candidate in a **fresh, isolated clone/worktree** without mutating the user's dirty working tree. Reconstruction must be a **documented recipe only** unless an already-approved isolated location is available; do not copy secrets or propose an archive containing 10.5M vectors.
- Distinguish a **versioned manifest/snapshot** from a **Git commit/tag**. B7v cannot turn an uncommitted tree into a Git-tagged release without owner permission. Provide a reviewable, path-specific commit plan for a later authorized action, excluding unrelated 69 historic deletions, `.env.example`, ignored files and archival artifacts.
- Verify all generated closure documents and candidate-manifest references with a script or simple repeatable checks, using new files only.

Required deliverable: `results/group3_b7v_candidate_bill_of_materials.json` and a concise reproducibility section with a machine-checkable digest. Avoid absolute workstation paths as the *only* way to reproduce.

## 4. Workstream B — Exact regression disposition, not cosmetic greening

Run `python scripts/dev.py doctor` and the existing portable regression command appropriate to this project, with offline environment flags, without pytest cache side effects when possible. If the full suite can't be safely run, explicitly state why and report focused checks only.

- Capture full fresh pass/fail/skip/deselect counts and **exact node IDs of every failure**, compare to B7u1a/B7u5 baseline.
- Classify the known **38 B7t proposal-policy failures** as **unresolved historical tests for the old proposal subsystem**, not as passing, skipped, fixed or automatically irrelevant. Do not edit, xfail, delete or relax them.
- Write a precise **disposition proposal**: Option A does not depend on passing these semantic-proposer gates for its explicitly selected workflow, but any future proposal or natural-language Q&A feature must carry the failing tests (or a prospectively reviewed replacement contract). Distinguish *local Option A closure* from *whole-repository all-green status*. Owner approval required for any subsequent test archival/retargeting.
- Inspect whether default legacy and opt-in confirmed/workbench flows still import/use the failed proposal logic; avoid claiming it is dead code if the source still reaches it.
- Report skipped tests, harness exceptions and expected environmental flakiness honestly. No historical oracle rewriting; preserved raw failed harness revisions remain visible.
- Compare selected B7u5 trace and mutant artifacts with their manifest/fingerprint; if safe, rerun **non-destructive** critical security contract tests on the frozen candidate without rewriting earlier result files.

Required deliverable: `results/group3_b7v_regression_disposition.json` and a readable matrix of suite status, failed-ID stability and technical implications. Any **new unexplained failing ID or failed integrity check** yields NO GO for local engineering closure.

## 5. Workstream C — Capability, evidence, limitations and risk register

Create an explicit capability matrix with **supported / unsupported / unverified** and whether the capability belongs to legacy, confirmed, or workbench mode:

- Supported bounded workbench: one validated CIK from a user-selected official-name candidate, 10-K, explicit four-digit fiscal year; structured exact eligible fact (FY2016–2020) or scoped dense narrative summary (FY1993–2020, or approved explicit any-year narrative mode).
- No implicit alias promotion, no guessing ticker/brand/parent/historical identity, no CIK inference solely from dense inventory, no unscoped fallback, no structured-to-dense fallback, no multi-company/multi-year fan-out, arithmetic or investment advice, no automatic current/latest-year substitution.
- Explicit differentiation among catalogue identity, dense indexed metadata, XBRL-submission presence, exact XBRL fact eligibility, retrieval evidence and execution authority. A `present` pair means indexed chunk(s), not existence of a specific SEC filing or a factual answer.
- Citation and output: dense answer requires in-scope valid citations for substantive output; emoji/punctuation/format-only or uncited factual prose cannot be reported as supported answer; an honest unsupported/insufficient-evidence response is an abstention. Structured facts retain exact value, units and accession provenance. Distinguish mechanical scope/citation integrity from independently judged factual support.
- Request boundary: default enforced, 64 KiB body cap, loopback-only profile, 20/min session issuance, legacy rate/concurrency caps, one-time confirmed plan and retry/replay semantics. Session/authentication protections are not independently verified for multiple workers, proxy, DNS rebinding, shared principal/tenant or Internet access; content digest is not authentication.
- User interface: New Chat resets scope and plan; source/task snapshot immutable; browser evidence at desktop/390px belongs to developer-authored scripted scenarios. Do not call it general accessibility/compatibility certification.
- Source-only immediate answers in Option A are structurally unsupported. Old B7s 8/9 proposal failures are not erased by choosing Option A.

Create a **risk register** with ID, severity, affected path/mode, evidence level, owner needed, proposed mitigation, acceptance evidence, current disposition, and explicit blocker for local closure vs network release. At minimum: independent audit absent; human fidelity absent; real-provider answer support absent; dense-only CIK nonexecutable; 38 B7t failures; legacy mode and operator confusion; network threat review; single-process replay/crash semantics; alias adjudication; reproducibility from dirty uncommitted repo; known harness revisions. Do not call a risk "closed" merely because a developer report says no exploit was observed.

Required deliverable: `project_plan/GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md`.

## 6. Workstream D — Independent review and product-evaluation handoff

Build an actionable handoff that **another engineer and independent human custodian** can use without hidden workflow knowledge:

**Independent technical reviewer** should have: immutable candidate manifest/digests, exact commands/environment, server start mode, named safety oracles, T0–T3 raw results and correction history, browser viewport/test instructions, test account/loopback-only fake server procedure, expected backend counters, result forms with blank signatures, and regression/failure-ID comparison. They must rerun rather than merely countersign developer evidence.

**Human pilot custodian** should have: the original `group3-natural-v1` protocol; 240 naturally authored questions as **future planned collection**, not an existing set; at least 12 consenting participants, 12 strata, two annotators per request, separate adjudicator, safe consent/retention/PII handling, reviewer assignment and source licenses; six developer-added `src/eval/natural_schema.py` rules needing independent review. No named humans, recruitment events, consent granted or annotations may be fabricated.

Provide a release decision matrix showing what evidence is still necessary to authorize local operator use beyond experiments, LAN/public deployment, real provider invocation, answer-quality claims and natural-language parser research. B7u6 is **optional and deferred** pending approved independent data and a clearly justified gain over Option A.

Required deliverables:
- `project_plan/GROUP3_B7V_INDEPENDENT_REVIEW_AND_RELEASE_HANDOFF.md`
- `results/group3_b7v_release_gate_matrix.json`

## 7. Workstream E — Closure report, progress entry and final inventory

Create `project_plan/GROUP3_B7V_ENGINEERING_CLOSURE_REPORT.md` containing:

1. Scope, precise verdicts and limits; signed-off-by-**none** unless actually provided.
2. Date, current branch/HEAD, dirty-tree count, candidate hash, snapshot and inventory hashes, index identity/version, accepted Option A contract version.
3. Work completed from B1–B7u5, separating **offline experiments**, **live-capable code**, **opt-in workbench** and **never-integrated features**. Use reports/code, not assumptions.
4. Fresh verification results (not copied as if rerun), historical B7u5 results distinctly labeled.
5. Exact known-failure baseline and unresolved B7t disposition.
6. Security, browser, catalogue, retrieval, output and identity limitations, per mode.
7. Explicit 'engineering complete locally' recommendation (conditional allowed) separate from independently audited 'release approved' (not established).
8. Full deliverables with relative paths and SHA-256; restore/reconstruct procedure, without touching checkpoint originals.
9. Paste-ready **append-only** `Progress.md` entry; **do not append** to the actual file.
10. Next actions by owner, independent engineer and evaluation custodian, with STOP criteria and no invented approvals.

If practical, add `scripts/verify_group3_b7v_handoff.py` and tests that validate only **new output documents/manifests** (not production paths). Never rewrite an existing verifier's result or any frozen B7u5 evidence. Validate JSON/JSONL (one object per line); no concatenated pretty-printed objects under a `.json` extension.

## 8. Acceptance checklist and verdict logic

**GO — local engineering closure** only if ALL are true:

- B7u1a checkpoint and B7u5 candidate hashes reconcile, or all differences have reviewed provenance without changing candidate code.
- No production, UI, router, generator, validator, existing test or runtime code is changed during B7v.
- Full regressions show **no new unexplained failure IDs**, and 38 legacy B7t failures remain honestly labeled unresolved (or a transparent difference is fully explained with a conservative CONDITIONAL GO).
- The handoff is reproducible at the artifact-manifest level; hash and metadata checks pass; no secret or protected data is copied.
- Capability/risk inventory correctly separates source-backed evidence from unverified claims, and distinct mode behaviors are documented.
- External review and human pilot remain **NOT ESTABLISHED**, with real reviewer/custodian prerequisites and blank sign-off slots.
- No forbidden action occurred; no index or frozen artifact changed.

**CONDITIONAL GO — local engineering closure** when an explicitly disclosed, non-safety-critical reproducibility/documentation limitation remains and there is no observed new hard-safety witness. Never use CONDITIONAL GO to mask a new test failure, authorization bypass, corrupted frozen artifact or missing candidate identity.

**NO GO — local engineering closure** on any new hard safety witness, new unexplained regressions, unreconciled candidate/index identity, missing essential frozen evidence, or unauthorized modification. Stop and provide the narrowest separate remediation recommendation.

**INDEPENDENT SIGN-OFF: NOT ESTABLISHED** absent actual independent review.  
**HUMAN TASK-FIDELITY EVIDENCE: NOT ESTABLISHED** absent actual human study.  
**PUBLIC/LAN/NETWORK RELEASE: NO GO** always under this task's authority.

## 9. Required final Claude Code response

Give a compact but complete report with:

- Separate engineering / independence / human evidence / network release verdicts.
- Current HEAD and effective candidate digest; whether all snapshot/hash checks passed.
- Fresh doctor and pytest counts, failed-ID delta relative to the known 38, and skip/deselection details.
- Exact files created or changed; confirm that no production or existing tests were modified.
- Explicit unresolved decisions and release blockers.
- Links or local paths to the handoff, bill of materials, risk register and manifest. Do not claim a sandbox download link inside Claude Code.
- Full forbidden-action accounting, including protected TEST use (should remain 0/3).

**Do not start B7u6, new parser work, network deployment, human recruitment, or any further code repair. Stop after the B7v engineering closure handoff.**

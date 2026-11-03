# Task 5.1 — Hybrid Natural-Language Assistant: Next-Phase Plan

**Status:** Proposed implementation roadmap; not release authorization.  
**Owner-selected product direction:** Hybrid natural-language assistant with a reviewable filing-task workbench.  
**Repository:** `C:\Om\Codes\RAG`.

## 1. Product contract

The user may type a natural financial-filings question. A *non-authoritative* interpretation layer proposes task kind, company candidates/CIK, fiscal period, form, tag or narrative topic, and explicitly identifies unresolved or unsupported operands. The user reviews and corrects the proposal in the existing workbench. Only the existing strict validated and authenticated Preview → Run execution boundary may perform retrieval, XBRL lookup or generation.

If the parser is uncertain, it must ask targeted clarification or offer the blank manual workbench. It must not silently reduce comparison/derived/calculation requests into a one-company summary and claim to have answered the original question. Preserve an explicit distinction between **original-question fidelity** and **accepted narrower task**.

The hybrid product is **not** an unrestricted first-turn financial Q&A system. Optional future first-turn execution requires a separately authorized contract. The two initially supported executable task kinds remain exact structured fact and bounded narrative filing task, 10-K only, one validated CIK, dense FY1993–2020 and structured XBRL FY2016–2020 (as applicable), with explicit any-year narrative if allowed by current validator. Unsupported arithmetic, peer comparisons, multi-year fan-out, relative/current-year inference, and unverified identities must remain unresolved/refused or offered as explicitly different manual tasks.

## 2. Baseline to preserve

- Group 3 B7v **conditionally closed for local engineering**, not independently certified. Current candidate lives in a dirty working tree at HEAD `62e23fb7…`; it is not reproduced by HEAD. B7u5 62-file candidate freeze digest `28ad9cbd4f62cae9b8160d3e857f87ba1921fe78578eb303abdf5bd4670a8fc6`; B7u1a 198-file snapshot intact as reported.
- Last B7v portable run: **5,585 passed, 38 failed, 4 skipped**. All 38 failures are in `tests/test_b7t_proposal_policy.py` and concern reachable proposal behavior. Neither rewrite nor xfail these as a shortcut.
- Dense index: 10,487,096 vectors, table version 56, known identity `158e6b06…`; offline coverage 25,785 CIKs and 90,239 CIK/FY pairs, 1993–2020. Version-bound inventory cannot assert coverage against a different index identity/version/row count.
- B7u3a request boundary: on by default even for injected dependencies, with intentional test-only bypass. Use local loopback-only execution; 64 KiB request cap, 20/min session issuance, explicit plan confirmation and replay protection. Not network approved.
- B7u4 workbench: company candidates from official registrant data; manual user selection; aliases not independently adjudicated; dense-only CIKs not executable; New Chat invalidation, immutable source binding, desktop and 390px UI tested developer-side.
- B7u5 reported 101/101 zero-call cases and 32/32 browser cases, all authored/scored by same model lineage. Independent technical sign-off and human product study **not established**.

## 3. Architectural decision

Prefer an **explicit workbench plus advisory natural-language proposal**. Do not create a second executable route, model-controlled tool calls, or a parallel security stack.

```text
Original natural question
  -> bounded, non-executing interpreter: intents, spans, candidate entities,
     candidate FY/form/tag/topic, unsupported/ambiguous operands, provenance
  -> strict schema validation and independently verified catalogue linker
  -> reviewable draft in the existing workbench; NO automatic company selection
  -> user accepts/edits each material field + Preview
  -> existing authenticated plan / canonical task / explicit Run
  -> existing exact XBRL or scoped dense executor
  -> evidence-checked result labelled with accepted task and distinction
     from original question
```

No text or suggestion has authority to invent a CIK/tag, call an endpoint, bypass confirmation, infer current FY, or broaden scope. Unknowns and multiple entities must be represented, not discarded. All proposal telemetry must be separately labelled from executable authorization.

## 4. Proposed milestone sequence

### Task 5.1 — Git reproducibility, requirements and scorecard (mandatory)

- Agree and freeze the hybrid product contract, supported/unsupported examples, output wording and non-authority invariant.
- Obtain owner approval for a **reviewed path-specific Git checkpoint**, excluding unrelated tracked deletions, `.env.example`, `Progress.md`, secrets, generated indexes, and ignored artefacts. If no Git approval, preserve a manifest checkpoint and explicitly label non-portability; do not proceed as if HEAD reproduces the candidate.
- Record precise before/after source hashes, B7v baseline, B7t 38 failed test IDs, default legacy reachability, status of legacy operator controls, and current workbench option.
- Freeze a new scorecard prospectively; do not rewrite B7s/B7t gate verdicts or relabel exposed tests as blind.
- Deliver `project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md` and `project_plan/GROUP5_BASELINE_AND_RISK_REGISTER.md`.
- **STOP:** no alteration of production routes; no auto-fill release until the next milestones validate semantics.

### Task 5.2 — Independent pilot and evaluation harness (mandatory for claims, can run in parallel with 5.3 offline work)

- Prepare consent/retention and permission; recruit an actual independent custodian and at least two annotators per request plus adjudicator. Owner approval required before participant contact, collection, spending, or external tooling.
- Start with 240 naturally authored financial task requests across 12 intent strata, following the B7u evaluation protocol. Record original intended request, company mention roles, periods, all operands, supported-task status, evidence expectations and correct next action.
- Independently review the six developer-added `src/eval/natural_schema.py` rules before the validator is relied upon. Use unique semantic/source/participant groups, label provenance, append-only JSONL corrections, and exposure controls. Existing B3/B7s/B7t items remain **exposed regression material**.
- Pilot is development-only after inspection. Full independent study later: plan 2,400 newly sourced tasks, split 800 dev / 400 calibration / 1,200 custodian-held blind, only if resources and reviewers are approved.
- Deliver dataset schema/rubric, consent approval record, group-split audit, annotation agreement and independent custodian handoff. If humans are unavailable, mark product evaluation **NOT ESTABLISHED**, do not substitute generated probes.
- **STOP:** no generalization or accuracy claim from synthetic probes.

### Task 5.3 — Non-executing interpreter baseline and candidate-set linking (mandatory)

- Implement a narrow sidecar interface `propose(question) -> Proposal`, not an authorized query. It reports intent(s), all company mentions with roles, candidate CIK sets, time spans and kinds, form/tag/topic candidates, explicit unsupported/unknown fields, confidence type (only calibrated if actually calibrated), provenance and source spans.
- Start with deterministic existing rules as a **transparent baseline**, including bare manual workbench fallback. Retire misleading automatic company preselection and do not introduce new phrase patches as the primary solution.
- Reuse the existing collision-preserving catalogue. Keep unreviewed aliases/brands/tickers out of definitive proposals; never infer names for 18,914 dense-only CIKs; never treat index presence as identity.
- Properly represent unknown second companies, comparisons, quoted imperatives, relative periods, and arithmetic as unexecutable; do not silently narrow.
- Require strict schema checks and bounded input size, no model/provider/network calls in the baseline. Keep separate flags for candidate display, user-selected CIK, and authorized scope.
- Compare on development semantic-family splits with per-slot recall, false assertion rate and deferral; preserve all 38 B7t failed cases as regression tests and publish any unresolved quality issue.
- **STOP:** no route or automatic execution from a proposal; no deployment promotion based on self-authored tests.

### Task 5.4 — Hybrid review UX (mandatory)

- Add an opt-in hybrid mode/feature flag while keeping current workbench manual path operable. Present interpretation as an **editable suggestion**, not a selected or accepted task. Require a deliberate user action to adopt company, year, tag/topics and task kind; explicitly indicate unresolved operands and any narrower substitute.
- Ensure Preview remains side-effect-free, Run remains authenticated/confirmed, and new input, edit, New Chat, navigation, async response and retries invalidate stale proposals and plans. UI must show the immutable source revision, explicitly accepted task, execution ID and citation/evidence status.
- Test real Chrome desktop and measured 390px width, trusted keyboard/mouse, focus, screen-reader announcements, stale responses, doubled clicks, cross-origin and replay. The harness needs known-good control plus seeded mutations. Backend calls on mere interpretation/preview: zero.
- **STOP:** if the hybrid UI hides unresolved second operands, auto-selects an alias or bypasses review, revert to manual workbench.

### Task 5.5 — Optional semantic parser bakeoff (experimental; data-dependent)

- Only after independent development/pilot labels and owner permission for assets/compute. Compare baseline deterministic proposal against at most two bounded contenders: (B) local joint intent/span model and (C) constrained local JSON/slot parser with explicit candidate IDs and unknowns.
- Research and license-check cached model/checkpoint before using; no assumption that Qwen3 *embedding* model is a generator. No external paid provider as silent fallback. Report CPU/VRAM and latency, calibration, selective precision vs coverage, unknown operand recall, comparison fidelity, advice/quoted false positives.
- Calibration data must be independent from training; blind never inspected by builders. Gate on positive lower bound for paired group-bootstrap utility difference versus manual workbench and zero hard-safety witnesses, not solely raw intent F1.
- **STOP:** if quality gain is unproved, data are insufficient, or resource budget exceeded, retain manual workbench plus conservative deterministic hints.

### Task 5.6 — Independent evaluation, local release decision and handoff (mandatory for release claims)

- Freeze candidate hashes and evaluators before external test. Independent engineer reruns request-boundary security, real-index identity/coverage binding, citation/output verification, browser desktop/390px, cross-mode and baseline regression; record raw and corrected results separately.
- Independent custodian runs untouched blind evaluation if approved and collected. Measure intended-task fidelity, eventual supported-task completion, correct next action, unknown/ambiguous handling, per-slot correct/false assertions, deferrals, citations and human claim-support review. Report group uncertainty and subgroup denominators, including unsupported requests.
- Suggested prospective A-like pilot targets from Astra: >=85% supported-task completion and >=90% correct next action, **subject to owner approval before scoring**; any wrong executable tuple or unauthorized backend touch blocks promotion. Expose separate review of original-question fidelity; a reviewed narrower summary is not credit for answering an arithmetic request.
- Make separate verdicts: local engineering completion, independent technical sign-off, human product evidence, and network release. Any network release requires a new authenticated multi-user threat model, ingress and deployment testing; local loopback evidence is insufficient.

## 5. Operating rules for Claude Code

- First inspect actual working tree, B7v manifests, B7u evaluation protocol and current APIs. Reports and committed HEAD are not automatically equivalent to live candidate.
- Do not reset/clean/restore unrelated Git paths, or commit/push/tag without owner authorization. Preserve `.env.example`, `Progress.md`, protected TEST (0/3), B7s/B7t frozen artifacts and the exact production vector index. SQL read-only. No downloads, installs, paid API/AWS or external model calls without separate approval.
- Before each subtask: allow-list touched files, hashes and backup/recovery, pre-edit test IDs, and STOP gates. After: report new vs pre-existing failures and candidate fingerprints. No code changes to the executor unless separately scoped and approved.
- Always differentiate **safe execution** from **accurate interpretation** and **answer factual support**. Self-audit is not independent audit.
- Do not flip default legacy route or expose a new mode on LAN/public networks without explicit owner decision.

## 6. Close criteria

**Hybrid MVP local engineering candidate:** explicit task workbench remains usable; optional natural-language proposal never grants authority; uncertainties/unsupported operations and multiple entities are preserved; browser races and security tests pass; no new regressions; full dirty-state version manifest or reviewed Git checkpoint exists.

**Independent validation:** named external engineer and human adjudicators, frozen candidate, untouched blind natural tasks, reported subgroup statistics/intervals, human answer-support judgments.

**Network/public release:** not authorized by this roadmap; separate authenticated ingress, multi-user/session, proxy, and network security validation required.

## 7. Immediate next action

Start **Task 5.1 only**, recording this approved product direction and producing the source-verified contract, exact task breakdown, scorecard and proposed path-specific checkpoint. Then perform Task 5.2 pilot administration only after human/financial authorization. Task 5.3 can be developed offline against exposed DEV while natural-data logistics proceed; it must not claim independent generalization or become execution authority.

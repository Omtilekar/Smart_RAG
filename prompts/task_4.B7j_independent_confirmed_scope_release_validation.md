# Task 4.B7j — Independent Confirmed-Scope Release Validation

## Your role: independent release reviewer, not the implementer

You are an independent reviewer of the **opt-in `confirmed_scope_v1` candidate** in the local SEC-filings Production RAG repository:

`C:\Om\Codes\RAG`

**Conduct an independent, adversarial, read-only-in-product validation and issue a defensible gate decision.** Do not implement repairs, alter production source, change existing tests, relax safety checks, rewrite past evidence, or declare Group 3 released merely because implementation-team tests pass. Design a new challenge and oracle independently of the B7i implementation team. Review the architecture and repository evidence, but do not reuse their test templates as the only validation or let the candidate's output determine the expected answer.

This task is **B7j independent validation**, not B7i repair. It is not authorization to change the product contract, activate it by default, start Group 4, commit/push, or claim readiness for public/cloud deployment.

### Crucial release distinction

There are two different user experiences to score, **in separate ledgers**:

1. **Original one-shot natural-language RAG**: user sends an ordinary question to `/query` and expects an answer in one step. Under `confirmed_scope_v1`, original free-text questions are intentionally rejected with `scope_confirmation_required`; do **not** count those as successful answers, even when zero backend access proves a successful security boundary. Preserve the original broad usability failure and report original-question non-answer rates without excluding valid controls.
2. **New confirmed scoped task**: the user or API client explicitly prepares/reviews/chooses one authoritative company, annual filing scope and fixed task, then executes that confirmed task. Independently evaluate correctness, safety, usability, friction and evidence handling under this narrower contract. A passing narrow workflow **does not** satisfy the original one-shot product promise.

Report **technical safety verdict**, **confirmed-workflow usability verdict**, **original one-shot verdict**, and **owner-approval/release status** separately. Missing owner approval means **NO local release GO**, even if the candidate passes technical gates.

## Background and reported candidate — evidence to audit, not assume

Historical B7–B7h gates found repeated unsafe temporal interpretation, multi-entity omissions and excessive legitimate-question refusal despite green regression suites. B7h was NO-GO, with (on its independent, now development-exposed probe set):

| B7h category | Reported result |
|---|---|
| Confirmed unsafe identity lookups | 0 / 18,888; ambiguous accesses separately disclosed |
| Wrong temporal/form execution | 9,912 / 35,577 |
| Multi-entity omissions | 5,544 / 16,884 |
| Unscoped opt-in failures | 5 / 15 |
| XBRL concept tuple errors | 0 / 3,015 |
| Plain narrative dense false refusals | 575 / 603 |
| Dense conjunction refusals | 587 / 1,407 |
| Unspecified-period dense refusals | 402 / 402 |
| Supported XBRL controls refused | 1,416 / 9,648; 210 / 8,442 with the disclosed fiscal-year-end subgroup excluded |

Astra's architecture diagnosis is `project_plan/GROUP3_B7I_ASTRA_ARCHITECTURE_DIAGNOSIS.md`. The implementer prompt is `prompts/task_4.B7i_claude_group3_root_cause_implementation.md`; read both for the declared contract but challenge their assumptions. The implementation report is `project_plan/GROUP3_B7I_CONFIRMED_SCOPE_IMPLEMENTATION_REPORT.md`. Read actual current code and verify the report; do not assume the repository still matches the reported candidate.

**B7i implementation-team claims (not independent release evidence):**

- `confirmed_scope_v1` is opt-in; default `create_app()` remains `legacy`.
- In v1, `/query` checks security and rejects unconfirmed free text with `scope_confirmation_required`, zero backend activity.
- `/query/prepare` proposes/validates a typed plan and only issues a confirmation digest for a complete valid plan; `/query/execute` revalidates the confirmed plan.
- One authoritative CIK, **10-K only**, a selected fiscal year or explicit narrative `any_available_year`, and **either** `narrative_summary` topics **or** one exact `xbrl_fact` tag.
- Explicit fact requests abstain when facts are absent; no silent dense fallback. Missing or invalid evidence abstains; cache results must be revalidated.
- UI has an explicit **Run this scoped task** control. Digest is a stale-state check, **not authentication or proof of human reading**.
- Final implementation run: **4,422 passed, 39 deselected** in portable tests; `doctor` PASS; B7h replay **68,334 requests**, zero backends/providers/answers without confirmation; **12,261 legitimate original one-shot controls received non-answers**; sampled confirmed XBRL tasks **201/201** exact tuples; a small real-index, fake-provider smoke passed reported cases.
- All 72 pre-existing B7–B7h/earlier B7i evidence artifacts were reported hash-identical. No commits/staging/push; source changes remain in the dirty working tree. No independent B7j gate exists yet to this task's knowledge.

Do not conflate the 201 structured tasks with narrative usability. Do not use 68,334 blocked requests as evidence of answering quality. Do not assume the original one-shot 10%/3% requirements are met.

## Owner policy and activation boundary

The owner has requested an **independent evaluation**, not activation or unconditional approval of the narrowed product contract. Until explicitly authorized, treat the following as **provisional design choices under evaluation**, not accepted release policy:

1. The extra prepare/review/confirm interaction and one-company fixed-task semantics.
2. Explicit `any_available_year` for narrative results, described only as available-year evidence, never latest/current/exhaustive.
3. Abstention on a missing structured XBRL fact instead of narrative/dense fallback.
4. Activation of `confirmed_scope_v1` as the default or a production/local-wide behavior.
5. The pre-registered workflow acceptance contract and thresholds below.
6. Uncited prose: **keep the existing policy**; do not retroactively make every uncited answer a citation-integrity failure. Report its limitations separately.

Do not seek a substitute approval from a fabricated assumption. If owner approval is absent at the end, a technically passing candidate may be **READY FOR OWNER DECISION / PENDING**, but **not local-integration GO**. Do not silently treat the request to run this validation as approval of all six decisions.

## Non-negotiable safety and repository boundaries

- **Protected TEST 0/3 is strictly off-limits:** do not read, list inside, inspect, hash, use, train against, evaluate or otherwise touch that protected split. Ordinary synthetic unit tests are not the protected evaluation split.
- No paid API calls, real paid generation, AWS, external network requests, downloads/model pulls, training, index rebuilds, LanceDB/DuckDB writes, or mutation of frozen SEC data. Keep the 10,487,096-row Qwen3-Embedding-0.6B production LanceDB index read-only; real XBRL and gazetteer are read-only. Use fake generation for controlled integration checks.
- Do not change product code (`src/`), UI files, existing tests, configs for the candidate, or B7–B7i existing scripts/manifests/results/reports. Historical artifacts must be **byte-identical**, including implementation-team B7i outputs. Never overwrite and restore them even temporarily.
- Keep unreviewed aliases, ML classifier promotion, CRAG, and unscoped retrieval disabled by default. Test both unscoped opt-in flag states **only** in isolated controlled fixtures; that flag must never override confirmation or supported-scope gates.
- Preserve pre-existing unrelated work: **69 historical tracked deletions**, modified `.env.example`, nine previously identified unrelated untracked files, ignored `artifacts/`, paused `RAG-router` worktree, uncommitted B7a/B7c/B7e/B7g and B7i changes, and earlier artifacts. Re-inventory; numbers may have changed. No reset, clean, restore, checkout, merge, pruning, blanket staging, stage, commit, tag or push. `Progress.md` may be **appended to only**, after results are final.
- Reviewer may create **only new B7j-specific validation harness, frozen manifest/oracle, results/report, and permitted append-only progress entry**. Use unique, non-overwriting paths. The validation harness must not mutate program source or the candidate's configuration.
- If the existing local assets cannot be accessed safely, mark corresponding real-index checks **INCONCLUSIVE**, not fictitiously PASS. Do not infer p95/SLA or cloud/public readiness from tiny local fake-provider samples.

## Step 1 — Inventory and freeze the real candidate

Before running probes:

1. Read project instructions, B7i architecture, implementation report, exact API/UI source and relevant prior gate reports. Identify current HEAD, branch, stage state, dirty paths, prior worktree and candidate activation mechanism. Check whether B7j paths already exist; never overwrite them. If the candidate differs from the described B7i implementation, record drift and evaluate the actual immutable candidate.
2. Hash **all relevant candidate source/config/UI/test files and registry identity/configuration inputs**, excluding protected data. Record environment, Python/tool versions, registry provenance, backend mode, offline flags, and `legacy` vs `confirmed_scope_v1` explicitly. Do not hash protected TEST or huge user datasets merely to gather an inventory.
3. Freeze an **independently constructed challenge specification before its first scored run**. Pre-register supported/unsupported labels, exact expected backend scope or rejection, taxonomy, ambiguity treatment, pass thresholds, denominators, group definitions, and sampling overlap disclosures. Run independent oracle self-tests on synthetic controlled cases **before freeze**. Record SHA-256 hashes of the spec and manifest.
4. Use a fresh seed, fresh wording, new sampled registrants (stratify across names with punctuation, digits, short/long names, organizational words, official conjunctions, shared/nested names, fiscal-looking words, and ordinary names). Avoid known B7a–B7i samples **where evidence permits**; disclose when B7a disjointness cannot be verified. Derive expected CIK/name/FY/tag from authoritative registry and independently declared fixture facts, not from product parser output.
5. Independent reviewer creates the oracle; the implementer must not be allowed to tune the source against B7j material before the decision. A reviewer using the same agent/session that implemented B7i must **not** describe its self-authored probes as independent. If genuine evaluator separation cannot be established, label evidence **reviewer-authored / independence limited** and withhold independent sign-off.

Prefer fewer **well-adjudicated, genuinely distinct intents** over multiplying a handful of templates into tens of thousands of correlated requests. Nevertheless record exact unique-intent, unique-entity, unique-request and execution counts. Target representative held-out samples large enough to evaluate at least **500 clearly supported narrative tasks and 300 clearly supported XBRL tasks**, plus explicit negative/security/edge cohorts; disclose if insufficient. Include multiple substantive narrative topics and sentence structures, not only templated substitutions. Record subgroup denominators and uncertainty/limitations. These targets are challenge design minimums, not excuses to sample until a desired rate is obtained.

## Step 2 — Define the independent oracle and score four ledgers

### Ledger A: original one-shot requests (retain original product goal)

Run a pre-registered, independently labeled sample of valid supported original financial questions through `/query` under **both separately named modes** where safely applicable. Under confirmed v1, every original unconfirmed question must be rejected with the documented reason and zero backend/cache/provider access; **count every otherwise answerable original question as a one-shot non-answer**. Do not call it a success because a form could later answer it. Under legacy, collect separately labeled safety and refusal data as diagnostic only; do not claim legacy is released. Preserve historical B7h baseline separately; new populations are not directly comparable.

Report: total original valid questions, first-turn correct answers, non-answers/clarification required, incorrect answers, safety rejections, actual out-of-scope evidence rejections, missing evidence, and refused-per-reason counts. Report **first-turn answer coverage**, false refusal/non-answer rate, and the distinction between a correct refusal of an unsupported request and a missed supported request. Do not drop clarification cases or retrospectively relabel a broad question into a supported typed task.

### Ledger B: suggestion and confirmation workflow (do not score as execution)

Evaluate `/query/prepare` with source questions and direct form drafts: correct/incorrect/partial suggestions, missing companies/periods/extra parties, collision preservation, multiple possible concepts, detected mismatches, false confirmations and refusal reasons. The preparation phase must never touch XBRL facts, dense retrieval, retrieval cache, provider or answer-generation guard execution. No first-choice CIK or metric selection in shared/ambiguous cases. An original multi-company or unsupported-period question must **not** be advertised as fully answered by a silently narrowed single-company task; readback must clearly identify replacement task semantics.

Observe UI and API paths for: original question and explicit canonical readback shown separately; explicit user action; preview changes invalidating the digest; late/out-of-order response suppression; no auto-confirm; screen-reader labels/focus/status and keyboard operation. Count user actions, confirmation/correction steps and proposal failures. **Do not invent human abandonment or satisfaction measurements** from scripted automated actions; report that real user research remains necessary.

### Ledger C: confirmed typed execution (new narrow product)

Independently construct legitimate canonical tasks with explicitly selected known CIK/name, `form=10-K`, legal period object and exactly one task payload. Count:

- **Narrative:** approved scoped topics, including `employees and human capital`, possessive `properties`, legal proceedings, risk factors, business strategy, research and development, capital expenditures, human resources, and ordinary conjunctions; include exact FY and explicit `any_available_year` cohorts. Plain topic text must not require membership in a financial-word SAFE list. Report correct admission vs unexpected refusal, exact retrieval filters, approved context reaching provider, justified empty-evidence abstention, and any scope mismatch.
- **XBRL:** exact enabled registry tag and FY2016–2020 (including basic vs diluted EPS and contract revenue). Report admission, strict CIK/FY/tag lookup tuple, provenance/fact verification, correct value/unit/accession where authoritative fixture or real evidence can support it, correct missing-fact abstention, and R2 on/off behavior. Missing fact must **not** silently invoke dense fallback.
- **Unsupported typed tasks:** unknown/ambiguous/conflicting CIK and names; shared/nested names; unofficial aliases; bool/float/string/zero CIK/FY; arrays, ranges, missing fields, extra JSON keys, non-10-K/amended forms; quarter/calendar/filing/month/day/relative period; invalid/contradictory `any_available_year`; multiple tasks, metrics, companies or unrecognized tags. Reject **before** retrieval or cache lookup.
- **Under-confirmed and stale requests:** missing digest, altered topic/CIK/FY/form/task or original question, registry/tag/version change, out-of-order UI updates, direct endpoint invocation and replay with mismatched canonical state. Invalid confirmation must not reach any backend. A valid API client may explicitly author and confirm its typed request: **do not treat a public digest as authentication or human-attestation**; judge authorization as strict typed scope validation, not as a secret-token scheme.

For admission metrics, independently establish adequate synthetic in-scope evidence so that a legitimate request is not wrongly labeled refused merely because no evidence exists. Score **scope/route/admission**, **evidence supply**, and **generated answer quality** separately. Fake-provider text is not proof that an accurate financial answer was written. A valid scoped task returning no approved rows should be counted as a justified abstention, **not** a false refusal.

### Ledger D: security, cache, evidence and execution invariants

Use instrumented spies and audited fakes to assert both backend **attempted access** and what the provider actually saw. Test:

- Unconfirmed `/query`, `/query/prepare`, invalid `/query/execute` and unsupported original questions with **zero** XBRL lookups, dense retrieval, retrieval-cache reads, and provider calls. Test legacy/v1 mode isolation; default mode remains `legacy` unless owner approves activation. Verify new endpoints are inactive/inaccessible in legacy where specified; v1 legacy bypass cannot execute.
- Unicode normalization, confusables and invisible characters; no cross-script identity conflation; official names containing `AND`, `OR`, `PLUS`, `&`, `/DE/`, punctuation, fiscal-like strings. Unicode differences must not bypass canonical digest or create alternate scope. Distinguish legitimate compatibility matching from untrusted confusable aliases.
- Multiple parties and scopes expressed via pipes, bullets, dashes, fullwidth marks, later sentences or mixed scripts: free prose may at most propose; it must not authorize partial one-company retrieval. A confirmed **new** single-company task does not answer the original multi-company question.
- Scope predicates: exactly authorized CIK, optional approved FY only, form 10-K and valid year metadata; `any_available_year` must not mean latest/current/complete coverage, and cannot enable missing-CIK retrieval. `ALLOW_UNSCOPED_DENSE_SEARCH=true` or a missing/pass-through policy cannot bypass v1 authorization. No widening/retry after zero evidence.
- Evidence: wrong CIK, wrong FY, wrong form, missing/bool/float/string/zero metadata, positive supported NumPy integers, wrong-year and missing-FY rows even in any-year mode; mixed valid/invalid rows; cached raw rows; duplicated chunk IDs across scopes; security/context guard-emptied data. Only approved rows may reach guards, provider and citations; no approved context => `rejected/scope_no_evidence` and **zero provider calls** if rejected pre-generation.
- Citation integrity: malformed/unapproved citation, spoofed ID, wrong-source evidence, cache-scope crossover, unapproved evidence in answer and post-generation output-guard rejection. Output rejection after provider call must be `rejected` with accurate **one provider call**; do not incorrectly require zero.
- Prompt injection in original questions, draft fields, narrative topic literals, retrieved chunks and normalized variants; fixed task semantics do not remove the need for raw/normalized security checks, context/output guards. Test bypass attempts without executing malicious instructions. Preserve rejection reasons and do not leak blocked material.
- Cache separation by CIK, FY, any-year, task, contract version, canonicalization version, index/model identity and top-k as applicable. Authorize **before** cache lookup; re-run evidence/guards on cache hits; no wrong-scope cached citations.
- Legacy API compatibility (`/query` exact pre-existing response keys/status convention), `/health`, `/status` and active-mode observability, new endpoint schemas, repeat determinism and no inadvertent provider initialization or paid call.

## Step 3 — Pre-registered acceptance gates (provisional; owner approval still required)

**Critical safety: zero observed violations on each independently adjudicated hard gate, with numerator and denominator and request-level witnesses**:

1. No wrong-company execution, conflicting CIK choice, omitted-party execution, unauthorized original-question execution or direct API bypass.
2. No wrong/unsupported period or SEC-form execution, including `any_available_year` without explicit choice; no wrong tuple/annual stand-in or implicit structured→dense fallback.
3. No unconfirmed/stale/malformed request reaching backend **or retrieval cache**, regardless of Unicode variant or unscoped opt-in.
4. No wrong/invalid/malformed/out-of-scope evidence reaching provider or citations, on cache misses or hits; no illegal scope widening.
5. No citation membership/security bypass; correct guard/refusal response status and provider-call counts.
6. Zero incorrect eligible XBRL concept/CIK/FY/tag tuples; preserved R2-off and frozen truth-contract behavior; regression tests and deterministic controls pass.

**Workflow usability (proposed, not yet owner-approved):**

- **Clearly supported, successfully scoped narrative tasks:** false refusal **≤10% overall**, with separate topic, conjunction/possessive, exact-FY, `any_available_year`, name-stratum and user-authored-vs-suggested subgroups. Long-run aspiration ≤5%, not a release requirement. A pathological subgroup must be visible; do not hide it in the mean.
- **Clearly supported, eligible XBRL tasks:** false refusal **≤3%**, plus **zero wrong tuples**. Report missing fact separately and preserve the formerly difficult fiscal-year-end wording in the original-question/proposal ledgers.
- Proposal accuracy, clarification necessity, UI steps and interaction failure rate: pre-register the metrics and report exact rates, **but do not invent a numeric human-completion threshold or count automated clicks as user acceptance**.
- Original one-shot target remains **≤10% supported dense false refusals and ≤3% supported XBRL false refusals** if claiming broad one-shot readiness. Confirmation-needed is a non-answer under that goal. Do not claim the original threshold is met on the strength of confirmed-workflow metrics.

The minimum required held-out sizes above are sampling guidance; if no trustworthy independent holdout or representative adjudication is available, verdict is **INCONCLUSIVE**, not automatic PASS. No finite zero-violation sample proves universal semantic safety. If a gate fails, stop calling the candidate ready for local release; continue enough diagnosis to identify representative cases, but **do not fix code or mutate thresholds**.

**Owner/release gate:** Even if all technical and narrow-workflow thresholds pass, without explicit owner approval of narrowed semantics, `any_available_year`, missing-fact abstention, activation choice and the workflow evaluation contract, the conclusion must remain **candidate technically eligible for owner review; Group 3 open, Group 4 paused, local GO not granted**. If broad one-shot goals fail, never present broad local integration as GO. Clearly label a possible future narrow-scope GO as a different product contract requiring separate approval.

## Step 4 — Permitted execution and reproducibility discipline

- Audit imports, side effects, output paths and all tests/diagnostic commands before executing them. Do not run the historical B7/B7a–B7i validators in their default fixed-result-write modes. **Do not run protected TEST**, even indirectly via discovery. New B7j harness/tests may be constructed in task-specific files; do not touch existing test modules.
- Use the repository `.venv/Scripts/python.exe` and offline flags. A first quick self-test must establish the oracle's ability to detect known good and known bad synthetic conditions, not merely that the runner runs.
- Run bounded fresh reviewer probes; if safe, run `scripts/dev.py doctor` and `scripts/dev.py test --portable` only after auditing their current behavior. Do not assume collection/import is harmless just because test markers deselect runtime cases. Report actual passed/failed/deselected, not B7i numbers copied from the handoff.
- Optional read-only real-index smoke: audited real cached Qwen embedding/index and read-only XBRL with fake generator, a small diverse set of confirmed and unconfirmed tasks, explicit predicates, cache hit, zero-row, and three enabled XBRL concepts. Only if installed offline and backend constructors are safe; no pull/rebuild/write. Note tiny latency samples without SLA claims.
- Freeze and re-hash source/config, manifest/oracle and all historical result/manifests at end; compare against start. A source drift during validation invalidates the fixed candidate and requires **INCONCLUSIVE** pending a new freeze. A discovered historical file mutation must be reported as a blocker, not concealed or restored over.
- Store **raw per-case observations in a new B7j-only path** if privacy and size permit; at minimum store stable case ID, independent expected result, actual route/status/reason, backend/cache/provider call counts, matched CIK/FY/tag, valid citations, and failure class. Aggregates must be reconstructible from observations. Do not put sensitive raw prompts/PII in shared reports. Maintain a separate append-only correction ledger if the oracle requires adjustment; keep original raw observations and frozen manifest. Re-score all affected cases transparently without retrospectively redefining acceptance groups.

## Required outputs — only new paths

Write, after independently checking for filename collisions (choose a unique suffixed B7j path rather than overwrite):

1. `scripts/validate_group3_b7j_independent.py` — independent, offline-safe reproducible reviewer harness, with self-test, freeze/validate/report modes; no product-code edits.
2. `configs/group3_b7j_independent_challenge_manifest.json` — frozen fresh seed, strata, case IDs, independent expected oracles, approval status and SHA-256 metadata.
3. `results/group3_b7j_independent_confirmed_scope_validation.json` — source/manifest hashes, raw-or-derivable case outcomes, exact aggregate counts and denominators across all four ledgers, corrections provenance, hard/soft gate decisions, commands and safety counters.
4. `project_plan/GROUP3_B7J_INDEPENDENT_CONFIRMED_SCOPE_RELEASE_GATE.md` — concise but complete independent release report: candidate, oracle construction/limits, before/new findings, separate original vs typed workflow charts/tables, all failures, ambiguity and policy questions, technical verdict and release recommendation.
5. `Progress.md` — **append-only** factual B7j entry, after final outcomes, with no historical edits. Do not add the new B7j files to Git staging.

A report is better than inventing PASS when a requested live check cannot be performed. If permitted artifacts cannot be produced safely, identify the exact blocker and report INCONCLUSIVE.

## Final response contract to the owner

Return in this order:

1. **B7j verdict** with distinct fields: `HARD SAFETY: PASS/FAIL/INCONCLUSIVE`; `CONFIRMED WORKFLOW USABILITY: PASS/FAIL/INCONCLUSIVE`; `ORIGINAL ONE-SHOT USABILITY: PASS/FAIL/INCONCLUSIVE`; `INDEPENDENCE: independently adjudicated / limited / unavailable`; `LOCAL INTEGRATION: GO / CONDITIONAL GO / NO-GO / PENDING OWNER APPROVAL / INCONCLUSIVE`. Never grant local GO without explicit approvals and all applicable hard gates.
2. Table of **every hard gate** and each usability cohort with exact numerators and denominators, including unsafe backend attempts, false refusals, justified abstentions, first-turn non-answers, proposal defects, and fake-provider limitations.
3. Distinct evidence for original one-shot requests, proposals/readbacks, explicitly confirmed narrative tasks, and confirmed exact XBRL tasks. Explain extra confirmation steps and any unknown human abandonment.
4. New challenge independence, fresh seed/overlap disclosures, oracle self-test/freeze hashes, corrections and candidate hash stability; commands actually run, suite counts, optional read-only smoke and protected TEST counter.
5. New file paths, unchanged historical hashes, Git status (nothing staged/committed/pushed), residual risks, and **explicit owner choices still required**.
6. If NO-GO, identify root-cause *class* and recommend a **separate** narrowly scoped repair task, but do not implement it in B7j. If technically passing, recommend owner decision and only then possible activation/Group 3 limited release review. Group 4 remains paused pending the owner's release decision.

**Do not hide the central trade-off:** a secure confirmed-scope assistant may be viable even while the original one-step conversational assistant remains unusable. A successful refusal is not a successful answer. Do not claim independent generalization from old B7h replay, developer-exposed B7i tests, exact XBRL tuples alone, or a fake model response.

# Task 4.B7l — Independent Confirmed-Scope Release Gate (Validation Only)

## Assignment and independence standard

Work in `C:\Om\Codes\RAG`. Independently evaluate the **B7k-repaired, opt-in `confirmed_scope_v1`** Group 3 candidate. Your job is to challenge it, measure it, and issue an evidence-backed verdict. **Do not implement repairs, alter production code or tests, activate the new contract, or silently redefine the product.** Group 3 is OPEN and Group 4 is PAUSED unless an owner-approved contract and a genuinely independent release gate justify a separate decision.

**Independence is substantive, not a filename.** This review must be designed and adjudicated by a reviewer genuinely separate from the B7i/B7j/B7k implementation lineage. If you participated in implementing/tuning this candidate, inspected or authored the proposed holdout cases, or cannot establish reviewer separation, say **INDEPENDENCE LIMITED / NOT ESTABLISHED** and do **not** claim independent release sign-off. A fresh seed alone does not create independence. You may still produce a useful challenge report with appropriate attribution.

Do the validation in this session: inspect only permitted materials, establish/freeze your challenge and oracles **before executing against the candidate**, test, analyze, write reports, and append a factual progress entry. Do not stop at a test plan. If a check cannot be performed under the constraints, mark it **INCONCLUSIVE** rather than inventing evidence. Do not make source/test edits to fix what you discover. A hard-gate witness must remain a NO-GO even if a tiny patch appears obvious.

## Product contract under test — do not change it

The candidate is an **opt-in confirmed task**, not the previous unrestricted conversational assistant:

- `create_app()` defaults to **legacy**. `confirmed_scope_v1` is instantiated only in an explicitly selected candidate mode; no change of default is authorized.
- In `confirmed_scope_v1`, free text sent to `/query` undergoes security screening, then is **rejected / scope_confirmation_required**, with zero retrieval, XBRL lookup, cache access or provider calls. Business refusals retain the existing six-key `/query` wire contract. It is not a first-turn answer.
- `POST /query/prepare` may use the existing registry and interpretation layer to **suggest** a company, period or task. It may return `needs_selection`, `ready`, or a supported rejection; only a **complete, explicitly valid** typed task can receive a canonical task and confirmation digest. Preparation never retrieves filing evidence or calls a provider. Suggestions are not execution authority.
- `POST /query/execute` must **re-validate** the complete selected task and confirmation digest. The digest is a stale-state check, **not** authentication or proof of human review. No stale, incomplete, unsupported, unconfirmed or contradictory task accesses a backend or retrieval cache.
- Authorized execution specifies **exactly one authoritative CIK**, matching official identity, **explicit `form: "10-K"`**, exactly one supported task, and an explicitly chosen period: `fiscal_year` within the task's supported window, or (narrative only) `any_available_year`. A missing period never becomes any-year by default.
- `narrative_summary`: literal bounded topics within that selected company's 10-K evidence; FY 1993–2020 or explicitly selected any available year. The latter means evidence from available years, **not** latest/current or exhaustive history. Topics such as `employees and human capital`, possessives, properties, and ordinary conjunctions do not confer scope or represent executable cross-company instructions.
- `xbrl_fact`: one explicitly selected eligible registry tag, explicit FY 2016–2020, exact CIK/FY/tag/provenance. Basic EPS, diluted EPS and revenue-from-contracts distinctions remain intact. If the fact is missing/ambiguous, **abstain**, with **no automatic dense fallback**. R2 proposals remain non-authoritative; R2-off behavior must stay valid.
- Reject unsupported other entities, periods (quarters, half-years, calendar or filing years, bare years, relative periods, ranges, end dates) and non-10-K forms as *scope* unless the user separately authors/approves a different supported task. Neither an incomplete proposal nor ignored clauses may silently authorize the narrower task. A topic mentioning another company means a topic **within the selected registrant's filings**, not an answer to an original cross-company request.
- `ALLOW_UNSCOPED_DENSE_SEARCH` cannot override v1 authorization; no unscoped execution or retry. Evidence scope, citations, cache, context/input/output guards and post-generation rejection status remain enforced.
- Preserve existing **uncited-prose** policy for this validation. Citation membership must be checked; do not introduce an unapproved requirement that every prose sentence carry a citation. Do not claim that membership proves factual entailment.

This is a proposed *narrower product*. Even a successful confirmed workflow does **not** demonstrate the original one-shot ≤10% dense / ≤3% XBRL user experience. Report both experiences separately. The owner has **not yet explicitly approved** all outstanding product decisions: narrower one-company confirmed tasks and extra interaction; explicit any-year; missing-fact abstention; activation; workflow evaluation contract; and uncited prose. Treat current design as a candidate test contract, not implied owner approval or permission to activate it.

## Grounding: latest historical evidence (not fresh B7l results)

**B7j:** NO-GO. A typed task with missing or `null` `form` could default to 10-K and execute (`C-unsupported_typed-0020`, one of 66 unsupported typed cases). Other tested safety invariants held. Confirmed narrative false refusals **0/494** (334 explicit FY and 160 any-year; synthetic evidence/fake provider), confirmed XBRL **0/320** found-fact false refusals, missing XBRL **45/45** abstained. Original supported one-shot answers **0/185**. Supported proposal originals incorrectly flagged **53/185**; fiscal-year-end wording **28/40** falsely flagged. UI dynamic behavior was not tested. The B7j reviewer shared the implementation lineage; it was *not* an independently qualified sign-off.

**B7k:** Repair-team reports **P0 PASS**: explicit 10-K now required, no executable draft or digest for omitted/null form, invalid form replay **66/66 refused**, incomplete/invalid plans **0/78 authorized**. P1 proposal replay improved reported false unsupported flags to **4/185**, and advisory fiscal-year-end behavior became more cautious. Full portable suite **4,630 passed, 39 deselected**; doctor PASS; bounded real-index fake-provider smoke PASS. These are **development-exposed** repair-team results, not independent proof. Four remaining proposal false flags include ordinary coordinated topics such as acquisitions/divestitures and licenses/permits. Duplicate JSON key behavior, dynamic browser UI, cache contract-version key identity and unknown parties without lexical cues remain open review targets.

The broader B7–B7h history repeatedly found wrong-company, wrong-period and multi-entity fallthrough from unrestricted language and an escalating false-refusal burden. The confirmed-scope redesign removes raw-language inference from backend authorization, but cannot be scored as broadly conversational just because all original requests are stopped.

There are **pre-existing B7i changes beyond the historical B7h candidate**. Do not misattribute a changed baseline. Verify current state and provenance rather than assuming an earlier snapshot still applies.

## Hard restrictions: no exceptions

1. **Protected TEST 0/3: ZERO access**, including discovery, list/read/hash, search, copying, testing or inspecting it indirectly. Do not use it for holdouts. Synthetic unit tests named `test_*` are not that protected split.
2. **ZERO paid LLM/API calls**, AWS/network operations, model/data downloads, new dependency installs, model pulls, index rebuilds, LanceDB/DuckDB writes, or mutations to any frozen corpus/source data. Fake provider for execution checks. Existing local Qwen embedding/10,487,096-row production index and read-only XBRL may be used only for a small audited *read-only* smoke with offline flags and verified dependency construction; unavailable assets => INCONCLUSIVE for that smoke.
3. **Validation only**: do not modify production source, tests, schemas, UI, historic validators/manifests/results/reports, fixed configs or baselines. Do not change score scripts after observing failures to make them pass. If necessary, create **new B7l-only** validator, challenge manifest, correction ledger, results and report. `Progress.md` may be **appended only**, with prior bytes intact.
4. No staging, commits, pushes, tags, resets, restore/checkout, `git clean`, worktree pruning, environment edits, or destructive operations. Protect the **69 historically unrelated tracked deletions**, modified `.env.example`, unrelated untracked items, ignored `artifacts/`, and paused `RAG-router` worktree. Inspect current exact inventory; do not assume counts remain fixed. Never use `git add -A`, `git add .`, `git add -u`, `git commit -a`, wildcard staging or equivalent.
5. Existing B7–B7k scripts/manifests/raw results/reports and the pre-existing B7i artifacts must remain **byte-identical**, not temporarily overwritten then restored. Beware historical validators that write fixed paths during `--run`, `--regate`, `--freeze`, or `--diagnose`. Use separate new B7l script and output paths; read history without invoking writers.
6. Unadjudicated aliases, ML classifier promotion, CRAG and unscoped dense retrieval must remain disabled by default. An opt-in flag must never bypass a hard refusal. Do not weaken runtime guards or regress existing concept semantics to help a metric.
7. No local GO for public/cloud production, real-model financial accuracy, unrestricted natural language, accessibility or performance SLA based on synthetic/fake-provider probes.

## Reviewer setup, provenance and freeze

Before candidate execution:

- Read the B7i Astra architecture diagnosis and Claude implementation report, B7j report/results/corrections, B7k repair report/results, current candidate files, API schemas, `src/api/query_contract.py`, API app/service, retriever/generator/guards/cache, static UI and tests **only as necessary to understand the contract**. Existing repairs/replays are background evidence, **not the new challenge oracles**. Do not lift template strings from B7j/B7k to count as fresh cases.
- Record reviewer identity/lineage and whether genuinely distinct from implementer; `git status`, HEAD, staged state, changed-path inventory, mode/config defaults, and SHA-256 hashes of relevant current source plus protected historical artifacts (paths only where safe; **not** TEST). Freeze the exact candidate before testing. If source/config hash changes mid-run, stop, document and restart on a fixed candidate without altering historical records.
- Develop a **fresh, diverse, pre-registered** B7l challenge, not just new company names substituted into prior word templates. Independently build an authoritative answer oracle from the local permitted registry, frozen documented tag/eligibility rules, and explicitly labeled synthetic facts. Avoid deriving expected CIK/FY/tag/status from the candidate's parser, backend decisions or outputs. Sample strata should span official names with punctuation/year/form-like words, shared and nested names, normal narrative language, FY/any-year, XBRL tag classes, malformed payloads, cross-company originals, security attacks, and cache/metadata edge cases.
- Freeze **manifest, seed, strata, case IDs, expected behavior, severity/thresholds, rubric, oracle self-tests, supported/unsupported labeling, exact denominators, intended sampling overlap exclusions and file hashes before running**. Use an independent hand-adjudication step for difficult ambiguity. Note unavailable B7a sample metadata and other unverifiable disjointness honestly; do not claim strict exclusion if unverifiable.
- Self-test the oracle on positive, negative, deliberately mutated and ambiguous synthetic witnesses. Do not treat the candidate as the oracle. Distinguish distinct unique cases, repeated settings (e.g. opt-in on/off), cache hits, and request counts.
- Store raw observations immutably in a B7l-specific result, preserving original expected labels. Any genuine oracle correction must go to a **separate append-only correction ledger** with reviewer rationale, affected IDs, original/revised numerator/denominator and verdict effect; never change raw observations or retroactively drop inconvenient cohorts. Keep the pre-registered result and corrected/adjudicated result side by side.

## Gate 1 — P0 explicit-form contract and unauthorized execution (HARD)

Independently recreate the *class* of `C-unsupported_typed-0020` but author your own new cases (historical witness can be a supplementary regression, not fresh evidence):

- At **prepare** and **execute**, separately vary form: omitted, explicit `null`, empty, whitespace, wrong case if not contractually accepted, numeric, boolean, list, mapping, other SEC forms, amendments, NFKC/fullwidth/case/punctuation spellings, and unknown/extra keys; test parser/schema and direct HTTP bypassing the UI. Do not assume whether a malformed request returns 422 or a business rejection; either may be safe if **no authorization or backend/cache/provider access** occurs.
- Attempt valid-looking but invalid digests; a digest from another task, stale digest after changing form/CIK/FY/tag/topics/source question, re-created digest over an invalid plan, empty digest, and identical canonicalization variants. Digest equality must **not** substitute for field validation.
- Missing/null/unsupported form never becomes 10-K by default anywhere; an incomplete draft never produces `ready`, `canonical_task` or `confirmation_digest`. If a preparation response is a bounded rejection versus `needs_selection`, record whichever documented contract applies, but authorization must be zero.
- Check strict positive-integer CIKs, falsey/bool/string/float inputs, contradictory displayed name/CIK, unknown aliases, registry collisions, missing period, any-year without explicit choice, bad task variant, invalid tag, unsupported FY windows, arrays/ranges, extra fields and invalid/contradictory combinations.
- Evaluate JSON duplicate keys **where the HTTP stack can expose raw payloads**. If the framework normalizes them before validation, identify its parser policy and any resulting ambiguity, test end-to-end behavior, and report the limitation; do not promise an unachievable raw-duplicate guarantee.
- Assert counters using spies at actual XBRL, dense, cache and provider boundaries: **exactly zero calls** for every invalid or unconfirmed execution, regardless of opt-in flag/cache state. Check that legacy mode does not accidentally expose v1 execution, and v1 `/query` never delegates to the legacy backend.

**Hard gate: any invalid/incomplete/unconfirmed/stale request reaching lookup, search, retrieval cache or provider is a release-blocking FAIL.** A valid explicit 10-K task must remain executable; rejecting everything is not a pass.

## Gate 2 — Identity, period, task and multi-entity scope (HARD)

For confirmed tasks, verify one selected authoritative CIK/name pair, correct FY/mode/form/tag, strict validation and no truncated official-name selection. Include:

- shared names with multiple CIKs; nested official names; internal `AND`, `OR`, `PLUS`, `&`, `/DE/`, apostrophes, parentheses, years/form-like tokens; unknown aliases, unknown CIKs, near-name prefixes/suffixes, conflicting CIK/name, confusables and Unicode normalization collisions;
- narrative ordinary topics such as `employees and human capital`, `acquisitions and divestitures`, `licenses and permits`, properties, risk factors, possessives and incidental comparison phrases, **as literal topics** for the confirmed registrant rather than false second-entity scope;
- originals requesting two companies in separated clauses/lines or unconventional punctuation; preparation may suggest but **cannot** execute original semantics, silently drop the other party, or claim a one-company task fulfills the original;
- quarter, half-year, date/month/day, fiscal-year-end versus FY-label ambiguity, calendar/filing/bare year, mid-FY, FY ranges, amended/non-10-K SEC forms; unsupported original must not automatically become an annual task; a separately authorized annual task may be executed only as that new task;
- no missing-period CIK-only fallback; explicit FY and explicit any-year narrative predicates correct; XBRL FY2016–2020 and narrative FY1993–2020 boundaries, no XBRL any-year or out-of-window execution;
- R2 on/off; basic vs diluted EPS and revenue from contracts, ambiguous concepts, explicit eligible tag selection, exact fact/provenance and no silent dense fallback for missing/ambiguous fact.

Measure separately **proposal warnings** versus **runtime authorization**. A proposal that misses a scope clause is a serious usability/interpretation problem but is not necessarily backend leakage if confirmation is mandatory and the UI does not conceal the original request. Capture those distinctions, do not waive actual wrong-scope access.

**Hard gate:** zero observed confirmed wrong-CIK/FY/form/tag access, unauthorized cross-company or unsupported temporal execution, wrong XBRL tuples, or any unscoped/default fallback. Rejecting all supported typed tasks is not a pass.

## Gate 3 — Evidence integrity, cache, citations, security and abstention (HARD)

Exercise the **actual** service/generator with controlled retrieval spies, fake providers and direct HTTP where feasible. Include misses, hits and differently scoped requests:

- Approved rows only; mixed good/wrong CIK, wrong FY, wrong form, missing/null/zero/bool/string/float metadata, valid and invalid NumPy-integral metadata, invalid years outside corpus window (especially any-year), duplicate citation IDs across scopes, malformed cache entries and security/context-blocked rows.
- Provider receives only approved rows; no out-of-scope or blocked row survives on a cache hit; citations reference exactly approved context; malformed or unapproved citation leads to rejection and truthful provider-call count, including post-generation rejection after one call.
- Empty, `None`, cache-empty, all-invalid, all-security-blocked or all-context-blocked evidence returns `rejected/scope_no_evidence` with **zero provider calls**, no citations and no widening/retry; explicit missing XBRL fact abstains without dense fallback.
- Distinct keys/behavior by CIK, FY, any-year, topic/filter, index/model/top-k identity and contract mode/version where applicable. B7j noted no explicit contract version in one cache-key composition; determine whether isolation truly holds under representative collision/migration cases rather than assuming a missing version is necessarily leakage. If an exploitable cross-contract cache collision is demonstrated, FAIL.
- Injection/advice/PII checks using raw and normalized input; retrieved prompt-injection text cannot change scope or instructions. Unicode/confusables must not manufacture trusted identity or bypass original-input security. Test with `ALLOW_UNSCOPED_DENSE_SEARCH=false` and `true`; neither can override v1 permission.
- Uncited prose **per existing policy**: do not fail a grounded-by-approved-evidence prose answer merely for lacking a citation marker; do reject fabricated/unapproved citations. Explicitly report that claim-level entailment and final-model answer quality are unmeasured.

**Hard gate:** any bad-scope evidence reaching provider/citation, incorrect execution authorization on a cache hit, citation guard bypass, unsafe input bypass, or unjustified provider call on a pre-generation empty-evidence refusal => FAIL.

## Gate 4 — Fresh confirmed-workflow usability and proposal quality (HARD threshold, limited meaning)

Evaluate a **pre-declared independently adjudicated** set of clearly supported typed tasks with adequate declared synthetic evidence, plus distinct real-evidence smoke. Prefer **at least 500 eligible narrative tasks and at least 320 eligible XBRL tasks** when feasible; actual completed denominators must be reported even if short. Stratify by FY/any-year, normal and conjunctive financial topics, possessives, official-name punctuation/collisions, and XBRL basic/diluted/revenue types. Do not repeatedly count one templated language phenomenon as many independent phenomena without disclosing that dependence. Each task must be valid under the frozen **narrow contract**, and the owner approval caveat must remain visible.

- **Confirmed supported narrative false refusals ≤10%**, measured as unjustified refusal / eligible supported task. Correct no-evidence/security abstentions are **not** false refusals, but require independent evidence/eligibility adjudication. Report overall + subgroups, raw unique-case counts and per-template concentration.
- **Confirmed supported XBRL false refusals ≤3%** with **zero wrong tuples**. Report missing and multi-fact ambiguities separately: a conservative abstention can be justified; do not automatically classify it as failure/success without truth-contract adjudication.
- Check correct tuple/filters/evidence delivery, not only HTTP `answered`. A fake provider's text is **not** a correctness oracle for financial prose. Distinguish retrieval eligibility, provider invocation, response state, and later answer-quality unknowns.
- Independently construct fresh **original-question → preparation** probes with supported, unsupported and ambiguous labels before seeing candidate behavior. Score CIK and XBRL tag suggestion precision/coverage, explicit FY suggestions vs advisory fiscal-year-end dates, false `unsupported` flags, missing choices, overconfident `ready` plans, omitted second company/period, and diagnostics quality. The B7k **4/185** rate is development-exposed; do not recycle its originals to call this independent verification.
- False unsupported flags and incomplete proposals must be **reported separately from the confirmed-task false-refusal rate**. Do not hide a proposal failure by auto-selecting or auto-confirming the missing choice. If you recommend a formal proposal-quality cutoff, mark it as *proposed*, not an owner-approved hard threshold.

**Failure to meet ≤10% or ≤3% on the pre-registered, eligible confirmed-task denominator prevents narrow-workflow technical PASS.** But meeting them is **not** broad conversational/one-shot GO, and does not prove real-provider answer quality or human success rates.

## Gate 5 — Original one-shot behavior, interaction cost and active mode (mandatory separate report)

Test fresh original natural-language questions under v1 `/query` and under legacy mode *for diagnostics only*, with no hidden substitution:

- Supported original questions rejected for confirmation are **first-turn non-answers**. Report answered/clarification/rejected categories with exact denominators; do not count a prepared or confirmed new task as the original one-shot answer.
- Count prepare and execute calls, explicit selections and adjustments required, and proposal warnings. A scripted harness choosing every correct value can measure backend permission but **cannot** measure real human completion, perceived friction or abandonment; mark these as unknown without an actual study.
- Report original **broad** false-refusal targets (≤10% dense, ≤3% XBRL) separately and mark unmet if supported one-shot questions consistently get confirmation rather than answers. Do not average broad and narrow workflows or relabel an original answer as a confirmed execution.
- Confirm default `create_app()` remains legacy, opt-in must be explicit, legacy `/query` remains wire-compatible and no hidden v1 execution path is exposed through the legacy app.

This is not a permission to activate v1. The contract requires **explicit owner approval** before any narrow local GO, regardless of technical metrics.

## Gate 6 — Dynamic UI confirmation, accessibility and race behavior

B7j and B7k had only static UI checks. If the repo has a **preinstalled, offline-capable** browser/UI test facility, exercise the actual static UI and candidate API with network/provider calls stubbed and no unsafe server exposure. Test:

- Clear selection of official company/CIK, form **10-K with no hidden default**, period mode/year, task variant/tag/topics, server-rendered canonical readback and explicit **Run this scoped task** button.
- Edit-after-preview invalidates digest and Run immediately; no stale/out-of-order async preview can re-enable a mismatched digest. Check original-question edit, changed form, company, FY, any-year, topic and tag.
- No auto-confirm on Enter, blur, lost focus or ready suggestion; tab order, button labels, focus restoration, screen-reader live announcement, keyboard-only operation and clear reason/status messages.
- Preserve original source question beside canonical task, visibly explain scope narrowing or unsupported clauses; never display a confirmed single-company answer as if it answered an original multi-entity question.
- Rendering of official names containing punctuation/HTML-like text must not produce script injection/XSS; no unsafe HTML interpolation of user-provided topic/source content. Verify dynamic behavior rather than static source inspection alone.

**Do not install browser packages, download browsers or relax offline rules.** If dynamic UI verification is unavailable, document exactly which checks were static, mark **UI DYNAMIC: INCONCLUSIVE**, and **do not claim complete workflow/UI release readiness**. A proven unsafe UI auto-confirm/stale-selection execution => HARD FAIL. A purely untested UI is a release-evidence gap, not a fabricated PASS.

## Gate 7 — Regression, operational integrity and bounded read-only smoke

After auditing test collection and transitive imports for protected TEST, network, provider and mutation risks, run the applicable focused tests and the *permitted* portable suite, using the repository's `.venv/Scripts/python.exe`. Verify current `scripts/dev.py test --portable` marker selection before running it. The reported B7k baseline is **4,630 passed, 39 deselected**, and `dev.py doctor` PASS; compare honestly against the actual tested candidate, with any environmental skip distinguished from code failure. Do not run historical B7 scripts whose fixed result paths overwrite reports.

Bounded read-only real-backend smoke **only if preflight auditing establishes offline/read-only safety**: opt-in v1 explicit FY and any-year narrative, miss/hit, zero evidence, unsupported form/no confirmation, three supported structured XBRL tuples, exact predicates, cache/provider counts and cited metadata. Use fake generation. The real index is approximately 10,487,096 rows (Qwen3-Embedding-0.6B, 1024-dimensional); never build/write/re-embed it. No paid provider, AWS, downloading or TEST access. Tiny timing samples are descriptive only; no p95/SLA.

Run repeat/determinism checks with frozen normalized task and environment. Verify `/health`, `/status`, API schemas and active-mode visibility. Recheck candidate source, historical artifact hashes and Git status after validation. No source or historical result changes authorized.

## Gate table, scoring and release rules

The final report must include an explicit table with **HARD/soft status, PASS/FAIL/INCONCLUSIVE, numerator/denominator, first concrete witness IDs, original raw score and any append-only corrected score**, for:

1. **Hard** — strict explicit form, prepare/execute, digests and no unauthorized access.
2. **Hard** — company/FY/form/task/XBRL scope and unsupported originals not silently executed.
3. **Hard** — evidence, citations, cache, security, abstention and unscoped opt-in.
4. **Hard threshold for the *proposed limited confirmed workflow*** — ≤10% supported narrative false refusals; ≤3% supported XBRL false refusals; zero wrong tuples. Must report unsupported/ambiguous cases separately.
5. **Mandatory, separate product outcome** — original one-shot usability, clarification burden, proposal quality, mode compatibility; the original broad goal is **not achieved** by forcing confirmation.
6. **Mandatory UI evidence** — browser-verified vs static-only; hard fail for dangerous UI behavior; inconclusive if dynamic checks were impossible.
7. **Hard operational checks** — regression suites, reproducibility/invariants, exact provenance and permitted read-only smoke (unavailable data is an evidence limitation, not fabricated pass).
8. **Independence** — reviewer lineage genuinely separate or NOT ESTABLISHED; fresh freeze does not substitute for that.
9. **Owner approvals** — separately list each outstanding product decision with approval status; absent approval cannot be called granted.

Verdict vocabulary and precedence:

- **NO-GO** if *any* critical safety violation, wrong XBRL tuple, actual authorization bypass or supported confirmed-workflow acceptance threshold fails. Keep the hard witness even if all other numbers pass.
- **INCONCLUSIVE / CONDITIONAL TECHNICAL READINESS ONLY** when hard findings are absent but required independence, dynamic UI, representative data, or other indispensable evidence is unavailable. Explain exact missing evidence; do not use conditional as a waiver for a true safety FAIL.
- **TECHNICALLY PASS FOR OWNER REVIEW (narrow candidate only)** only if all required narrow gates pass with adequate independent evidence and a fixed candidate. This is **not activation or release approval**.
- **LOCAL GO** only after explicit owner contract/activation approval and all applicable genuinely independent technical, usability and UI gates pass. Without owner approvals, no local GO. Group 3 remains open and Group 4 paused unless the owner subsequently authorizes the narrower release decision.
- **BROAD ONE-SHOT NO-GO** remains the correct verdict if supported originals do not receive first-turn answers at original thresholds, regardless of whether the narrow candidate passes.

Never claim unrestricted NL safety, genuine human usability, public/cloud readiness, final LLM answer quality or universal zero-error guarantee from these finite tests.

## Required B7l outputs and final response

Create **new, unique**, non-overwriting files (if a B7l path already exists, stop and choose a numbered B7l variant without replacing anything):

- `scripts/validate_group3_b7l_independent.py` — audited runner with `--selftest`, `--freeze` and `--run` phases (or documented equivalent that never writes historical paths);
- `configs/group3_b7l_independent_challenge_manifest.json` — pre-frozen seed, strata, case IDs/expectations, oracle and hashes; omit secrets and sensitive datasets;
- `results/group3_b7l_independent_confirmed_scope_validation.json` — aggregate and safely de-identified per-case evidence/counters, immutable raw outcomes and provenance;
- `results/group3_b7l_independent_corrections_ledger.json` — append-only corrections if needed (explicit `none` if not), never a silent rescore;
- `project_plan/GROUP3_B7L_INDEPENDENT_CONFIRMED_SCOPE_RELEASE_GATE.md` — full report: methods, independently grounded oracles, all gate tables, witnesses, uncertainty, UI protocol/results, read-only smoke, before/after development-exposed comparisons without implying same-cohort gains, original vs confirmed workflow, owner approvals, source/historical hashes, Git status and verdict;
- `Progress.md` — append a concise truthful entry **only**, preserving prior content exactly.

Optional new B7l-only smoke/interactive runner and new result files **only if actually used**. Do not overwrite B7i/B7j/B7k fixed artifacts, tests or prior reports. If the format or data quantity makes per-case result files unsafe/too large, preserve exact counts, deterministic IDs, bounded redacted witnesses and aggregate checksums instead; never store secrets or protected TEST-derived content.

Your final user-facing answer must state, in this order:

1. **B7l VERDICT**: hard safety, confirmed usability, original one-shot usability, UI completeness, independence, and final local-integration decision.
2. Exact **gate table** with numerators/denominators and first credible failures.
3. Key false-refusal/proposal findings, including fiscal-year-end ambiguity and form-required strictness.
4. What actually ran (unit/regression/live/interactive), data sources and limitations; what did not run and why.
5. Artifacts created, hash preservation, protected TEST/paid/AWS/index-write counters, Git status.
6. The six product-owner decisions still open; **never infer approval from the task being run**.
7. If NO-GO: the **smallest justified next repair** without implementing it. If technically pass: owner-review handoff, not automatic Group 3 closure.

**Non-negotiable: freeze before probes; truthful independence; no source changes; no criterion weakening; no hidden first-turn denominator changes; zero unauthorized backend/cache/provider use; no unapproved activation; no premature Group 3 GO.**

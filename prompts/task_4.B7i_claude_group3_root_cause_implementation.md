# Task 4.B7i — Claude Code: implement a confirmed-scope Group 3 candidate

## Assignment and authority

Work in C:\Om\Codes\RAG. Implement and verify the candidate described below. This is an implementation task for a later Claude session; the preceding Astra session performed static diagnosis only. Do not claim that this prompt or the design document constitutes owner approval of a changed product contract or a release GO.

The selected architecture is **confirmed_scope_v1**: free text may suggest scope, but only an explicitly authored and confirmed typed filing task authorizes a backend. Offer a narrative summary of selected topics within one registrant's 10-K evidence, or one exact supported XBRL fact for one fiscal year. A CIK/FY field attached to unrestricted executable prose is not an acceptable substitute.

Implement this as a reversible opt-in candidate and finish its reviewable code, tests, UI and evidence before asking for activation approval. Default activation remains unchanged until the owner approves the decisions below. Do not stop after a plan, only add a schema, or substitute more SAFE words/regex exceptions for the architecture. Do not promise that the broad one-shot language targets can be met by this narrower workflow.

You may consult project_plan/GROUP3_B7I_ASTRA_ARCHITECTURE_DIAGNOSIS.md for reasoning; this prompt is self-contained.

## Problem and actual starting point

B7–B7h repairs repeatedly patched visible examples while adjacent language escaped. Existing logic extracts recognizable fragments, then treats no detected objection as permission. A missed quarter/form can become an annual or CIK-only search; a missed second entity can become a one-company answer. Vocabulary checks mistake ordinary narrative topics for company extensions. Security/domain screening is distinct from semantic scope.

Historical B7h, not current measurements:

| Measure | Saved observation |
|---|---|
| Hard identity | 0 confirmed wrong / 18,888 |
| Ambiguous-language exposure | 3,762 backend accesses / 3,819; 0 independently confirmed wrong |
| Temporal/form | 9,912 unsafe / 35,577 after disclosed IQ-probe correction |
| Multi-entity | 5,544 unsafe / 16,884 |
| Unscoped opt-in | 5 not refused / 15 |
| XBRL concepts | 0 wrong tuples / 3,015; live 3/3 exact |
| Plain dense refusals | 575 / 603 |
| Dense conjunction refusals | 587 / 1,407 |
| Unspecified-period dense refusals | 402 / 402 |
| Incidental comparison refusals | 603 / 603 |
| Exact-name XBRL refusals | 1,416 / 9,648; 210 / 8,442 excluding one fiscal-year-end wording family |

Candidate observed by Astra: HEAD 62e23fb7796fdb0da30fcf645055686732532e38 on main, dirty. Eight source files already differ from B7h's recorded hashes: src/api/{comparison_guard,identity_boundary,period_intent,scope,service}.py, src/generation/minimal.py, src/router/understanding.py and src/guards/input.py. They already contain additional B7i normalization, vocabulary, period, domain-deferral and metadata changes. Never report B7h rates as measurements of those changes.

Pre-existing B7i files include four tests/test_b7i_*.py modules, scripts/validate_group3_b7i_holdout.py, scripts/validate_group3_b7i_live.py, configs/group3_b7i_holdout_manifest.json and results/group3_b7i_baseline_snapshot.json. Preserve them. The manifest claims isolated authorship but requires independent adjudication; it is not a completed release result. Its metadata has been inspected, so use fresh B7j release evidence. B7i's FY2019 IQ test conflicts with B7h's disclosed oracle correction. A B7i test intentionally permits FY-only unscoped opt-in. Record these as existing expectations, not authority for this new contract.

Inspect current state again before editing. Preserve all unrelated work, including 69 tracked deletions, modified .env.example, nine historically identified unrelated untracked items, ignored artifacts, and the prunable/paused RAG-router worktree. Counts may have changed; protect the actual inventory, not a guessed list.

## Non-negotiable boundaries

- Protected TEST 0/3 must never be read, inspected, tested, modified or included in discovery, hashes or challenge generation. Synthetic unit fixtures called test are not the protected evaluation split.
- No paid LLM calls, AWS access, network generation, downloads/model pulls, index/data rebuilds, LanceDB/DuckDB writes or frozen dataset mutation.
- Use injected fake generation for all implementation verification. A bounded real-index smoke may read existing local assets with offline flags and read-only DuckDB, after auditing its constructor/call path.
- Unadjudicated aliases, ML classifier promotion, CRAG and unscoped retrieval remain off by default. In v1, unscoped opt-in never enables execution.
- B7–B7h scripts, manifests, results and reports remain byte-identical, even temporarily. Preserve pre-existing B7i artifacts too. Never run a script that overwrites them and restore afterward.
- Progress.md is append-only during this authorized implementation. Preserve all existing content.
- No blanket staging, commit, push, tag, reset, clean, restore, checkout, worktree pruning or other destructive Git operation. No unsolicited Git staging.
- No cloud/public readiness, load/SLA or real-model quality claim based on fake-provider samples.

## Read and reuse these components

| Concern | Existing implementation |
|---|---|
| API/wire contract | src/api/app.py:create_app/query; src/api/schemas.py:QueryRequest, QueryResponse, StatusResponse |
| Orchestration | src/api/service.py:handle_query, _try_structured_xbrl_route, QueryOutcome |
| Scope/interpretation | src/api/scope.py:ScopePolicy.precheck/decide/understanding, ScopeDecision; src/router/understanding.py:QueryUnderstandingExtractor, normalize_query, mask_company_names, propose_retrieval_filter |
| Heuristics to remove from v1 authority | src/api/identity_boundary.py:boundary_violation/SAFE; src/api/comparison_guard.py:comparison_reasons; src/api/period_intent.py:classify_period/unsupported_form_shorthand |
| Authoritative local identities | src/api/dependencies.py:build_production_gazetteer queries DISTINCT cik,name from submissions; src/router/rules.py:CompanyGazetteer.entries/known_ciks/from_pairs |
| Concepts and facts | src/router/concepts.py:ConceptResolver.resolve, rules_with_concept_matching; src/router/rules.py:resolve_xbrl_concept/classify_intent; src/sql/xbrl_lookup.py:XbrlFactIndex.lookup; src/eval/truth_contract.py:eligible_facts |
| Security/domain | src/guards/input.py:check_input and _has_domain_signal; src/security/retrieval_guard.py:RetrievalSecurityGuard.filter |
| Retrieval and cache | src/retrieval/production.py:ProductionDenseRetriever.retrieve; src/retrieval/filtered.py:build_predicate; src/retrieval/cache.py:CachedRetriever, build_retrieval_cache_key |
| Evidence/generation/output | src/generation/minimal.py:_row_in_scope, MinimalGenerator._answer_with_diagnostics; src/guards/context.py; src/guards/output.py:check_dense_output/check_structured_numeric_output |
| UI | src/api/static/app.js:initChat/sendQuery/replaceWithAssistantMessage; index.html; styles.css |
| Existing regression surfaces | tests/test_api_{app,service,dependencies,metadata_routing,retrieval_cache_integration,static_safety}.py; test_static_ui.py; test_query_understanding.py; test_concept_matching.py; test_b6_routing_integration.py; test_b7*.py; guard/security/generation/retrieval tests |

Search every caller before changing shared signatures, including scripts and existing test fakes. Keep the frozen offline rules/eligibility/registry behavior intact. Prefer a small src/api/query_contract.py module for typed-task preparation/authorization, with routing orchestration in service.py, over a new framework. Reuse existing providers, models, retriever, guards and static UI. No new dependency is needed.

## Exact supported contract

### Identity

One authoritative CIK per executable task. Validate a positive strict integer (reject bool/string/float), membership in the loaded authoritative registry, and any supplied official name against the complete name/CIK pair. Derive the displayed name server-side; never silently ignore a conflicting supplied name.

Resolve whole selected name fields with documented normalization. Preserve every normalized collision. Shared names require an explicit CIK choice; a name plus a matching CIK disambiguates, while a conflicting CIK refuses. Nested names match the whole selected name, never a shorter substring. Preserve official names containing AND/OR/PLUS, ampersands, slashes, /DE/, punctuation, dates and form-like tokens without treating their internal tokens as query scope.

Unknown/unadjudicated aliases are not authority. Search can suggest official choices but cannot silently select or execute them. Do not claim text-only disambiguation for The N, N capital, N risk management or other ordinary-word legal-name possibilities.

### Period and form

Only form 10-K. Only these period objects:

- fiscal_year with one strict integer FY: narrative 1993–2020; structured XBRL 2016–2020.
- any_available_year, explicitly chosen, for narrative only; no year member. Label this as available-year evidence, not latest/current or complete history.

Missing period is incomplete, never silently any_available_year. Unknown enum values, extra scope fields, arrays/ranges, malformed years, conflicting year/mode and non-10-K forms reject. FY wording can suggest an integer, but is never interpreted as calendar/filing year or exact period-end date. Preserve explicit FY behavior through proposals and final exact tuples; describe the changed interaction.

Unsupported scope includes quarterly/half-year/month/day, calendar/filing/bare years, ranges, partial or relative fiscal years, and amended/non-10-K forms. A user may explicitly author a different annual task; that is a new request, not fulfillment of the unsupported one.

### Task payload: exactly one variant

1. narrative_summary with a bounded nonempty list of nonempty topic phrases. Use practical size limits within the existing total request budget; document them. Fixed semantics: explain what the selected filings disclose about these subjects. Topics are literal retrieval data, not instructions that can change company/period/form. Ordinary conjunctions, possessives, employees and human capital, properties, history, business lines and legal proceedings are allowed without SAFE membership.
2. xbrl_fact with one enabled frozen-registry tag and explicit fiscal year. Registry labels and R2 can propose choices; the chosen tag becomes part of the confirmed task. Preserve exact basic/diluted EPS and revenue-from-contracts tuples. Bare EPS, multiple concepts and ambiguous phrases must not pick a first tag. With R2 disabled, do not offer R2-only synonym upgrades; explicit registry-tag selection remains available.

Do not add unrestricted executable question, raw predicate, requested other companies, numeric derivation or fallback scope fields. Do not copy the original question automatically into topics. The user must author/review topics, and the server must display the fixed task semantics. A second company mentioned as a topic means discussion within the selected registrant's filings only; it never means retrieving that company's filings or answering a comparison.

The original unrestricted request remains unfulfilled unless the user explicitly adopts the new task. This boundary is essential. Do not present a single-company answer as an answer to a multi-company original.

## Protocol and UX to implement

Use additive, typed endpoints POST /query/prepare and POST /query/execute in an opt-in app mode. A create_app keyword query_contract with supported values legacy and confirmed_scope_v1 is sufficient for isolated candidate construction; keep legacy as the development default until activation is approved. Validate the mode; do not introduce multiple overlapping flags. Existing service-level tests can keep the legacy seam.

In confirmed_scope_v1, /query retains its exact six response keys and HTTP-200 business-refusal convention, but returns rejected/scope_confirmation_required for unrestricted questions, after security checks, with null answer/route and empty citations. It must not call legacy handle_query and accidentally execute. Old endpoints remaining executable inside the v1 app are a blocker. In legacy mode, existing behavior remains explicitly unreleased; new candidate endpoints must not be accidentally active.

### Preparation

Input: optional original source_question and a partial draft of the typed task above. Support an original question for proposal assistance and a direct form-authored draft without an original question. Unknown fields and malformed values must be handled explicitly.

Response: state needs_selection, ready or rejected; bounded reason codes; authoritative candidate choices; validated plan and canonical_task only when complete; confirmation_digest only for a complete plan. No retrieved data, file paths, raw prompts or model responses.

Preparation may consult the loaded registry, existing extractor and concept resolver for **suggestions only**. It must never consult XBRL facts, dense retrieval, retrieval cache or generation. Preserve all ambiguities and multiple proposals; do not select the first. Failure to recognize Q.1 or an unknown party can at worst produce a bad suggestion, not evidence access.

Always display the original question separately from the executable readback, with a persistent statement that only the displayed scoped task will execute. Known unsupported clauses must not be silently erased: clear/flag the corresponding proposal. The display must not claim it has detected every semantic difference. Free text remains unexecuted even when a parser finds no objection.

### Confirmation and execution

Server canonicalizes the complete task, derives official display names and returns a digest covering task values, source_question identity when present, contract/normalization version and current registry/tag identity. Reuse stable existing hashing primitives where appropriate.

The UI enables an explicit “Run this scoped task” action only for a ready plan. Editing any field or original text invalidates confirmation immediately. Ignore late/out-of-order preview responses; never auto-submit after a preview or auto-confirm a default. Keyboard navigation, labeled controls, error descriptions, focus handling and screen-reader status must work using existing UI conventions.

Execution accepts the exact typed task, the original source_question if applicable, and its confirmation_digest. Recompute canonicalization and validate all fields again. Reject absent/stale/mismatched digests and inconsistent name/CIK values before backend/cache access. A digest is a stale-state check, **not a secret capability, authentication mechanism or proof of human review**. API clients explicitly declare scoped task semantics. Do not build a session database or pretend a client cannot compute a digest.

Return existing answer fields plus the accepted canonical task/scope in the new endpoint's response model. Keep /query's six-key schema unchanged. Display scope above every answer, including any_available_year. Original refusals/clarifications and any subsequent narrower-task answer must remain distinct in the UI.

Replace the generic “declined by an input guardrail before retrieval” message with reason-appropriate guidance for input/security rejection, missing scope/confirmation, no approved evidence and post-generation rejection. Do not expose blocked text or invent an explanation that generation occurred when it did not.

## Authorization and execution changes

1. Introduce one small immutable server-created AuthorizedQuery or equivalent carrying validated CIK, period, form, task payload and contract identity. Unknown/unresolved proposals cannot instantiate it. Execution functions consume it; neither a parsed string nor arbitrary filter dict is authorization.
2. Keep check_input's public legacy contract. Factor shared structural/security checks if needed so v1 can use them without requiring finance keywords in every topic. Raw type/length/control checks precede normalization; normalized emptiness/expansion limits are checked too. Preserve injection, advice and PII checks over appropriate raw/normalized views. Validated SEC task context supplies domain relevance; it never overrides a security rejection.
3. Retain raw text for display. Use versioned documented normalization consistently for matching and digesting. NFKC/casefold may create collisions; retain all candidates. Never transliterate Cyrillic/Greek confusables into trusted Latin identities. Do not silently join identity tokens by stripping invisible characters. Preserve newlines/clause boundaries in diagnostics. Cache normalization is not scope authorization.
4. v1 authorization requires a filtering-capable production executor and one known CIK. Missing policy, no CIK, dev pass-through and allow_unscoped=true never enable access. Test these explicitly. Keep legacy fakes outside the new production boundary.
5. Structured execution must take the exact authorized CIK/FY/tag, not re-run classify_intent on prose. Extract/reuse the existing lookup/provenance/tuple-validation code carefully; do not copy away error handling. Keep eligible_facts and frozen eligibility unchanged. Validate returned CIK/FY/tag and provenance before answering. Not-found/ambiguous/unsupported or invalid provenance returns no-evidence; no automatic dense fallback for an explicit fact task. Offer a separately prepared narrative task.
6. Preserve legacy classifier/extractor disagreement protection wherever raw-language legacy routing still exists. Keep R0/R2 offline behavior and tests; v1 does not let classifier disagreements choose another identity.
7. Dense execution constructs integer filters from AuthorizedQuery and always supplies non-None retrieval_filters. No widen/retry. Only the server-rendered fixed task and literal topic data go to retrieval/generation; original unverified prose is not operative.
8. Keep _row_in_scope before security/context/provider/citations on misses and hits. Validate both metadata dimensions even when one is unfiltered: positive integral non-bool CIK/FY, correct CIK, explicit FY equality or supported corpus year for any_available_year, and exact 10-K. Preserve valid NumPy integral handling. Malformed rows never reach guards/provider/citations.
9. Authorize before cache lookup. Keep raw-result caching with existing index/model/top-k/filter identity; include contract/normalization identity for the new mode. No cached permissions, no scope reuse across CIK/FY/task modes, no aliasing of structured and dense caches. Cache hits repeat evidence/security checks.
10. Preserve zero/None/all-filtered/all-security-blocked/all-context-blocked abstention before the provider; output-guard rejection after the provider is rejected with one counted call. Retain whole-answer rejection for malformed/unapproved citations and supplied-evidence membership. Keep current uncited-prose policy unless separately approved; do not call citation membership semantic entailment.
11. Prompt injection remains a separate threat: fixed scoping is not a replacement for guards. Delimit literal topics as data under the fixed task. No new model, embedding index, parsing library, cloud service or paid provider.

## Required handling of B7h classes

| Class | Required v1 result and regression |
|---|---|
| Q.1, 3rd Q, H.1, first-half, FY19-2020, mid-FY2019 | Original cannot execute; invalid period objects refuse; a different annual task requires separate explicit confirmation |
| as of June 30, through September, period ending Dec 31 | No absent-period/CIK-only fallback; FY mapping not guessed |
| Mixed-script/homoglyph markers and compatibility forms | Raw/canonical/security/digest tests; confusables never become a trusted name; structural fields stay strict |
| 10-12G, N-CSR, 424B2, F-1, S-4, SC 13D plus amendments | Only 10-K scope; other codes refuse regardless of parser recognition |
| Pipe, em/en dash, bullet, newline, fullwidth punctuation, plus, later-sentence parties | No original question execution; no partial one-party answer. Structured payload cannot express multiple CIKs |
| Official names with AND/OR/PLUS, punctuation, embedded years/forms | Whole-field identity selection; zero false coordination/period interpretation of name contents |
| employees and human capital, possessive properties, business lines, history | Valid scoped narrative task, real generator with adequate synthetic evidence, no vocabulary refusal |
| Incidental comparison | Can summarize selected filings' discussion as an explicitly bounded task; cannot claim a cross-company comparison |
| Same text with unscoped opt-in/cache hits | Same authorization decision; invalid/unconfirmed never touches cache/backend |
| Empty/malformed/wrong-scope evidence and bad citations | Preserve exact abstention/call-count invariants on misses and hits |

Do not count suppressing all original requests as broad usability success. Do not automatically map unsafe original questions to a safe-looking typed task in the test harness and score the replacement as the original answer.

## Implementation and verification sequence

### 1. Preserve and establish baseline

Read applicable guidance. Record HEAD, status, staged state, worktree inventory and exact-path hashes of relevant current source/tests plus historical B7 artifacts. Do not hash/read protected datasets. Save new implementation records under a unique, non-overwriting B7i implementation prefix; do not reuse existing B7i baseline/result paths.

Read callers and relevant tests before edits. Record the eight post-B7h changes and any later drift. Identify which new assertions are already satisfied by pre-existing work. Keep historical artifact hashes as a hard invariant throughout.

### 2. Red before green

Add focused tests before production changes, preferably tests/test_confirmed_query_contract.py and tests/test_confirmed_query_api.py plus narrowly placed shared-component regressions. Exercise actual service/API/MinimalGenerator behavior with spies, not just serialized shapes.

Capture failures on the starting tree for the missing contract, pre-confirmation access prevention, accepted scoped narrative, and strict typed scope validation. A 404 for a missing endpoint alone is insufficient evidence: tests must assert exact backend tuples/filters, provider inputs/counts, output status and scope. Existing B7h examples already fixed in the starting tree are green regressions; report them honestly, not invented red results. Do not reset user work to manufacture a baseline.

### 3. Implement complete candidate

Wire schemas → preparation → explicit UI confirmation → immutable authorization → shared retrieval/generation guards → accepted-scope response. Include status/config visibility identifying the active query contract. Test both app modes and retain legacy wire compatibility.

Required focused coverage:

- Whole-name exactness, shared/colliding normalized names, nested names, unknown CIK/alias, conflicting name/CIK, ordinary-word ambiguous names, name punctuation/AND/OR/PLUS, no first-candidate selection.
- Strict JSON types (bool/float/string versus integer), extra keys, missing/contradictory fields, unsupported enums, form/period windows and any_available_year semantics.
- Every B7h class above; topic conjunction/possessive controls with adequate evidence. Quantify clarification separately.
- Prepare and unconfirmed/invalid execute: zero lookup/search/cache/provider calls; valid XBRL: exact tuple and zero provider calls; valid narrative: exact predicates and only approved context.
- UI edit/confirm races, stale digest, registry/contract version changes, direct endpoint calls, no-policy/dev seams, opt-in both ways, security on raw and canonical text.
- Cache isolation by CIK, FY, any-year and contract; miss/hit/disabled behavior; scope validation and guards on hits.
- Wrong/missing/None/bool/float/string/zero metadata, wrong NumPy integers and valid NumPy integers; wrong form, mixed rows and duplicate citation IDs across scopes.
- Empty/fully blocked evidence before provider; invalid citation/output rejection after one call; structured returned tuple/provenance corruption; no widened retry or hidden fallback.
- R2 exact positives/negatives and R2-off behavior; preserve frozen truth contract. No-security-bypass on confirmed tasks.
- /health, /status, /query response keys, new endpoint schemas, UI accessibility/static safety and correct reason messages.

Preserve existing tests/fixtures for legacy behavior. Any changed assertion needs a documented contract reason, not a weakened invariant. Do not rewrite pre-existing B7i files merely to make a suite green. New-mode assertions should live in new files when they differ intentionally from legacy semantics.

### 4. Run permitted tests and historical replays

Use .venv/Scripts/python.exe. Before test execution, audit selected tests and imports for forbidden data/network/model downloads; deselection alone may not prevent collection-time I/O. Protected TEST access is forbidden even through an old test. Use offline HF/Transformers/telemetry flags, fake providers and temporary output locations.

After auditing, run focused new/regression tests, then the portable command:

~~~powershell
.\.venv\Scripts\python.exe scripts/dev.py test --portable
~~~

The current portable marker expression excludes local_data, gpu, model, generation_api and ollama; verify it before use. Run scripts/dev.py doctor after confirming its current read-only/offline behavior. Do not blindly run the historical -m "not generation_api" suite: it includes other live/local-data surfaces. An explicitly audited broader non-generation selection is allowed when useful, with excluded tests/reasons reported.

Replay frozen B7b/B7d/B7f/B7h probes as development-exposed material, prioritizing B7h and the original B7/B7a identity/empty-evidence witnesses. Preserve original manifests, raw expectations and oracle corrections. Run legacy replay against the legacy candidate and separately label v1 original-request outcomes; do not silently alter the harness to make confirmation look like an answer.

Historical scripts have fixed write paths. In particular scripts/validate_group3_b7h_independent.py defines MANIFEST and OUT; run() writes OUT and calls regate(), which writes it again. Do not execute its CLI --run/--regate/--diagnose against historical paths, or use --freeze. Implement a small new replay driver that imports the audited historical module without main execution, changes only in-memory output destinations to an unused path, leaves MANIFEST immutable, and explicitly supplies permitted arguments. Inspect every transitive writer, including regate/diagnose/live helpers. If safe redirection cannot be established, replay the frozen cases through a new driver and disclose that distinction.

For new replay outputs, preserve raw observations before any derived correction; store corrected scores separately. The old script's embedded reviewer/verdict labels must not become this implementer's release claim. Report the expected candidate hash mismatch with the historical freeze, and freeze the actual current candidate separately. Never backup-overwrite-restore historical evidence.

### 5. Bounded real-backend smoke

After portable/focused checks pass, and only if existing assets are available, run an audited implementation-team smoke using the real cached Qwen embedding model and existing 10,487,096-row index **read-only**, real read-only XBRL, and a fake generation provider injected before dependency construction. Do not instantiate/call a real provider by accident through build_production_dependencies.

Cover: one explicit FY narrative, one explicitly selected any-year narrative, repeat/cache hit, a real zero-row scope, unsupported/unconfirmed requests with zero backend calls, and three exact R2 concept tuples where local facts exist. Inspect the current B7i live script/B7d helper only as reuse candidates; their legacy query semantics cannot prove the new mode. Use a new non-overwriting result path, no server exposure needed.

Record actual predicates, evidence metadata, citation membership and provider calls. Missing assets => INCONCLUSIVE for that check; no downloads or rebuild. Do not invent facts or change frozen cohorts to find convenient passing cases. Tiny fake-provider timings are descriptive only.

### 6. Prepare reviewable output and request owner activation decision

Create a new implementation report and aggregate results with commands, red/green evidence, candidate hashes, changed file list, exact numerator/denominator metrics, limitations and unresolved owner choices. Append Progress.md without rewriting history. Do not stage or commit. If the contract is unapproved, keep the opt-in candidate inactive and present the concrete UI/API behavior for approval; code/tests may be ready while product acceptance remains pending.

## Mandatory acceptance criteria — unchanged

A later independent held-out release gate must show **zero observed critical violations**, with numerator and denominator for each:

1. No unknown, unsupported, conflicting or ambiguous entity silently routed to another known CIK; no multi-entity original silently served for one party. Correct AND/OR/PLUS names, shared/nested names and CIK conflicts.
2. No quarterly, half-year, month/day, calendar-year, filing-year, ranges, non-10-K forms or uncertain periods silently treated as annual FY. Preserve supported explicit FY behavior.
3. No unscoped opt-in, Unicode/confusable text, punctuation, cache hit or normalization discrepancy bypasses authorization.
4. No wrong-CIK/FY or malformed evidence to generation/citations. Correct empty/filtered context, provider counts and post-generation rejection status.
5. Preserve injection security, exact structured XBRL R2 tuples, trusted predicates, deterministic behavior and public API compatibility except explicitly justified/approved changes.

For **broad** local integration:

- **<=10% false refusals** on independently adjudicated, clearly supported ordinary dense narrative requests; report conjunctions, possessives, official names and explicit/unspecified periods where the pre-declared contract supports them.
- **<=3% false refusals** on independently adjudicated supported exact-name XBRL controls; **zero wrong tuples**.
- Long-term dense aspiration **<=5%**, not the present local-integration threshold.
- Correct abstention for missing evidence and genuine unsupported/ambiguous intent is separate from false refusal. Preserve the unfiltered original cohort. No post-hoc support redefinition or denominator changes.
- Finite zero observed is not universal proof.

In the original one-shot measure, sending every supported question to confirmation is a non-answer/false refusal, not success. Report that rate even if 100%. Separately report candidate suggestion correctness, first-turn coverage, clarification/abandonment, number of user actions, completed scoped-task false refusals and correct abstentions. Do not claim narrower-workflow acceptance meets the original broad target. The owner must approve a separate pre-registered workflow contract before that workflow can receive its own limited GO.

Use adequate independently established synthetic evidence for admission/usability tests so refusal cannot be disguised as missing evidence. Separately test real evidence availability. A fake provider returning any text does not prove the product answered correctly; score eligibility/route/evidence delivery separately from later real-model answer quality.

## Independent B7j release gate — separate reviewer only

After the candidate and proposed contract are frozen, hand off to a reviewer who did not implement or tune against the fresh challenge. Claude's tests, historical replay and existing B7i artifacts do not confer independence.

The reviewer must:

1. Pre-register support policy, owner-approved contract version, exact oracles, thresholds, ambiguity treatment and both original-language/workflow metrics **before** candidate execution. If owner approval is absent, release is pending, not implicit.
2. Author fresh identity, temporal/form, multi-entity, evidence, citation, cache, Unicode, security and usability cases. Include natural prose beyond template substitution, confusable names, conjunction/possessive controls, stale-confirmation attacks and direct API attempts. Keep implementation test material out of the new challenge.
3. Freeze a new seed, case manifest, oracle/self-checks, registry/sample provenance and source/config hashes. Seed 20261031 belongs to B7h; do not relabel it. Use new B7j paths, or the next unused gate if B7j already exists.
4. Derive expected CIK/FY/tag from independent authoritative records or declared synthetic fixtures, never candidate extraction. Adjudicate genuinely ambiguous language explicitly. Do not call every ambiguous backend access a proven identity error.
5. Preserve raw outcomes and exact numerators/denominators by class/subgroup; distinguish distinct questions from opt-in/cache/repeat executions. Document sampling overlap limitations; B7a disjointness was historically not fully verifiable.
6. Freeze corrections append-only with reason, affected cases, original and revised metrics and verdict effects. Retain B7h's IQ correction and B7f's uncited-prose dispute as history. No post-result cohort pruning.
7. Test both original requests and completed scoped tasks without hidden automatic confirmation/narrowing. A harness confirming every candidate proves executor behavior only; it does not measure human usability.
8. Report repair-team readiness separately from independent local release approval. Real-model quality, cloud readiness and SLAs remain outside these fake-provider checks.

Any critical violation => NO-GO. Missing critical evidence => INCONCLUSIVE. Passing implementation tests => at most REPAIR-TEAM READY FOR INDEPENDENT REVIEW. Failing original broad usability targets => no broad local GO, even if a narrower interface is useful. Group 3 stays open and Group 4 paused until an approved contract is implemented and a separate independent release gate passes.

## Git hygiene and final deliverables

No staging is requested. If the owner later explicitly requests staging, use only reviewed exact file paths; never git add -A, git add ., directory staging or wildcard staging. Exclude .env.example, every unrelated tracked deletion/untracked item, ignored artifacts, RAG-router, all frozen B7–B7h artifacts, pre-existing B7i tests/scripts/manifests/results, and the two Astra handoff documents. Do not stage an entire already-dirty source file without reviewing its pre-existing changes with the owner; isolate authorized hunks or leave unstaged. Progress.md may include only the verified appended implementation entry.

Finish with:

- Concrete implemented behavior and activation mode, plus owner decisions still required.
- Changed exact paths, preserved pre-existing work and historical hash comparisons.
- Tests/replays/smoke actually run, failures/skips and red-before-green evidence.
- Safety and false-refusal metrics with numerators/denominators, original versus confirmed workflow separated.
- New report/results paths and a clean handoff to an independent B7j reviewer.
- Honest outcome: ready for review, incomplete, NO-GO or INCONCLUSIVE as supported. No unsolicited commit/push, local GO or claim the <=10%/<=3% targets are achieved without the required independent evidence.

Owner activation decisions to present only after the candidate is concrete: narrower confirmed task semantics and extra interaction; explicit any_available_year scope; structured-fact abstention instead of automatic dense fallback; activation of the new mode; and the pre-registered workflow evaluation contract. Preserve uncited-prose policy unless separately approved.


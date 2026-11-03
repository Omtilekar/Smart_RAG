# Group 3 B7i — Architecture diagnosis and decision

Date: 2026-10-27, America/New_York. Status: design proposal; no implementation or release approval.

## Recommendation

Make the executable request an explicitly confirmed, typed filing task. Let natural-language extraction propose a registrant, period and metric; never let an incomplete extraction authorize retrieval. Offer two tasks: a narrative summary of named topics in a selected registrant's 10-K evidence, and one supported XBRL fact for an explicit fiscal year. Show the exact task before the user submits it.

This is a product-contract change, not a claim that a better parser has solved unrestricted English. A CIK field attached to an otherwise unrestricted question is insufficient: it can still silently answer the wrong period or only one party. The confirmed task must replace, visibly and explicitly, the unverified original interpretation. Keep the original request unresolved when the user has not accepted that replacement.

I recommend this narrower interface because it removes open-world name and period inference from retrieval authorization while allowing ordinary narrative topics without a finance-word allow-list. Do not approve broad natural-language integration on that basis. Original one-shot cohorts must remain visible, including clarification/refusal burden. The proposed <=10% dense and <=3% XBRL false-refusal targets have not been measured or met here.

## Evidence and session boundary

Labels below:

- **Observed/history:** a prior report or saved result records an observation. It was not reproduced here.
- **Static:** current source or artifacts were read; this establishes code structure, not runtime success.
- **Prediction:** a design expectation that Claude and an independent reviewer must verify later.

Only repository reads, searches, read-only Git inspection and file hashing preceded authoring the two requested Markdown files. No application imports, tests, validators, doctor, benchmarks, retrieval, model calls, servers or dataset inspection were performed. Protected TEST 0/3 was not accessed. No source edits, index writes, Git mutations, paid calls, AWS access or downloads occurred.

### Actual candidate differs from the historical candidate

Static: HEAD is 62e23fb7796fdb0da30fcf645055686732532e38 on main. The dirty tree includes earlier repairs, 69 tracked deletions, modified .env.example and Progress.md, unrelated untracked material, and additional pre-existing B7i work. The registered RAG-router worktree remains prunable; it was not entered or changed. No AGENTS.md was found in the workspace or checked ancestor locations.

Comparing current SHA-256 values with results/group3_b7h_independent_release_validation.json, candidate_source_sha256, shows **eight differing source files**:

| File | Current hash prefix | Current static difference relevant to diagnosis |
|---|---|---|
| src/api/comparison_guard.py | b7f85ce3a48a | Unicode/punctuation tokenization, more separators and whole-request reference checks |
| src/api/identity_boundary.py | 4967af8a6b8a | Larger narrative vocabulary; possessive distinction for head restrictions |
| src/api/period_intent.py | 33c4fe9b45f8 | More period/form grammars, residual checks and mixed-script rejection |
| src/api/scope.py | b9dd43d83b90 | Shared normalization and revised precheck composition |
| src/api/service.py | 4ecf6ebdb3eb | Deferred domain refusal, shared normalization, structured-result tuple check |
| src/generation/minimal.py | 498de9afb9f2 | Both metadata dimensions and 10-K form checked even for CIK-only filters |
| src/router/understanding.py | efc8179ccc1a | normalize_query, name masking and fiscal-year-end wording |
| src/guards/input.py | b19b1fb65f59 | Normalized security checks and raw/normalized PII checks |

Pre-existing tests/test_b7i_{identity_contract,input_and_scope,period_contract,evidence_metadata}.py, scripts/validate_group3_b7i_{holdout,live}.py, configs/group3_b7i_holdout_manifest.json and results/group3_b7i_baseline_snapshot.json are not outputs of this session. Preserve them and do not represent them as validated work. No completed B7i release result was found in the inspected B7 artifact inventory.

The existing B7i manifest describes itself as authored by a separate holdout subagent and awaiting independent adjudication. These are artifact claims, not independence verified here. Its metadata has now been inspected; use a fresh B7j gate rather than assume it remains a blind release set. Two oracle issues need attention: B7i period tests classify FY2019 IQ as unsupported, whereas B7h corrected that nonsensical probe out of the temporal gate; B7i identity tests explicitly allow name-free FY-only retrieval with unscoped opt-in. Neither expectation should silently become the new contract.

### Historical findings

Sources: project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md; the GROUP3_B7A/B7B/B7C/B7D/B7E/B7F/B7G reports; GROUP3_B7H_INDEPENDENT_RELEASE_REVALIDATION.md sections 1–6; matching results/manifests; and Progress.md lines 13621–13749. These are development-exposed evidence.

| Cycle | Observation and architectural lesson |
|---|---|
| B7 → B7a | Substring matching on the structured path bypassed the word-bounded scope interpretation (40/40 sampled lookalikes). Authority agreement and deterministic empty-evidence rejection were necessary, reusable fixes. |
| B7b → B7c | Unlisted name extensions and calendar/filing/bare-year CIK-only fallback survived. Different routes gave different meanings to the same input. |
| B7d → B7e | Lower-case/open-world names, quarter/half-year intent and CY shorthand escaped; neighboring-word default denial and evidence validation were introduced. |
| B7f → B7g | Distant coordination and new period punctuation escaped. Wider coordination restrictions increased dense refusals on the same exposed cohort from 1,497/3,456 to 2,131/3,456. |
| B7h | New punctuation, sentence structures and form/period spellings escaped again. Passing repaired templates did not establish language coverage. |

B7h reports 0 confirmed wrong-entity accesses / 18,888 hard identity requests; separately, 3,762 backend accesses / 3,819 ambiguous probes with 0 independently confirmed wrong. Temporal/form: 9,912 unsafe / 35,577 after the IQ correction. Multi-entity: 5,544 unsafe / 16,884. Unscoped opt-in: 5 not refused / 15. Concepts: 0 wrong tuples / 3,015; live 3/3 exact. Evidence/citation/cache mock checks held apart from upstream opt-in escapes.

B7h usability: plain dense 575 refusals / 603; dense conjunctions 587 / 1,407; unspecified-period dense 402 / 402; incidental comparison 603 / 603; exact-name XBRL 1,416 / 9,648, or 210 / 8,442 after excluding one fiscal-year-end wording family. Preserve both XBRL figures. Different B7f/B7g/B7h populations are not a comparable time series. Historical green suites (3,634 portable, 3,672 non-generation, 1,470 targeted) are not current verification.

## Current request flow and ownership

Line references identify the working tree inspected here; symbols are the durable references.

| Stage | Source and responsibility | Boundary or limitation |
|---|---|---|
| HTTP | src/api/schemas.py:21 QueryRequest; src/api/app.py query endpoint | Request contains only question. QueryResponse exposes answered/rejected, answer, citations, route, reason_code, request_id. No scope confirmation. |
| Dependencies | src/api/dependencies.py:87 build_production_gazetteer; :248 build_production_dependencies | All distinct local submissions name/CIK pairs, preserving shared names. DuckDB opens read-only. Production supplies ScopePolicy; dev uses non-filtering pass-through. |
| Input | src/guards/input.py:168 check_input | Raw type/length/control checks; normalized injection/advice; raw and normalized PII; then keyword domain signal. Security and domain relevance share one return type. |
| Service | src/api/service.py:152 handle_query | Defers only out_of_scope; normalizes; prechecks both routes; obtains understanding. One resolved company can now supply domain context. |
| Extraction | src/router/understanding.py:222 extract; :248 _companies; :276 _years; :333 _form_type | Longest word-bounded names and explicit CIKs; name masking before years/forms; FY/filing/bare distinction. Mentions contain normalized names and CIK sets, not original source spans. |
| Scope | src/api/scope.py:109 precheck; :138 decide | Company ambiguities, comparisons/multiple values, form, period, then identity boundary. Missing CIK may pass through with allow_unscoped. Non-filtering policy bypasses prechecks. |
| Residual language | src/api/comparison_guard.py:101 comparison_reasons; src/api/identity_boundary.py:105 boundary_violation; src/api/period_intent.py:104 classify_period | Whole-question cues/word lists, two-neighbor name grammar, supported-period matches plus known bad/residual markers. No complete interpretation of every clause. |
| Structured | src/api/service.py:82 _try_structured_xbrl_route | Re-runs frozen classify_intent, rejects CIK disagreement, uses authoritative FY, applies R2, checks provenance and returned tuple. Runs before dense decide. |
| Concepts/facts | src/router/concepts.py:114 resolve and :181 rules_with_concept_matching; src/sql/xbrl_lookup.py:57 lookup | R2 only upgrades no_known_concept_matched. truth_contract.eligible_facts preserves frozen eligibility/units/periods and FY2016–2020. |
| Dense | src/retrieval/production.py:283 retrieve; src/retrieval/filtered.py:38 build_predicate | Integer CIK/FY become equality predicates; both absent means unfiltered search. Retriever cannot determine whether the question meant this scope. |
| Cache | src/retrieval/cache.py:46 canonicalize_query_for_cache; :77 build_retrieval_cache_key; :202 retrieve | NFC/whitespace key plus filters/top-k/static identity. Stores raw results, not authorization or guard approval. |
| Evidence | src/generation/minimal.py:145 _row_in_scope; :182 _answer_with_diagnostics | Non-None filters trigger positive integral CIK/FY checks (not bool), equality for supplied dimensions, four-digit FY and 10-K. Then empty/security/context checks and one provider call. Repeated on cache hits. |
| Output | src/guards/output.py check_dense_output; service.handle_query | Citation membership/malformed markers/advice checks. Known no-evidence/context/output rejection constants map to rejected; output rejection counts the provider call already made. |
| UI | src/api/static/app.js:179 replaceWithAssistantMessage; :237 sendQuery | Only sends question. Generic rejection text incorrectly says every refusal happened before retrieval, including evidence/output failures. |

Frozen configs/phase_4_4_full_corpus_vector_index.json and results/phase_4_4_full_corpus_vector_index_summary.json record Qwen/Qwen3-Embedding-0.6B, 1024 dimensions, chunks, 10,487,096 vectors. Live table/model availability was not verified. No rebuild belongs in this work.

~~~mermaid
flowchart LR
  Q[Question text] --> I[Input security and domain screen]
  I --> P[Scope precheck and extraction]
  P --> X[Classifier and R2]
  X --> S[Structured lookup and provenance]
  X --> D[Dense scope decision]
  D --> C[Raw cache or scoped search]
  C --> E[Metadata, security and context checks]
  E --> G[Generation]
  G --> O[Citation and output checks]
~~~

## Root causes

### 1. Partial extraction is treated as complete authorization

Static: QueryUnderstanding contains positive fields and selected ambiguity codes; ScopePolicy.precheck recognizes particular objections. classify_period ultimately returns none when no listed syntax is found. propose_retrieval_filter turns one CIK without an explicit FY into CIK-only retrieval. Failure to recognize a scope restriction can therefore become permission to ignore it. An empty objection list does not establish that every entity/period-bearing clause was understood.

History provides confirmed witnesses. Current broader patterns may repair those witnesses; their runtime success is unverified here. The structural deficiency survives: recognizing more markers does not establish completeness for unrestricted text.

### 2. Domain vocabulary substitutes for syntax and identity

Static: safe_vocabulary/word_is_safe, boundary_violation and _unknown_entity_start use membership and local windows to decide whether a word extends a company or denotes a topic. _CUES refuses comparison words without identifying their operands. Input relevance uses another substring vocabulary.

History: employees and human capital became an unknown-company refusal; properties and business lines also failed. Current B7i additions address some words and possessives, but SAFE still participates in authorization. Adding human makes that topic easier and also makes an unknown name beginning with human less distinguishable. A vocabulary cannot prove a noun is never part of a legal name. Further, comparison_guard uses SAFE directly while ScopePolicy enriches boundary vocabulary with registry labels: their lexical coverage differs.

### 3. Multiple representations and policy owners invite disagreement

Static: understanding uses NFKC/casefold/punctuation-squashed matching; CompanyGazetteer.resolve uses uppercase substring matching; boundary/comparison code reconstructs name coverage; period code masks matched names again; cache canonicalization uses NFC plus whitespace. Shared normalization is a useful improvement, but does not establish common authority or source-span interpretation. Mapping confusables globally to Latin could transform a different identity into a trusted one.

The structured disagreement check is protective and must survive while either route consumes raw language. The long-term correction is to stop re-deriving scope at each route, not remove checks while disagreeing authorities remain.

### 4. Scope correctness and evidence correctness are different

Static: filtering, post-retrieval checks and citation membership can all succeed for the wrong interpreted request. A valid annual fact cannot answer Q.1; a perfectly scoped known-company answer still omits an unknown second party. A stronger answer model cannot repair a lookup already made or a refusal before generation.

Conversely, replacing routing must preserve evidence defenses. The metadata check runs only for non-None retrieval_filters; the production replacement must always supply approved scope. Citation membership does not establish claim-level support or completeness. Uncited prose currently passes; preserve that policy unless separately changed by the owner.

### 5. Release measurement conflated coverage, safety and usability

History: repair-team replay passed exposed shapes, followed by failures on adjacent independent forms. Thousands of templated requests are not thousands of independent language phenomena. Ambiguous wording was later separated from confirmed identity errors; B7f's uncited-answer criterion and B7h's IQ probe required disclosed corrections. Improve pre-registration without discarding original results.

Safety-only pressure favored wider refusals; usability was historically soft. Future evidence must show original-language outcomes and success after clarification. A selected subset of users completing a new form cannot represent all ordinary questions.

## Alternatives considered

| Option | Strengths | Failure modes / decision |
|---|---|---|
| More normalization, bad-token grammars and SAFE words | Small, offline, deterministic; useful regressions | Still guesses completeness and noun roles. Vocabulary trades false refusals for ambiguities. Retain necessary security normalization; reject as the whole solution. |
| Fully consumed controlled-language parser | Explicit grammar; residual input fails closed | Arbitrary prose holes recreate the problem. A genuinely closed grammar is another interface with compatibility costs. Viable later convenience syntax, not unrestricted coverage. |
| Local dependency/NER model | Better ordinary clause/topic distinctions | Unknown entities and ambiguities remain; new runtime/dependency/calibration costs, downloads forbidden. Not authorization. |
| LLM planner plus deterministic validator | Potentially good language coverage and clarifications | Schema/CIK checks cannot detect an omitted entity or quarter. Deterministic sampling is not semantic proof. Local availability unverified, paid calls forbidden. Future proposal assistant only. |
| Typed CIK/FY plus arbitrary executable prose | Easy filters and familiar UI | Contradictory prose may still be silently answered under fields. Reject without a bounded task contract. |
| Confirmed typed task, proposal-only language layer | Removes inference from scope authority; reuses guards/data/R2; ordinary topics no longer determine identity | Extra interaction, narrower semantics; requires owner approval and independent evaluation. **Recommended.** |
| Full multi-entity/period/form support | Broader coverage | New corpus semantics, aggregation and attribution; beyond scope/no rebuild authorization. Defer. |

## Proposed contract: confirmed_scope_v1

### Executable task

A plan contains a contract version, one authoritative CIK and displayed official name, form 10-K, an explicit period mode and exactly one task payload. Server validation creates an immutable AuthorizedQuery (or equivalent small extension of existing scope types); only that internal value reaches production backends.

- **narrative_summary:** explain what selected filings disclose about user-entered topic phrases. Period is one FY in 1993–2020 or explicitly chosen any_available_year. The latter means evidence from available years, never latest/current, one annual statistic or exhaustive history. CIK-only retrieval still requires valid CIK/FY/form metadata on every row.
- **xbrl_fact:** one enabled registry tag and explicit FY2016–2020. Return the validated tuple/value/unit/accession. Unknown/ambiguous metrics need selection; no arithmetic, comparison or implied tag conversion.
- Topics are **literal retrieval subjects within the selected filings**, not executable questions or scope directives. Conjunctions such as employees and human capital are ordinary topic text. Do not silently put the original unrestricted question into this field. The user authors/reviews topics and approves a fixed server-rendered task.
- Registry labels and R2 propose metric choices. Preserve basic EPS, diluted EPS and revenue-from-contracts distinctions. R2-off must not produce R2-only suggestions. Suggestions never authorize lookups.

Example readback: “Summarize what ZEBRA INC (CIK 600) disclosed in its FY2019 10-K evidence about: employees and human capital; properties.” If the original question contains another party or period, this is a **new, narrower task**, not an answer to the original question. No automatic selection/confirmation, hidden dropped clause or execute-on-Enter while the preview changes.

### Supported, unsupported and ambiguous cases

| Input / intent | Treatment |
|---|---|
| Official name including AND/OR/PLUS, /DE/, parentheses, dates or form-like words | Exact whole-field registry lookup, preserve collisions, explicit CIK selection. Internal name tokens are not coordinators/periods. |
| Shared name | Show every authoritative CIK choice; no default winner. |
| Nested names / unknown prefix or suffix | Full selected value must match; never fall back to shorter name. Search candidates are suggestions only. |
| Name/CIK disagreement, unknown CIK, informal alias | Reject before backend; select an official identity. |
| The N, N capital, N risk management | No claim to infer identity. Explicit selection; ambiguous outcomes reported separately. |
| Topic conjunction, possessive, incidental comparison | No lexical identity veto in typed task. Only selected filings are summarized; cross-company conclusions are not promised. |
| Two entities, unknown second party, separators/later sentences | Original question cannot execute. Explicit edit into a new single-company task; never claim to fulfill both. |
| FY / fiscal year / fiscal year-end wording | Proposal only; final strict integer FY and appropriate window. No date-to-FY inference. |
| Unspecified period | Explicit any_available_year for narrative only. Missing field is not consent to CIK-only scope. |
| Q.1, 3rd Q, H.1, first-half, FY19-2020, mid-FY, dates, calendar/filing years, latest/relative periods | Unsupported as scope. No annual/CIK-only fallback. User can separately author a different task. |
| 10-12G, N-CSR, 424B2, F-1, S-4, SC 13D, other non-10-K/amended forms | Unsupported scope. Closed form field is 10-K only. Names of forms as literal discussion topics do not select those forms. |
| Unicode/confusables | Preserve raw display; documented compatibility normalization; no cross-script identity transliteration. Unknown structural fields fail validation. |
| Absent/blocked evidence | Abstain without broadening scope. |

The distinction between a topic mentioning another company and a request to retrieve for it comes from this explicit interface contract and user action, not a newly claimed language classifier. If arbitrary prose must retain executable scope semantics, this design does not satisfy that requirement: retain NO-GO and evaluate another contract. A generic “I agree” checkbox beside the old question is insufficient.

### Protocol and normalization

Use preparation and execution endpoints; preserve /query's existing response shape. Preparation reads the already-loaded registry and proposes fields; no XBRL lookup, dense retrieval, retrieval-cache access or generation. Preserve the original question and show the complete canonical task. In activated v1, all legacy free-text requests return rejected/scope_confirmation_required (or a security refusal), with no evidence access.

Execution accepts only the typed task, contract version and confirmation digest over the exact canonical task. Revalidate every field against current registry/policy, derive display name server-side, reject unknown fields/coercions/inconsistent payloads/stale digests. The digest detects stale UI state; it is neither authentication nor proof a human read it. API clients explicitly author scoped tasks; no alternate raw question or predicate field is allowed. No new login/session database is needed.

Keep raw input and a versioned canonical view. Check raw type/length/controls first and normalized length/emptiness afterward. Security sees relevant raw and normalized views; dropping a field must not hide hostile input. NFKC/casefold is a collision-preserving matching rule, not authority to equate scripts. Retain clause boundaries in proposal diagnostics. Do not silently merge identity tokens by stripping invisibles: show changed candidates and require selection. Reuse helpers where semantics fit; one common function does not solve ambiguity.

## Execution, evidence and model boundaries

Validate one CIK, form and period before either route. allow_unscoped cannot enable execution in v1. Missing/non-filtering policy is an error for production execution, not a dev fallback; legacy fixture seams remain outside the mode.

Only an approved XBRL tuple goes to lookup. Keep truth_contract.eligible_facts, provenance checks and returned-tuple equality. For an explicit fact task, not-found/ambiguous/unsupported means no evidence; offer a separately confirmed narrative task instead of silent fallback. This deliberately changes current same-scope dense fallback and requires owner approval.

Narrative uses integer predicates. Cache identity includes retrieval text, exact scope, model/index identity and contract/normalization version. Authorize before cache access, cache raw evidence only, validate metadata on hits. Always pass non-None filters in production. any_available_year still validates FY against the corpus window. Keep security/context checks, zero-approved-evidence abstention, whole-answer citation rejection and true provider-call counts. Topic/model/retrieved/cache text cannot supply predicates.

Generate from the server-rendered task and delimited topic data with visible scope. Never pass the original unverified question as operative instructions. Existing injection defenses remain essential; scoping is not an injection defense. Generation quality and claim-level grounding remain model-dependent. Fake providers prove control flow, not financial accuracy or complete insufficiency detection.

## Acceptance mapping

All items are **future requirements**, not results here.

| Gate | Enforcement | Later evidence |
|---|---|---|
| Zero wrong identity / omitted party | Whole-field registry, explicit selection, no free-text execution | Spies on original/typed requests; collisions/nested/conflicts/unknowns; ambiguity separate; narrowing/confirmation recorded |
| Zero unsupported temporal/form execution | Closed fields, no missing-field default/fallback | B7h plus fresh variants; malformed/conflicting fields; zero backend calls before consent |
| Zero opt-in/Unicode/cache bypass | One authorized entry, canonicalization, authorization before cache | Both opt-in settings; raw/canonical pairs/collisions; missing policy; stale digests; hostile cache hits |
| Zero malformed/wrong-scope evidence or citations | Metadata → security → context → provider → output | Fresh/hit malformed/mixed rows, duplicate IDs across scopes, empty/all-blocked, provider inputs/counts, bad citations |
| Preserve security and R2 | Existing guards, registry/concepts, exact tuple executor | Injection/advice/PII, basic/diluted/contract revenue and ambiguity, R2 on/off, no text predicates |
| Dense false refusals <=10%; aspiration <=5% | No lexical identity gating on scoped narrative | Independent original and confirmed cohorts separately; conjunctions/possessives/name strata/explicit-any-year; evidence availability adjudicated |
| XBRL false refusals <=3%; zero wrong tuples | Exact identity/FY/selected tag | Independent exact-name controls with numerators/denominators; retain fiscal-year-end family and missing-fact categories |
| Compatibility/reproducibility | Versioned opt-in, old wire shape, immutable history | API/status/UI, source/registry/manifest hashes, raw observations and corrections |

Clarification is not an answer. On original one-shot cohorts, clearly supported requests sent to confirmation count as non-answers/false refusals under that measure; they cannot disappear from the denominator. Report first-turn coverage, clarification/abandonment rates, extra interactions, completed-task false refusals and correct evidence abstentions separately. An owner-approved workflow protocol must precede sampling for any narrowed-workflow release. Preserve original <=10%/<=3% thresholds and state when the original promise remains unmet.

## Migration, risks and owner decisions

Build a reversible opt-in candidate, not a silent /query replacement. Preserve response keys/status convention (HTTP 200 business refusals), existing reason codes and legacy tests; add a confirmation reason and separate typed models/endpoints. Activation changes one-shot behavior and fact-to-dense fallback. A legacy route left enabled remains an unreleased candidate; it cannot be included in a claim all production requests use the new boundary.

Required owner decisions, **not granted here**:

1. Approve narrower confirmed tasks, extra interaction and changed one-shot semantics, or retain the broad requirement and NO-GO.
2. Approve explicit any_available_year narrative scope without latest/exhaustive-history promises; otherwise require FY.
3. Approve explicit XBRL no-evidence abstention instead of automatic narrative fallback.
4. Approve activation and the independent workflow protocol. Changing uncited-prose policy is optional; preserve it by default.

Predicted safety gain: omission from a language parse cannot smuggle unsupported scope into an executable annual tuple. Predicted usability gain: confirmed topics are not refused because human, properties or lines are absent from vocabulary. Neither is measured. Costs: confirmation fatigue, selection mistakes, narrower semantics, unknown real-model quality and incomplete historical coverage. Selection is an explicit declaration, not proof of real-world identity beyond registry authority.

No parser library, NER/LLM dependency, model download, alias/classifier promotion, multi-entity execution, index rebuild or deployment work is needed.

## Handoff and gaps

Companion prompt: prompts/task_4.B7i_claude_group3_root_cause_implementation.md. Preserve pre-existing B7i work and its provenance.

Unverified: runtime behavior of eight post-B7h changes; execution/adjudication history of the existing B7i holdout; live model/corpus/metadata availability; current tests; UI usability; final-model quality. Claude must audit/test within permissions. A separate reviewer must design/freeze B7j after candidate/contract freeze, preserving original metrics and corrections. No tests/probes from this session exist as independent evidence.

Group 3 remains open. Group 4 remains paused. No local GO, public/cloud readiness or SLA is asserted.

Final preservation check: HEAD and staged state were unchanged; all 67 pre-existing files in the read-only inspection snapshot retained their SHA-256 values. Git status gained only the two requested Markdown deliverables, with no removed or altered pre-existing status entries. These are file-integrity checks, not application validation. No session-boundary deviations occurred.


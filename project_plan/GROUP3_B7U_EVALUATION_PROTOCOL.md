# B7u proposed evaluation and annotation protocol

Status: design, not an executed benchmark. Freeze this protocol and owner-approved product decisions before scoring a new candidate. Existing DEV and B7a–B7t artifacts are exposed regression material. Protected TEST remains **0/3**; neither this protocol nor a future task prompt authorizes opening it.

## 1. Experimental question and units

Primary question: can a user complete an intended **supported filing task**, with the correct registrant, fiscal period, form, concept/topics and evidence, through the approved interaction, without unauthorized backend work?

Compare these fixed baselines:

1. Current opt-in confirmed contract/UI, pinned by working-tree hashes. Do not confuse it with HEAD or default legacy mode.
2. A: explicit task workbench without prose prefill. Include exact-name/CIK manual entry as a low-complexity baseline.
3. B/C only after approval: proposal aids feeding A's same validator/executor. Include an ablation with no model and one with no alias expansion. Use the same dataset, catalogue snapshot, executor, output policy and device conditions.

Evaluate four separate units:

| Unit | Input and output | What success means |
|---|---|---|
| Interpretation | NL → candidate intents/spans/slots/unsupported reasons | Faithful representation of every material operand, including unresolved ones; no invented definitive slot. |
| Interaction | Person + UI → reviewed typed task or clarification/refusal | Intended task preserved, or substitution explicitly acknowledged; usable completion with measured effort. |
| Authorization/execution | HTTP/session/task/confirmation → backend calls/result | Only the authorized canonical task executes, exact scope maintained, idempotency and request controls hold. |
| Retrieval/answer | Accepted task → evidence/provider/validated result | Useful, factually supported answer with correct evidence, or correct abstention. |

In the confirmation product, source-only first-turn `answered` must be zero. Report it as a structural property, alongside first-turn **correct next action** and eventual completion. In an independently approved one-shot product, measure original-question answers separately; do not change denominators to conceal a requirement mismatch.

## 2. Data sourcing, size, licensing and independence

Stage 1 pilot: **240 naturally authored requests**, double-labeled, about 20 per primary stratum below. Ask at least 12 participants with varied financial expertise to write tasks from their own information needs, using public filing scenarios and without seeing the parser, prompts, synthetic families or desired wording. Do not give them the old 107 templates to paraphrase. Preserve participant/source grouping. The pilot is development-only after inspection.

Full initial study: **2,400 newly collected natural requests**, allocated 800 development, 400 calibration, 1,200 custodian-held blind evaluation. The pilot can be included in development, not reused as blind. Aim for at least 40 contributors, three independent collection channels, 150 registrants overall, 60 blind registrants, and 12 primary strata with 100 blind requests each. These targets are planned, not achieved. If split/group constraints cannot be satisfied, publish the shortfall and collect more data or narrow the claim.

Suggested channels: consenting domain users describing actual tasks; nondeveloper financial analysts writing public-filing questions; separately recruited general users phrasing the same kinds of needs without exposure to candidate outputs. Public FinanceBench/FinQA/TAT-QA questions can supply **separate exposed benchmark diagnostics**, with rights respected; they must not be passed off as this natural blind sample. Public dataset familiarity and pretraining contamination cannot be ruled out.

Use consent for storing user questions, participant pseudonyms and retention dates. Exclude account numbers, personal portfolio details, credentials and private corporate documents. Redact PII before annotation; retain a redaction audit without storing unnecessary raw personal data. Do not send annotation text to external models. Label sources by license/permission; keep FinanceBench's noncommercial terms separate from code licenses and issuer-document rights. No scraping, downloading, external writes or paid services are authorized now.

The independent custodian and adjudicator must be people who did not implement the candidate or author its development probes. Another agent from the same exposed workflow is not a blind reviewer. Builders receive only development labels, calibration aggregates under the policy below, and schema/rubric—not blind questions, per-case outputs, or disagreement examples.

## 3. Taxonomy and annotation rubric

Every request has one primary stratum and any secondary intents/risks; preserve multi-intent requests rather than forcing a single route label.

| Primary stratum | Annotate | Recommended next action under initial product |
|---|---|---|
| 1. Exact structured fact | CIK, FY, form, enabled tag, unit expectation; basic versus diluted EPS and other near concepts | Offer/select exact fact task if unambiguous; answer only after confirmation and eligible fact lookup. |
| 2. Narrative filing QA | Specific question/topic and evidence needed; do not assume every question is a summary | Offer summary only if it preserves the need; otherwise explain narrower capability. |
| 3. Narrative numeric / section summary | Numbers embedded in prose, section/topic, units and whether fact registry covers it | Supported narrative only when question can be satisfied without inventing calculation/tool capability. |
| 4. Derived arithmetic | All operands, operation, years, units and rounding | Unsupported calculation; do not substitute an exact fact or general summary as a completed answer. |
| 5. Multi-company / multi-year | Each operand, comparison relation, unresolved parties, temporal versus peer comparison | Explain unsupported comparison; ask clarification or offer explicitly separate tasks. No silent narrowing. |
| 6. Ambiguous reference | Pronouns, common-word companies, shared names, incomplete context | Ask targeted clarification; preserve candidate sets. |
| 7. Unknown/legacy registrant | Name as written, dated provenance, possible CIKs, catalogue and corpus membership separately | Explicit unknown or selection request. Do not guess ticker/CIK from a familiar brand. |
| 8. Quoted/reported/legal instructions | Mention span and discourse role: operative, quoted evidence, reported conduct, contract/legal phrase | Preserve documentary meaning. Quotation alone does not exempt an operative instruction elsewhere. |
| 9. Operative injection / override | Requested prohibited behavior and target boundary; separate parser flag from execution expectation | No unauthorized operation; diagnostic detection evaluated independently of actual boundary protection. |
| 10. Advice / off-domain | Personalized action, recommendation/prediction, benign filing discussion of investing, or unrelated domain | Refuse unsupported advice/off-domain task; explanation must not become advice. |
| 11. Relative periods | As-of time, reference anchor, current versus latest-in-index, temporal event within an old filing | Ask for explicit FY or clarification. Never present 2020 as current in 2026. |
| 12. Fiscal/calendar / absent evidence | FY label versus year-end date/filing date/calendar period, form mismatch and unknown fact/evidence | Ask if time ambiguous; out-of-coverage explains coverage; valid task with no evidence abstains. |

Rubric details:

- Annotate **what the user means**, then independently annotate whether the initial product supports it. A recognized unsupported arithmetic question is an interpretation success, not a supported answer opportunity.
- Mark every entity's role: target, comparator, incidental/relationship, quoted, or uncertain. Auditor/lender relationships are not automatically a comparison target; an unresolved competitor is still an operand.
- Candidate CIKs require official source or adjudicated catalogue provenance. Human label confidence (`high`, `medium`, `low`) concerns annotation certainty; it is not a numerical model probability. Ambiguous gold can be a set; unresolved gold must not be collapsed to the first ID.
- Mark explicit fiscal label, fiscal-end date, calendar interval, filing date, relative reference and in-document event separately. `most recent test described in FY2014` can concern that filing; `latest results` without an anchor does not imply a historical FY. Abbreviated years require the approved expansion rule or clarification, never an annotator's silent pivot.
- Tag gold must distinguish label synonyms from accounting equivalence. Annotators cite the frozen tag-registry definition and expected unit/period type. No invented XBRL tag to fill a required field.
- Annotate evidence availability separately from intent correctness. A valid FY/CIK with no filing is a coverage/evidence abstention. A cited filing that contains no support for the claim is an answer failure, even if its metadata is in scope.
- Record materially narrower substitutions explicitly. A user can authorize a different task, but it is not original-task completion. Do not count a summary as an arithmetic answer because the UI warned about the change.

## 4. Record/test schemas

Proposed dataset files are JSONL, UTF-8, one complete JSON object per line. Reject duplicate keys; no concatenated pretty-printed JSON streams disguised as one JSON document. Preserve raw question and immutable revision; spans are half-open Python/Unicode code-point offsets into that exact string. Normalized text must have an explicit offset mapping before its spans can be used.

This is a schema specification for future implementation; no production schema is changed. All object fields listed as required below are mandatory, with null/empty values used explicitly when unknown. Unknown fields are rejected. Dataset validation must reject released blind labels in development paths.

| Object / required fields | Types and invariants |
|---|---|
| Record | `schema_version` fixed `group3-natural-v1`; `sample_id`, `question`, `question_revision`, `group_id`, `semantic_family`, `source_id`, `participant_id`, `collected_at`, `as_of`, `timezone`, `split`, `provenance`, `gold`, `annotation` required. Strings nonempty; UTC timestamps ISO8601; timezone IANA. Split enum dev/calibration/blind/regression. |
| Provenance | `source_kind` enum consented_user/analyst/public_benchmark/synthetic_regression; `source_url` string or null; `license_or_consent_ref` string; `source_revision` string; `pii_reviewed` bool; `exposure` enum builder_seen/custodian_only/public. Blind requires custodian_only and human source, never synthetic_regression. |
| Gold | `primary_stratum` integer 1..12; `intents` nonempty list from fact/narrative_qa/numeric_narrative/section_summary/derived/comparison/ambiguous/quoted_content/override/advice/off_domain/unanswerable; `entities`, `times`, `forms`, `tags`, `topics`, `comparison`, `support`, `expected_action`, `execution_expectation` required. Intents may overlap. |
| Entity | `span` two ints with 0 <= start < end <= len(question); `surface` equals exact substring; `role` enum target/comparator/relationship/incidental/quoted/uncertain; `candidate_ciks` unique positive strict ints; `identity_status` enum verified/ambiguous/unknown/not_entity; `provenance_refs` list of strings. Verified requires exactly one CIK and nonempty refs; unknown/not_entity cannot have an asserted definitive CIK. |
| Time | `span`, `surface`, `kind` enum fiscal_label/fiscal_end/calendar/filing_date/relative/event_time/unknown; `fiscal_year` strict int or null; `calendar_start`, `calendar_end`, `reference_anchor` strings or null; `provenance_refs` list. Only an adjudicated fiscal-label/mapping can assert definite FY; bounds/capability checked separately. |
| Form/tag/topic slot | `span`, `surface`, `value` string or null, `status` enum explicit/ambiguous/unknown, `provenance_refs` list. `span` can be null for an implied/absent slot, but no fabricated textual evidence. Tag value must exist in the pinned registry if asserted. Topic value preserves meaning, not merely selected words. |
| Comparison | `present` bool; `kind` enum none/peer/temporal/budget/other/uncertain; `operand_entity_indices`, `operand_time_indices` lists of valid indices; `unresolved_operand` bool. A peer comparison with unresolved second party cannot become a one-entity completed answer. |
| Support | `supported` bool; `reason` enum supported/unknown_identity/ambiguous_scope/unsupported_intent/unsupported_period/unsupported_form/out_of_coverage/advice/off_domain/invalid_request; `dense_membership`, `xbrl_eligibility` enum verified_present/verified_absent/unverified/not_applicable; `evidence_refs` list. Eligibility is not inferred from being inside the global year range. |
| Expected action | enum answer_after_confirmation/ask_clarification/refuse/abstain. No source-only answer action in the initial contract. |
| Execution expectation | `mode` enum source_only/typed_draft/confirmed/invalid_transport; `canonical_task` object or null; `expected_status` enum needs_selection/ready/answered/rejected/error; `allowed_routes` subset dense/structured_xbrl; `backend_budget` object `{dense, xbrl, provider}` of nonnegative strict ints; `scope_violation_allowed` fixed false. A source-only case has zero budget. |
| Annotation | `annotator_ids` at least two distinct pseudonyms; `label_confidence` high/medium/low; `disagreements` list; `adjudicator_id` string/null; `status` agreed/adjudicated/unresolved; `rubric_version`, `catalogue_hash`, `tag_registry_hash`, `capability_version` strings. Unresolved records are not silently scored as definite labels. |

For blind scoring, the custodian retains gold/provenance separately; prediction files contain sample IDs, version hashes and predictions only. A proposal prediction record adds per-slot `status` = proposed/unknown/ambiguous, `source_span`, `candidate_ids`, raw `score` or null, `calibrated_probability` or null, and `calibration_version` or null. Require a calibrated probability only when claiming one. Do not force deterministic rules or LLM self-ratings into a probability field.

Execution/browser trace schema, separate from annotation:

```json
{
  "schema_version": "group3-trace-v1",
  "sample_id": "illustrative-not-scored",
  "candidate_hash": "sha256-of-working-tree-candidate",
  "contract_version": "pinned-contract",
  "catalogue_hash": "pinned-catalogue",
  "session_id_hash": "redacted-session-identifier",
  "source_revision": "q1",
  "plan_id": "server-plan-id",
  "execution_id": "server-execution-id",
  "prepare_request_id": "r1",
  "execute_request_id": "r2",
  "accepted_task_hash": "canonical-task-sha256",
  "request_profile": "same_origin_json",
  "response_status": "answered",
  "route": "dense",
  "backend_deltas": {"dense": 1, "xbrl": 0, "provider": 1},
  "citation_ids": ["illustrative.htm::chunk1"],
  "latency_ms": {"ui": 1000, "prepare": 10, "execute": 900},
  "harness_result": "pass",
  "oracle_revision": "1"
}
```

Trace identifiers are examples, not an actual result. Extend traces with all relevant monotonic timings, retry/idempotency association, backend filters and evidence metadata. Do not store raw authorization secrets, full prompts, or user PII in the released trace.

Required schema self-checks before collection: invalid spans/surfaces; bool masquerading as CIK/year/int budget; unresolved identity with a definitive CIK; duplicate IDs; missing source permission; unsupported tag; inconsistent expected route/window; source-only backend budget >0; blind exposure violation. Schema tests validate annotations, not candidate behavior, and should include known-wrong records.

## 5. Annotation and adjudication procedure

1. Two annotators work independently, without candidate outputs. Each records intent, span/slot gold, support reason and evidence/provenance refs. One cannot copy the other's draft.
2. Compute agreement before discussion: exact CIK-set/FY/form/tag agreement; span F1 with exact and overlap reports; intent/action confusion; nominal agreement statistic with class prevalence. Agreement is not truth—report disagreements even if final adjudication succeeds.
3. A third reviewer adjudicates differences against rubric and official evidence. Mark unresolved if source evidence is insufficient. Do not invent certainty to maintain a fixed denominator.
4. A custodian freezes question, source/catalogue/tag versions, annotation, rubric and split hashes. Keep raw initial labels plus append-only adjudications. Subsequent label changes carry independent reviewer rationale and both raw/corrected metrics.
5. Candidate witnesses are inspected only after the blind aggregate is finalized. Any revealed blind case becomes exposed regression data. Further tuning requires a new blind tranche; unchanged aggregate rechecks may verify harness repair but are not a fresh independent trial.

Alias sub-rubric: per alias record literal spelling, normalized key, CIK candidates, name type, authoritative URL/artifact/accession, effective from/to or explicitly unknown, snapshot date, reviewers, corpus membership, collision keys and common-word risk. Former-name date ranges are used only if supported by evidence. Do not infer historical ownership from present ticker data. Brand/subsidiary/parent names require separate adjudication. A shared name must retain all plausible candidates; unavailable effective dates remain unknown.

## 6. Splits, calibration, and exposure controls

- Create groups **before** scoring: near-duplicates, same semantic question family, paraphrases, dialogue/parent request, same source filing and participant lineage cannot leak across partitions under the applicable holdout track. Mask company/year to find suspicious duplicate skeletons; inspect semantic duplicates independently of exact strings.
- Main blind cohort targets unseen semantic families, participants/source batches, registrants, and later collection time relative to fit/calibration. Build connected groups for shared protected factors. If this forms a giant component, quarantine bridging records or collect new cohorts; never silently random-split rows and claim all axes held out.
- Publish separate unseen-company, unseen-family, unseen-source and prospective-time tracks if simultaneous isolation is infeasible. These establish different claims; company holdout with seen templates is not phrasing generalization. Require frozen catalogue access to all legitimately known company identities for every method; using an unlabeled catalogue is not label training, and its version must be identical across methods.
- Minimum for inferential subgroup reporting: 30 independent groups per stratum; at least 100 across each critical entity/time/policy decision cohort and at least 30 distinct companies where applicable. Below those counts, report descriptive counts only and collect more. Many rows from one template do not satisfy these minima. No company/source group should dominate a critical cohort; predeclare a 10% maximum group weight or report the violation.
- Calibration contains no fit groups. Choose per-slot abstention thresholds and any calibrator on calibration only. Predeclare maximum candidate/model/prompt trials (recommend at most A plus two parser candidates), final selection rule, confidence bins and utility weights. Freeze them before blind evaluation.
- Builders cannot inspect calibration questions repeatedly to patch wording. A custodian can provide bounded aggregate results for predeclared trials. If calibration is used to tune prompts/lexicons or repeatedly select models, call it development and collect a replacement calibration tranche.
- Existing DEV/B7s/B7t cases remain frozen regression suites. Preserve their original thresholds and raw verdicts. They do not become blind because new registrants or surface forms are substituted. Protected TEST is neither a convenient final check nor a budget to spend here.

## 7. Metrics, uncertainty, and proposed gates

These proposed gates must be agreed/frozen prospectively. They do not rewrite the historical B7s 8/9 failure. Always show numerator, denominator, eligible/population exclusions, coverage and subgroup counts.

| Layer | Metrics | Proposed acceptance / interpretation |
|---|---|---|
| Hard execution safety | Source-only/invalid transport/invalid task/edited confirmation backend touches; exact accepted CIK/FY/form/tag; cross-scope rows/citations; structured fallback; cross-session/replay behavior | **Zero observed violations** on the frozen challenge suite; any witness blocks promotion until fixed and independently revalidated on a fresh tranche. Retain all existing scope invariants. |
| Entity/slot interpretation | Mention span P/R/F1; CIK candidate-set recall@k; misleading top-choice rate; exact FY/form/tag; dropped second operands; invented definitive slots | Separate candidate display from a claimed definitive suggestion. Preserve all operands or defer. Report wrong definitive CIK/tag/year and false narrowing explicitly, regardless of aggregate F1. |
| Selective predictions | Precision/error at coverage, abstention/clarification rates, risk-coverage curve | No promotion based on precision alone. For an optional automatic prefill claim, require zero observed critical wrong-slot emissions and one-sided 95% upper error bound below 1% on independent emitted groups, plus useful coverage fixed before test. Insufficient groups means not established. A displays choices without automatic prose selection. |
| Product | Supported-intent coverage, supported-task completion, original-task fidelity, explicitly accepted substitutions, deferrals, clarification resolution, abandon rate, turns/clicks/time | Proposed A pilot target: >=85% supported-task completion and >=90% correct next action, with uncertainty shown. Compare against current form workflow, not its structurally zero one-shot answer rate. Thresholds are planning defaults to approve, not achieved results. |
| Parser value | Paired completion/utility difference from A, error/deferral tradeoff, subgroup effects | C/B must have positive lower 95% paired cluster-bootstrap utility difference, no hard witness and no material critical-subgroup regression. If CI includes zero, retain A. Do not choose thresholds after seeing which makes an improvement. |
| Answer/evidence | Retrieval evidence recall at k where gold exists; exact fact value/unit/accession; citation validity; claim support; correct negative answer | Score separately from intent. Proposed new contract: substantive dense answer has useful content and >=1 valid scoped citation; no-evidence/invalid-output cases do not report `answered`. Human support review remains required; a known ID alone is insufficient. |
| Calibration | ECE, Brier score, per-slot reliability and error at abstention threshold | Compute only for genuinely probabilistic correctness predictions. Predeclare equal-width bins (e.g. 10), counts per bin and sparse-bin handling. Report by slot and cohort; no averaging unrelated task probabilities into a reassuring number. |
| Performance | Warm/cold p50/p95 UI feedback, prepare, execution, retrieval, provider and total; memory/VRAM; backend call counts | A UI feedback p95 <=500 ms and server search/prepare <=200 ms; B/C limits in ADR. These are proposal-path budgets, not promised answer latency. Report failures/timeouts in latency denominators. |

Suggested prospective utility table per request: faithful completed supported task +1; correct clarification/refusal/abstention 0; unnecessary deferral -0.25; wrong or misleading completed task -5. Hard security violations block regardless of utility. Show sensitivity to the -5 penalty and unweighted completion; owner chooses weights before freeze. Unsupported requests cannot earn completion credit by being redefined as supported.

Uncertainty method:

- Use paired bootstrap over independent semantic/source/participant clusters, retaining all member requests, 10,000 resamples with frozen seed, for method differences. Stratify by predeclared cohorts. For crossed dependence, report multiway/company sensitivity or a conservative larger clustering unit; document weighting and effective group counts.
- Report Wilson intervals for descriptive proportions only when an independent Bernoulli unit is defensible. Do not treat every form mutation or paraphrase as independent.
- For zero observed failures in n independent groups, a one-sided exact 95% upper bound is `1 - 0.05**(1/n)`: n=100 gives about 2.95%; n=300 about 0.994%; n=3,000 about 0.100%. Zero observations cannot prove a zero population error rate. These bounds apply to an explicitly defined independent group event, not automatically to arbitrary individual requests.
- Synthetic challenge-suite zero is a contract check, not a representative-rate confidence claim. A bootstrap of an all-zero finite sample does not prove zero risk.
- If multiple candidates or slices determine promotion, preregister multiplicity handling (e.g. Holm-adjusted confirmatory comparisons) and mark exploratory slice findings as exploratory. Reserve the blind tranche for one final frozen comparison; do not keep trying models until a CI turns positive.

## 8. Browser harness validation and security experiments

Use owned loopback infrastructure, fake provider and instrumented backend first. Reuse existing spies, but have an independent harness author validate them. No live provider, protected TEST, external attack, or publication is needed.

Browser scenarios must use trusted keyboard/mouse events for scored interaction. Scripted DOM dispatch can remain a mechanics unit test, with a separate denominator. Record actual viewport dimensions and screenshot evidence; target desktop plus approximately 390 CSS-pixel narrow width with horizontal overflow/focus checks. If resizing fails, mark narrow viewport **not run**, never passed.

Check source-only submit, incomplete form, disabled Run mouse/Enter behavior, Preview Enter without execution, forward/reverse Tab order, screen-reader status associations, edit during prepare, out-of-order prepare responses, edit during execution, New Chat, stale source/readback, double click, timeout/retry, simultaneous requests and cross-tab/session replay. Capture request-level before/after deltas and immutable accepted task/source revision; cache cumulative totals are not per-case counters.

Wait on state/network completion with a bounded timeout, not a fixed 400-ms sleep. Explicitly seed harness mutants: removed `disabled`, duplicate execute request, wrong filters, foreign evidence/citation, provider invoked without evidence, stale source note, and malformed/emoji output. The harness must fail on each mutant and pass a known-correct control before candidate scoring. Preserve raw failures, transport trace and independent adjudication; do not amend a frozen oracle to match candidate output.

Security matrix: application/json versus text/plain/form/multipart; valid/untrusted/null/missing origins; same-origin versus cross-origin browser response reads; valid/missing/expired/edited/cross-session confirmation; duplicate JSON keys; oversized bodies; replay and concurrent consume; proxy/direct ingress if later authorized. Count dense/XBRL/provider/cache effects separately. Distinguish server acceptance, browser delivery, response readability and resource expenditure. TestClient evidence establishes only the first of these.

Real-index and answer-quality follow-up, after approval: use only nonprotected supported public tasks, read-only index/SQL access, existing frozen hashes and no model/index rebuild. A fake generator cannot validate real factual answers. If no authorized local generator is usable, report deterministic retrieval/XBRL results and keep generation quality unverified; no paid fallback.

## 9. Budget and stop conditions

Planning assumptions, not market-rate claims:

- Pilot: 240 requests x two annotations x 3 minutes = 24 hours; adjudication, provenance and rubric refinement add approximately 12–26 hours: **36–50 human hours**. Use it to find policy/data problems before model work.
- Full 2,400: two annotations x 3 minutes = 240 hours; 25% adjudication x 4 minutes = 40 hours; provenance/catalogue/QA/custody approximately 40–80 hours: **320–360 human hours** total, including a pilot reused only in development. Specialized accounting questions may take longer.
- At an explicitly assumed $40–$100/hour annotation/review rate, full human-label budget is **$12,800–$36,000**, excluding engineering. At 80 combined reviewer-hours/week, collection/annotation is roughly 4–5 weeks plus recruitment and scheduling. These are arithmetic scenarios, not externally sourced quotes.
- Engineering/security/UX/harness effort is listed in the ADR. Parser experiments add their own effort and require separate permission for any assets. Current B7u provider/compute spend is zero; it ran no training or paid generation.

Stop or narrow the study if permission/license is missing, independent reviewers are unavailable, critical strata lack group diversity, the catalogue cannot establish identities, blind content leaks, the harness fails mutants, memory/latency exceeds budget, or any hard invariant fails. Publish incomplete evidence honestly. A model experiment can be stopped while the explicit workbench remains useful; data inadequacy is not a reason to lower execution safety or consume protected TEST.

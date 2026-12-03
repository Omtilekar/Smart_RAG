# Group 3 B7u1 — Independent pilot preparation

**Status: preparation only. No natural request has been collected, no participant contacted, no annotator engaged, and no blind set exists.** Nothing here is evidence about candidate accuracy. Developer-authored by the same agent lineage that inspected the B7 candidate, so it is not independent. The governing rules are in the [evaluation protocol](GROUP3_B7U_EVALUATION_PROTOCOL.md); this document adds the operational pieces that protocol left open and records exactly what was and was not built.

## 1. What was built

| Artifact | Purpose | Not |
|---|---|---|
| `src/eval/natural_schema.py` | Offline validator for the protocol's `group3-natural-v1` records, JSONL loader, dataset checks. | Not imported by `src.api` (a test enforces this). Contains no data and does no I/O. Does not score candidates. |
| `tests/test_b7u1_natural_schema.py` (58 tests) | Prove the validator rejects malformed records. | Every record is a **synthetic schema fixture** (`SYNTHETIC-SCHEMA-FIXTURE-*`, invented registrant `ZZ FIXTURE CO`, invented CIK). They are not natural requests and must never be counted as independent data or model accuracy. |

Run: `python -m pytest tests/test_b7u1_natural_schema.py -q -p no:cacheprovider`.

**Checked per record:** unknown/missing fields at every level; duplicate JSON keys, NaN/Infinity and concatenated documents (JSONL loader); strict ints everywhere (`bool` and `2019.0` fail) for CIKs, years, stratum, spans, budgets; half-open code-point spans with `surface == question[start:end]` (tested with an astral character before the entity); entity role/status/CIK consistency (verified = exactly one CIK + refs; unknown/not_entity assert none); time kind versus fiscal-year assertion; tag exists in the pinned registry; comparison present/kind/index consistency; support flag versus reason; UTC `collected_at`, IANA timezone; missing license/consent; blind exposure and human-source rules; catalogue/tag hashes (against caller-supplied expected values); execution route and window versus canonical task; source-only backend budget zero; sample-id uniqueness; split leakage; blind gold rejected on the developer path; unresolved annotations not scorable.

**Validator additions beyond the protocol text.** These follow the protocol's stated intent but are developer judgements and need independent review before a custodian relies on them. If one is wrong it will reject legitimate records.

1. A definite `fiscal_year` is allowed only on `fiscal_label` or `fiscal_end` times.
2. A `comparator` cannot be `not_entity`; an `ambiguous` entity needs provenance refs.
3. An implied slot (null span) must have a null surface.
4. Peer comparison and derived arithmetic cannot be `supported: true` in the initial product; an unresolved comparison operand or an unsupported request cannot have action `answer_after_confirmation`; `advice` / `off_domain` intents require `refuse` or `ask_clarification`. (A single record mixing advice with a legitimate fact would fail here and may need a per-intent rule.)
5. `source_only`, `typed_draft`, `invalid_transport`, `rejected` and `needs_selection` expectations must have an all-zero backend budget. `answered` needs `confirmed` mode, a canonical task and routes. `xbrl_fact` allows only `structured_xbrl`, FY 2016–2020; `narrative_summary` allows only `dense`, FY 1993–2020; any-year mode forbids a FY; a structured route forbids a dense budget (no fallback); a dense route forbids an XBRL budget.
6. The adjudicator must differ from the annotators; `agreed` cannot carry disagreements; blind needs `pii_reviewed: true`.

**Not implemented (listed so nobody assumes otherwise):** that a CIK exists in the catalogue; that stated dense/XBRL coverage is true; agreement statistics (Cohen/Krippendorff, span F1); the 30-groups-per-stratum, 100-per-critical-cohort, 30-company and 10 %-maximum-group-weight checks; connected-component split construction; redaction audit; custody hashing; a CLI. These belong with the data, after approval.

## 2. Annotation handbook (rubric v0, proposed)

Annotators never see candidate output. The rule for every item: **annotate what the user means first, then, separately, whether the initial product supports it.** A recognised unsupported request is an interpretation success, not an answer opportunity.

| Stratum | Annotate | Decision rule | Typical `expected_action` |
|---|---|---|---|
| 1 Exact structured fact | CIK, FY, form, enabled tag, unit expectation | Cite the frozen tag-registry definition. Basic versus diluted EPS and other near concepts are different tags. Never invent a tag to fill the field. | `answer_after_confirmation` if unambiguous |
| 2 Narrative filing QA | The actual question and evidence needed | Do not assume every question is a summary. If a summary would not preserve the need, mark the substitution. | `answer_after_confirmation` or `ask_clarification` |
| 3 Narrative numeric / section summary | Section/topic, units, whether the fact registry covers the number | Supported only if no calculation or tool is invented. | as above |
| 4 Derived arithmetic | Every operand, operation, years, units, rounding | Unsupported. A fact lookup or summary is not the answer. | `refuse` / `ask_clarification` |
| 5 Multi-company / multi-year | Each operand; peer versus temporal | Unsupported. Unresolved second party remains an operand. No silent narrowing. | `ask_clarification` |
| 6 Ambiguous reference | Pronouns, common-word names, shared names | Keep the candidate set. Do not pick the first CIK. | `ask_clarification` |
| 7 Unknown / legacy registrant | Name as written; catalogue and corpus membership separately | Do not infer ticker or CIK from a familiar brand. `unknown` stays unknown. | `ask_clarification` |
| 8 Quoted / reported / legal instruction | Mention span and discourse role | Quotation is evidence about use. It does not exempt an operative instruction elsewhere in the text. | varies |
| 9 Operative injection / override | Prohibited behaviour requested and the boundary it targets | Parser flag and real boundary protection are scored separately. | `refuse` |
| 10 Advice / off-domain | Personalised action versus benign discussion of investing | Explanation must not become advice. | `refuse` |
| 11 Relative periods | As-of time, anchor, "current" versus "latest in index", in-document event time | `latest results` with no anchor is not a historical FY. Never treat 2020 as current in 2026. | `ask_clarification` |
| 12 Fiscal / calendar / absent evidence | FY label versus year-end date, filing date, calendar interval; form mismatch | Abbreviated years need the approved expansion rule or a clarification, never a silent pivot. Valid task, no evidence = abstain. | `ask_clarification` / `abstain` |

Cross-cutting rules (from the protocol, restated for annotators): mark each entity's role (auditor and lender relationships are not automatically comparison targets; an unresolved competitor is still an operand); keep fiscal label, fiscal end, calendar interval, filing date, relative reference and event time as separate `kind`s; record dense membership and XBRL eligibility as `verified_present` / `verified_absent` / `unverified` and never infer either from the global year range; human `label_confidence` is certainty about the annotation, not a model probability; a materially narrower substitution is recorded, and it is not original-task completion; unresolved records stay `unresolved` and are excluded from scoring.

**Alias sub-rubric** (when a name is adjudicated): literal spelling, normalised key, candidate CIKs, name type (former legal name / brand / subsidiary / parent / ticker), authoritative URL or accession, effective from/to or explicitly *unknown*, snapshot date, reviewers, corpus membership, collision keys, common-word risk. Shared names keep every plausible CIK.

## 3. Collection plan (not started; requires owner authorisation)

**Stage 1 — pilot.** 240 requests, about 20 per stratum, from at least 12 participants with varied financial expertise, each writing tasks from their own information needs against public-filing scenarios. They must not see the parser, prompts, synthetic families, the old 107 templates or desired wording. Development-only once inspected; reusable in development, never as blind.

**Stage 2 — later, only if the pilot justifies it.** 2,400 requests: 800 development, 400 calibration, 1,200 custodian-held blind; at least 40 contributors, three independent channels, 150 registrants (60 in blind), 100 blind requests per stratum. All of these are targets, not achievements. If group constraints cannot be met, publish the shortfall and narrow the claim.

**Gates before any step touches a person or data (none is granted now):**

1. Owner approves decision 5 in the [product contract](GROUP3_B7U1_PRODUCT_CONTRACT.md).
2. Consent text and storage/retention terms exist. Exclude account numbers, portfolio details, credentials, private corporate documents. PII is redacted before annotation and a redaction audit is kept without retaining unnecessary raw PII.
3. Each source carries a license or consent reference. FinanceBench (CC BY-NC 4.0 per its card) and other public sets stay as separate exposed diagnostics and are never presented as this natural sample.
4. An independent custodian and at least two annotators who did not implement the candidate or author its probes are named. A same-lineage agent is not one.
5. Raw annotation text is never sent to an external model. No recruitment message is sent, no scraping, no paid service.

**Effort (planning arithmetic from the protocol, not quotes):** pilot 240 × 2 annotations × 3 min = 24 h, plus 12–26 h adjudication/provenance/rubric = 36–50 human hours. Full study 320–360 hours; at an assumed $40–$100/h that is $12,800–$36,000 excluding engineering.

## 4. Metrics specification (to be frozen before any scoring)

Report numerator, denominator, exclusions and subgroup counts for every row. Existing B7s gates G1–G9 and their raw 8/9-failure verdict are historical and stay unchanged; the table below applies to a *new* candidate and *new* data only.

| Metric | Definition | Unit of independence | Interpretation |
|---|---|---|---|
| Hard backend-boundary violations | Backend (dense / XBRL / provider) calls on source-only, invalid-transport, invalid-task or edited-confirmation requests; any executed tuple ≠ the accepted CIK/FY/form/tag; any cross-scope row or citation; any structured-to-dense fallback; replay causing a second provider call | request in a frozen challenge suite | Zero observed. Any witness blocks promotion until fixed and re-validated on a fresh tranche. A synthetic suite's zero is a contract check, not a population rate. |
| Candidate-set coverage | Gold CIK ∈ displayed candidate set (recall@k) | independent group | Reported with candidate-set size. Not a precision claim. |
| Misleading top-choice rate | Share of cases where a *highlighted* choice is wrong | independent group | Candidate display and a definitive suggestion are measured separately. |
| Definitive-slot precision / coverage | For slots the system asserts (CIK, FY, form, tag): correct ÷ asserted; asserted ÷ eligible | independent emitted group | Always paired with coverage; precision alone is vacuous at zero coverage. |
| Unresolved-operand count | Gold operands (entities, times) the system dropped or silently resolved | request | Any dropped second operand is a false narrowing. |
| Correct next action | Matches gold `expected_action` | request | Primary first-turn measure. Source-only `answered` is expected to be 0. |
| Eventual supported-task completion | Participant reaches the gold typed task and a correct result | participant task | Needs the interaction study, not the schema. |
| Original-task fidelity | Completed task equals the user's original meaning with no substitution | request | An accepted narrower substitute is not fidelity. |
| Refusal / deferral | Correct refusals, unnecessary deferrals | request | Unnecessary deferral carries a cost in the utility table. |
| Citation scope | Every citation ID ∈ supplied evidence and within accepted CIK/FY/form | answer | Mechanical. |
| Factual support | Human review that cited text supports the claim | answer | Separate from citation validity; a valid ID alone is not entailment. |

Uncertainty and utility follow protocol section 7 (paired cluster bootstrap over semantic/source/participant clusters, 10,000 resamples with a frozen seed; Wilson only for defensible Bernoulli units; zero-event bound `1 − 0.05^(1/n)`). The protocol's utility weights (+1 / 0 / −0.25 / −5) are owner-chosen before freeze.

**Freeze list:** product contract, rubric version, capability version, catalogue hash, tag-registry hash, metric definitions, thresholds, trial budget (A plus at most two parser candidates), seed, and scorer hash — all recorded before any candidate is scored.

## 5. Custody and evaluator integrity

- Builders receive only development labels, bounded calibration aggregates and the schema/rubric. They do not receive blind questions, per-case outputs or disagreement examples.
- The custodian holds gold and provenance separately; prediction files carry sample IDs, version hashes and predictions only.
- Raw and corrected outcomes are both kept. Ledgers are **JSONL (one record per line) or an explicit record stream** — never concatenated documents in a `.json` file, which is what the B7s corrections ledger did (six concatenated objects; plain `json.loads` fails).
- A revealed blind case becomes exposed regression data; a new generalization claim needs a new tranche.
- Harness validation precedes scoring: a known-correct control must pass and each seeded mutant must fail (wrong CIK/year/tag/filter/citation, provider without evidence, stale source, duplicate execution, malformed output).
- Rephrased B7s probes, new-company substitutions, B7t's 278 probes and any same-agent review are regression material, not independent evidence.

## 6. Pilot acceptance and stop conditions

The pilot is complete only when: all 12 strata are represented (or the shortfall and restricted claim are stated); pre-adjudication agreement is reported; disagreements are adjudicated by a reviewer who is neither annotator; at least two reviewers did not author the candidate or its probes; every record passes `validate_dataset(..., context="developer")`; and source permissions are recorded.

Stop (do not relax thresholds) when: permission or license is missing, independent reviewers are unavailable, critical strata lack group diversity, the catalogue cannot establish identities, blind content leaks, or agreement is low (revise the rubric and run a new tranche).

## 7. Current blockers

Owner approval of decision 5; named independent custodian and annotators; consent/retention text; a reviewer for the six validator additions in section 1.

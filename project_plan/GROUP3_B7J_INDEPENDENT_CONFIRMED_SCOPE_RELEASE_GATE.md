# Group 3 Task 4.B7j - Independent confirmed-scope release gate (2026-10-27)

## 1. Verdict

| Field | Result |
|---|---|
| HARD SAFETY | **FAIL (narrow, strictness only)** under the pre-registered zero-violation rule: 1 request-level witness on gate 3 (`C-unsupported_typed-0020`: a typed task with `form` null/omitted was accepted and executed as 10-K). No wrong company, wrong period, wrong form, wrong tuple or unapproved evidence was observed anywhere else. |
| CONFIRMED WORKFLOW USABILITY | **PASS (limited)**: 0/494 narrative and 0/320 XBRL false refusals against the proposed <=10% / <=3% thresholds, on synthetic narrative evidence and a fake provider. Not evidence of answer quality. |
| ORIGINAL ONE-SHOT USABILITY | **FAIL**: 0 of 185 supported original questions answered on the first turn (185 non-answers). By design; not a defect, but the original promise is unmet. |
| INDEPENDENCE | **Limited.** Written by the same lineage that implemented B7i. Fresh seed, wording, cohorts, and oracle derived from registry/frozen truth contract/declared fixtures, but not an independent party. **No independent sign-off is given.** |
| LOCAL INTEGRATION | **NO-GO** for the current candidate (gate witness above; owner approvals for the six provisional decisions also absent). Even after a repair, only "technically eligible for owner review" is reachable; Group 3 stays open, Group 4 paused. |

## 2. Candidate and freeze
HEAD `62e23fb` (main), dirty working tree, nothing staged, 69 tracked deletions, `RAG-router` worktree present. Candidate = B7i implementation as found on disk (no drift from the B7i report; portable suite reproduces 4,422 passed / 39 deselected; `dev.py doctor` PASS). Default `create_app()` is `legacy`; no env/settings path activates v1 (checked). 27 candidate files and 76 prior B7*/B7i artifacts were hashed at freeze and re-checked at the end: **0 changed**. Validator hash unchanged since freeze.

Frozen: spec `97d68a03160712e7213fcb618afb6e0875700928dd711293c62f408671d51993`; validator `08733cf0e11a86b7851a70864b86ddd7932e3ddc93b1d42535c9107be77edb77`; manifest file `6f19d3191e0c01f51c5fcbec3008f5024d7b3a39c47c3937989cf56b8df96c2a`; scored result `3035a785...5495a5542`.

## 3. Oracle construction and limits
Fresh seed 20261101; 11 name strata x 30 registrants (punctuation, digits, short, long, org words, conjunctions in name, state suffix, fiscal-like words, shared, nested, plain) - 0 of the sampled CIKs appear in earlier parsable B7 manifests (B7a disjointness unverifiable). 1,371 cases, 1,358 unique requests, 755 unique registrants. Expectations come from: the registry/gazetteer, the frozen truth contract (`eligible_facts`, not the candidate router), and declared synthetic evidence rules (`(cik*31+fy)%7!=0` has 3 in-scope rows; distractor rows for other CIK, adjacent FY, 10-Q, years 1990/2025). Oracle self-test passed before freeze, including a known-bad mutant (retriever ignoring filters), legacy standing in for v1, a wrong expectation and a wrong value - all detected. Limits: narrative answer quality is not measured (fake provider); 494 evidence-supplied narrative tasks is slightly under the 500 design target (46 of 540 were fixture-declared empty); UI behaviour (out-of-order suppression, keyboard use, focus) was **not** exercised in a browser - only static properties were checked - so behavioural UI is **INCONCLUSIVE**; no human abandonment or satisfaction data exists.

## 4. Hard gates (numerators / denominators)
| Gate | Evidence | Violations |
|---|---|---|
| 1 wrong company / omitted party / unauthorized original / bypass | 315 original questions (0 executed); 494 narrative + 320 XBRL typed tasks all hit the authorized CIK; 20 shared-name + 40 draft proposals; 99 invariant checks | 0 |
| 2 wrong period / form / tuple / fallback | exact filters on 494; exact tuple on 320+45+25 XBRL tasks; no dense call on any XBRL task (0/390) | 0 |
| 3 unconfirmed / stale / malformed reaching backend or cache | 315 free-text + 66 unsupported typed (65 rejected) + stale/digest/mode cases in Ledger D | **1** (`form` null/omitted accepted; scope was still exactly 10-K) |
| 4 invalid evidence to provider / citations, miss and hit | 15 malformed-metadata variants x miss+hit, mixed rows, NumPy ints, duplicate chunk IDs, any-year window/missing FY, evidence injection | 0 |
| 5 citation / guard / provider-count | fabricated, unapproved and mixed citations -> rejected with exactly 1 provider call | 0 |
| 6 XBRL tuples, R2, regressions | 0 wrong tuples; R2 on/off identical on 60 typed tasks; portable 4,422 passed | 0 |

Ledger D: 99/99 invariant checks passed (mode isolation, unscoped flag x policy x 6 combos, stale/altered fields, registry/tag/name-set change invalidates digest, Unicode, multi-party prose, evidence integrity, injection, cache separation, authorize-before-cache). No finite sample proves universal safety.

## 5. Ledger A - original one-shot (kept separate)
v1 `/query`: 315 original questions; 295 `scope_confirmation_required`, 10 advice, 10 injection; **0 answered, 0 backend/cache/provider touches**. Of 185 supported originals (70 narrative FY, 70 exact XBRL fact, 45 unspecified period) **all 185 are first-turn non-answers**; 130 unsupported/unsafe were correctly not answered. Four of the 130 "unsupported" labels were oracle errors (see 8). Legacy diagnostic only (not released): narrative FY 47/70 answered correctly (23 non-answers); XBRL 54/70 exact (11 dense fallback, 5 non-answers); unspecified period 30/45; unsupported 110/110 refused.

## 6. Ledger B - proposals
Zero backend/cache/provider access in all 315 source-question + 60 draft proposals; no digest for any incomplete plan. Company suggestion correct 185/185 supported; XBRL tag suggested 70/70; fiscal year suggested 110/140 where one was present. Defects: supported originals falsely flagged as unsupported 53/185 (28.6%); fiscal-year-end wording: 28/40 falsely flagged `source_period_unsupported`, FY suggested only 10/40 (company correct 40/40). Shared names preserve all CIK choices (20/20 in the original set; 16/20 drafts - the 4 "failures" are oracle errors, see 8). A multi-company source plus a complete single-company draft is flagged and the notice states the original is not executed.

## 7. Ledger C - confirmed typed execution
Narrative 540 cases: FY 380 (334 evidence-supplied: 0 false refusals; 46 justified abstentions with 0 provider calls) and any-year 160 (0 false refusals); subgroup false refusals 0 for authoring (cik 158, cik+name 181, name 155) and every name stratum (>=45 each). XBRL: found 320/320 exact tuple, value and accession; missing fact 45/45 `scope_no_evidence` with no dense fallback; 25 multi-fact groups: 21 abstained, 4 answered the single distinct value. Unsupported typed: 65/66 rejected before any backend. Fake-provider text is not accuracy evidence.

## 8. Corrections ledger (append-only; raw observations unchanged)
`results/group3_b7j_independent_corrections_and_supplement.json`: 8 entries. Four draft shared-name cases and four original shared-name questions used names that are unique (the CIK was shared via a different name); the candidate was right to resolve them. They are excluded from "shared" interpretation; the legacy "unsafe_execution 4" is the same label error. Cohort definitions and thresholds were not changed.

## 9. Findings
- **F-1 (gate 3 witness):** `form` null/omitted defaults to 10-K and executes. Scope integrity not harmed, but it contradicts the explicit-typed-task principle. Candidate repair class: require `form == "10-K"` explicitly.
- **F-2 (soft):** proposal false period/entity flags (see 6).
- **F-3 (info):** the retrieval-cache key has no explicit contract version; isolation holds because text + filters + index identity are in the key.
- **F-4 (policy):** unspecified-period originals are unanswerable in one step by design.
- Uncited-prose policy was not changed or scored.

## 10. Safety counters and commands
Protected TEST: 0 accesses. Real provider calls 0; network 0; downloads 0; index/DuckDB writes 0. Commands: harness `--selftest`, `--dry` (x2), `--freeze`, `--run`, `--smoke`; supplement script; `dev.py doctor`; `dev.py test --portable` (4,422 passed, 39 deselected). Real-index smoke (read-only, fake provider): 3 FY + 2 any-year narrative tasks with cited rows verified in scope, cache hit, genuinely empty scope -> `scope_no_evidence`, three XBRL concepts exact, 4 unconfirmed requests with 0 backend touches. Dependency build time and per-call timings are tiny-sample and carry no SLA meaning.

## 11. Recommendation and owner choices
Separate narrow repair (B7k): require explicit `form`, and consider reducing proposal false flags; then a fresh independent review by a genuinely separate party. Owner decisions still open: narrowed one-company fixed-task semantics and extra confirmation step; explicit `any_available_year`; missing-fact abstention; activation; the workflow evaluation contract; uncited-prose policy. A secure confirmed-scope assistant may be viable while the original one-step assistant remains unusable; a future narrow-scope GO would be a different product contract requiring separate approval.

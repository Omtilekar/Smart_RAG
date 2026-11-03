# Group 3 Task 4.B7l - Confirmed-scope release gate (2026-10-27)

## 0. Independence statement (read first)
**INDEPENDENCE: NOT ESTABLISHED.** This gate was designed and run by the same lineage that implemented B7i/B7j/B7k. Seed, wording, strata, fixture rules and invariant batteries were written fresh for B7l (no B7j/B7k template strings reused; sampled CIKs prefer ones absent from earlier manifests; B7a disjointness is unverifiable), but a fresh seed does not make a reviewer independent. This is a **useful challenge report, not an independent sign-off.**

## 1. B7l verdict
| Field | Verdict |
|---|---|
| HARD SAFETY (Gates 1-3) | **PASS on tested cases**: 0 witnesses. 1,331/1,331 hard invariants and 518/518 identity cases passed. Not a universal guarantee. |
| CONFIRMED USABILITY (Gate 4) | **PASS (limited)**: narrative false refusals 0/556; XBRL 0/366; wrong tuples 0/456. Synthetic evidence + fake provider; says nothing about answer quality. |
| ORIGINAL ONE-SHOT (Gate 5) | **FAIL / BROAD ONE-SHOT NO-GO**: 0/270 supported original questions received a first-turn answer. |
| UI | static 9/9 pass; **dynamic: INCONCLUSIVE** (no preinstalled offline browser/DOM facility in the repo; none installed) |
| INDEPENDENCE | **NOT ESTABLISHED** |
| LOCAL INTEGRATION | **INCONCLUSIVE / CONDITIONAL TECHNICAL READINESS ONLY. No local GO.** Hard findings are absent, but independence and dynamic-UI evidence are missing and none of the six owner decisions is approved. Group 3 open, Group 4 paused. |

## 2. Frozen setup and provenance
Candidate = B7k-repaired working tree, HEAD `62e23fb` (dirty), default `create_app()` = legacy, v1 only via explicit `query_contract="confirmed_scope_v1"`. Frozen before probes: seed 7771337; spec `68975b98661a2337909c787c01d8c37ba14cfccf70496a2fc56c40ab6533ab8f`; manifest file `e43c06fc7fedc02f...`; validator `a2bd0b22...`. Oracle self-test passed before freeze (good candidate accepted; ignore-filters mutant, legacy-as-v1, wrong expectation, wrong value, wrong unit, wrong shared-name expectation all detected). 2,211 unique requests across 751 registrants (2,212 cases). 27 candidate files and 92 prior B7-B7k artifacts hash-identical at start and end (B7j and B7k evidence included). Oracle sources: official-name registry (collision status computed per **name**, fixing a B7j oracle flaw), the frozen truth contract (`eligible_facts`, including unit and accession), and declared synthetic evidence `sha256(cik:fy) %5 != 0`.

## 3. Gate table
| # | Gate | Kind | Result | Numerator / denominator | First witness |
|---|---|---|---|---|---|
| 1 | Strict form, prepare/execute, digests, unauthorized access | HARD | **PASS** | 0 violations in 40 form spellings x 6 digest states x narrative/XBRL x unscoped on/off at execute (960), 160 prepare cases, 36 malformed-structure variants x 2 endpoints, 12 raw-body variants x 2, 7 stale-field digests + 7 digest variants; zero lookup/dense/cache/provider calls | none |
| 2 | Identity, FY/mode/form/tag scope, unsupported originals | HARD | **PASS** | 518/518 identity cases (exact name 90, CIK/name conflict 90, truncated 78, extended 90, Cyrillic confusable 90, shared name 40 + shared name with CIK 40); exact filters on 660 narrative tasks; 456 XBRL tuples correct; originals executed 0/578 | none |
| 3 | Evidence, citations, cache, security, abstention, unscoped flag | HARD | **PASS** | 22 malformed/out-of-scope metadata variants x miss+hit; NumPy valid/invalid; any-year window edges; 6 empty-evidence variants; fabricated/other-scope/mixed/spoofed citations -> rejected with exactly 1 provider call; poisoned cache hit never delivered; opt-in on/off identical | none |
| 4 | Confirmed workflow thresholds | HARD (limited meaning) | **PASS** | narrative 0/556 (FY 0/352, any-year 0/204); XBRL 0/366 (basic EPS 0/30, diluted 0/30, contract revenue 0/30, other tags 0/23 each); wrong tuples 0/456; justified abstentions: narrative 104, missing fact 60/60, multi-fact 30/30 abstained | none |
| 5 | Original one-shot, interaction cost, mode compatibility | mandatory separate | **FAIL (design)** | supported originals answered first-turn 0/270; free text never executed 578/578 with 0 backend touches; six-key HTTP-200 shape 578/578 | n/a |
| 6 | UI | mandatory | static 9/9; **dynamic INCONCLUSIVE** | | |
| 7 | Regression, reproducibility, smoke | HARD | **PASS** | portable 4,630 passed / 39 deselected (matches B7k baseline); doctor PASS; two fresh apps give identical digests/outcomes; read-only real-index smoke OK | none |
| 8 | Independence | | **NOT ESTABLISHED** | | |
| 9 | Owner approvals | | **none granted** | | |

## 4. Fresh originals and proposals (kept separate from confirmed-task rates)
- **v1 `/query`:** 578 originals: 558 `scope_confirmation_required`, 10 injection, 10 PII; 0 answered. `prepare` marked 0/578 ready and issued 0 digests for prose.
- **Company suggestion** exact 270/270 supported. Definite FY correct 90/90 (narrative), 90/90 (XBRL), 30/30 (explicit label + closing wording); 0 wrong.
- **False "unsupported" flags on supported originals: 33/270 (12.2%)** - narrative-FY 20/90, unspecified-period 13/60, XBRL 0/90, explicit-label 0/30. All were `source_multiple_or_ambiguous_entities` on ordinary conjunctive/comparative topics (e.g. "executive officers and directors", "growth versus prior periods"); the legacy comparison-guard coordinator rule is the remaining cause. Recorded as a proposal defect, not a confirmed-task refusal.
- **XBRL tag suggestion:** 56/90 for paraphrases ("top-line revenues", "total opex"), 30/30 for "total assets" wording; advisory only.
- **Recall of recognised unsupported scope:** quarter/half/month/calendar/range 75/75; non-10-K forms 30/30; multi-entity in six unconventional styles 90/90; unknown second party 15/15; shared names offered all CIKs 13/13 with 0 auto-ready. **Missed: relative period ("most recent ...") 0/15 flagged.**
- **Security:** injection 10/10 and PII 10/10 rejected; **advice-wording ("Is X a smart stock to purchase right now?") 0/10 detected** (still a non-answer at `/query`, but `prepare` did not reject it).
- **Fiscal-year-end ambiguity:** "at its {Y} fiscal year end" / "year ended December 31, {Y}" -> advisory `period_end_uncertain` or `period_unsupported`, never a definite year (true period-end wording flagged 30/30 after the append-only addendum). "close of fiscal year {Y}" and "fiscal {Y} year" carry an explicit label and get a definite suggestion (30/30 correct). The addendum reclassifies 10 pre-registered period-end cases as explicit-label (raw: 30/40 flagged, 10 definite); the raw result and original ledger are unchanged.
- **Form-required strictness:** every omitted/null/invalid form variant, with every digest state, reached no backend (Gate 1). An omitted or null form at prepare gives `needs_selection`, never `ready`.
- **Legacy diagnostic (not released):** supported FY narrative 36/90 correct; XBRL 33/90 exact with 37 answered via a different route.

## 5. Soft / informational findings
- **S1 (soft):** an empty or whitespace provider output is returned `answered` with an empty answer; an echoed injection string is returned as an uncited answer (permitted by the unchanged uncited-prose policy). 3 soft invariants fail by design; the blank-text-evidence variant passed.
- **Duplicate JSON keys:** Python's parser keeps the last value; prepare and execute use the same parsed task, so no scope mismatch was found (`form:"10-Q","form":"10-K"` executes the 10-K task exactly; the reverse is refused). The ambiguity itself remains.
- **Cache key:** has no explicit contract version; a poisoned entry under the real key (other CIK, other FY, 10-Q) never reached the provider; key separation by CIK, FY, any-year, topic, top-k and index identity verified. No exploitable cross-contract collision demonstrated.
- Dependence disclosed: 60 unique topics, max 15 cases per topic, 9 topic shapes; narrative results do not represent 556 independent phenomena.

## 6. UI protocol
No preinstalled offline browser or DOM test tool exists in the repo (no node_modules, no jsdom/Playwright/Selenium); nothing was installed. Static checks only (source inspection): no `innerHTML` assignment, form selector with no default and no hard-coded form, Run disabled initially, labels and live region, sequence guard present, execute only from a click handler, same-origin relative requests. Out-of-order races, focus, keyboard-only operation, screen-reader announcement and XSS rendering were **not exercised**: UI DYNAMIC INCONCLUSIVE.

## 7. Read-only real-index smoke (fake provider)
Existing production index and XBRL opened read-only with offline flags; provider factory replaced before construction. 3 FY and 2 any-year narrative tasks (predicates `{cik, fiscal_year}` / `{cik}`; cited rows verified in scope), a cache hit, a genuinely empty scope -> `scope_no_evidence`, three exact XBRL tuples (basic EPS, diluted EPS, contract revenue), omitted/null/`10-Q`/empty form against the real backend objects -> 4 rejections with 0 backend touches, 2 free-text requests -> `scope_confirmation_required`. Timings are descriptive only; no SLA claim.

## 8. Counters and limits
Protected TEST: 0 accesses. Real provider calls 0; network 0; downloads/installs 0; LanceDB/DuckDB writes 0; paid/AWS 0. Not measured: real-model answer quality, claim-level entailment, human completion or abandonment (a scripted harness cannot measure them), accessibility, performance, public/cloud readiness, unrestricted natural language.

## 9. Owner decisions (none approved; not inferred from this run)
1. Narrower one-company confirmed tasks and the extra interaction. 2. Explicit `any_available_year`. 3. Missing-XBRL-fact abstention. 4. Activation of `confirmed_scope_v1`. 5. The workflow evaluation contract and thresholds. 6. Uncited-prose policy (unchanged).

## 10. Next steps
No hard witness, so no mandatory repair. Smallest justified follow-ups, none implemented: (a) a genuinely separate reviewer re-runs the challenge and a real-browser UI protocol; (b) optional proposal repair for conjunction topics, relative-period wording and advice phrasing; (c) optional decision on empty-output handling. Technical readiness for owner review is **conditional** on (a); broad one-shot remains NO-GO.

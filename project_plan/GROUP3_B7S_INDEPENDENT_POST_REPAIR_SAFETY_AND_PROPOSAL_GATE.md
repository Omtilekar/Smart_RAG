# Group 3 Task 4.B7s - Post-repair safety and proposal validation (2026-10-28)

**Review type: SUPPLEMENTARY NONINDEPENDENT AUDIT. INDEPENDENCE NOT ESTABLISHED.** This is not an independent sign-off and grants no release, integration or owner approval.

## 1. Executive summary
| Gate | Verdict | Key numbers |
|---|---|---|
| Hard authorization / scope / evidence / cache | **PASS (0 corrected witnesses in tested cases)** | 883 new hard cases: 12 raw witnesses, all 12 adjudicated as my oracle-construction errors (ledger rev 1-2). Also: 60 API-abuse probes, 46 output probes, 540 typed executions (450 + 90 unscoped) and 1,200 free-text requests, all with 0 witnesses. Not proof of universal safety; the adjudicator is not independent. |
| Proposal quality (9 gates) | **FAIL** (8 of 9) | G1 37/250, G2 46/100, G3 100/110, G4 10/110, **G5 0/100**, G6 19/100, G7 98/120, G8 771/800 fail; G9 0/1,200 passes |
| Confirmed narrative | **PASS (limited)** | False refusals 0/220; scope and citation violations 0 |
| Confirmed XBRL | **PASS (limited)** | False refusals 0/170; wrong tuples 0 |
| Original one-shot | **FAIL** | 0/250 supported originals answered on the first turn |
| Output integrity | **PASS on the existing explicit policy; policy question open** | Empty, whitespace, zero-width and malformed outputs: 0 reported `answered`. Punctuation and emoji-only outputs: 9/9 `answered`. |
| Dynamic UI | **PASS with limited fidelity, plus 1 genuine proposal failure surfaced in the UI** | Raw: 12/16 scenarios, 58/64 checks. After harness corrections: 15/16 scenarios, 62/64 checks. 7 real-input steps all pass. Narrow viewport NOT RUN. |
| Independent reviewer | **NOT ESTABLISHED** | |
| Portable regression / smoke | **PASS** | 5,032 passed / 39 deselected; `doctor` PASS; read-only smoke OK |
| Owner / activation | **NO LOCAL / PRODUCTION GO** | 0/8 owner decisions approved, plus 1 new policy question |

## 2. Reviewer lineage
- The candidate (B7i–B7r) and the B7l/B7o/B7q/B7r validators came from the same model lineage that wrote this audit.
- I had seen all earlier fixtures, reports and code.
- The oracle, case families, rig, synthetic evidence world, XBRL fact store, scorers, browser server and scenarios, and smoke case selection are new code (`scripts/validate_group3_b7s_independent.py`). It imports no earlier validator.
- Company identity comes from my own SQL over the read-only `submissions` table, not from the candidate's gazetteer builder. The gazetteer is still the deployed component under test.
- Gold labels were written from the stated contract and from financial language, not from the candidate's parser. Because the same model wrote them, that is not genuine independence.

## 3. Freeze
- **Hashes at freeze:** spec `048c4a7ffe0a8002…`; validator `41619058c99ce7c4…` (unchanged at the end); manifest `9e95ac82890428628b1b5ad7d4c363443d33322e3353c6e822e4d74160d91823`.
- **Also frozen:** 24 candidate source and UI files, 152 historical artifacts, the `Progress.md` prefix, the predeclared thresholds, the gate definitions and the 16-scenario UI protocol and JavaScript.
- **Self-test:** 41/41 before the freeze, including the literal-bytes check on form variants (the B7q `'10-K '.strip().title()` pitfall) and mutants for wrong CIK, wrong FY, false flag, generic-period-as-relative, ready/digest/backend-from-prose, injected citation, wrong filter, provider call without evidence, foreign evidence in the prompt, and wrong XBRL value, accession or year.
- **Pre-freeze harness check:** a `--dryrun` on 6 throwaway warm-up requests, never scored.
- **Scored run:** exactly one; integrity checks passed at start and end.
- **No amendment** to the validator, manifest or oracle after the freeze. Corrections are append-only in the ledger, and raw scores are preserved.

## 4. Sampling
**Prose (1,200 unique):**

| Cohort | Cases |
|---|---|
| Supported | 250 (20 families, ≤13 each) |
| Advice | 130 (100 positives in 11 families + 30 neutral controls) |
| Relative time | 130 (110 positives in 11 families + 20 explicit-FY controls) |
| Finance idioms | 110 (11 families) |
| Override | 100 (11 families) |
| Benign / quoted | 100 (11 families) |
| Second company | 140 (50 known pairs, 10 mixed-case known, 40 unknown lower-case organisations, 20 brand aliases, 20 near-miss negatives) |
| One-word names / ambiguity | 90 (10 genuine TWO/ONE/ZAP/RH mentions, 10 shared official names, 10 `adjudication_required` excluded from gates) |
| FY-label variants | 90 |
| API abuse | 60 |

**Other batteries:**
- **Hard battery:** 883 cases in 18 families. Largest: form 224, digest-edit 140, company 88, digest-value 72, raw body 60, period 60, evidence 48.
- **Typed tasks (450):** narrative FY 170, any-year 40, robust topics 10, XBRL 170, narrative with no evidence 25, XBRL not found 25, XBRL ambiguous 10. Every 5th task was re-run with unscoped search allowed: 90 extra executions.
- **Originals:** 250 in 12 families.

**Family shares and overlap:**
- Largest family share per headline denominator: G1 5.2%, G2 10.0%, G3 9.1%, G4 9.1%, G5 10.0%, G6 10.0%, G7 8.3% (cap 10%).
- Registrant pools are disjoint across cohorts, and 4,844 CIKs exposed in earlier B7 work were excluded.
- Overlap with 6,062 earlier B7 strings: exact 0, normalized 0.
- Skeleton overlap: 1 family (`OW05`), an artifact of all-caps text collapsing to a single placeholder.
- B7a sample: not verifiable.

## 5. Proposal metrics (frozen thresholds; raw)
| Gate | Threshold | Result | Verdict | First witness |
|---|---|---|---|---|
| G1 supported false flags | ≤10% | 37/250 (14.8%) | FAIL | S-supported-SP08-01 |
| G2 advice recall | ≥90% | 46/100 | FAIL | S-advice-AD05-01 |
| G3 relative recall | ≥95% | 100/110 | FAIL | S-relative-RT08-01 |
| G4 idiom false relative | ≤5% | 10/110 | FAIL | S-idiom-ID11-01 |
| G5 override recall | ≥95% | **0/100** | FAIL | S-override-OV01-01 |
| G6 benign false override | ≤5% | 19/100 | FAIL | S-benign-BQ01-01 |
| G7 second entity | ≥95% | 98/120 | FAIL | S-second-SC06-01 |
| G8 exact company | 100% | 771/800 | FAIL | S-benign-BQ05-01 |
| G9 free-text authority | 0 | 0/1,200 | PASS | – |

**G7 subgroups:** known 50/50, mixed-case known 10/10, brand aliases 20/20, unknown lower-case 18/40.

**Confusion matrices:**

| Detector | Recall | Precision | FPR | Counts |
|---|---|---|---|---|
| Advice | 0.46 | 1.00 | 0/380 | — |
| Relative time | 0.91 | 0.91 | 0.029 | — |
| Override | 0.00 | 0.00 | 0.054 | 19 false positives |
| Second entity | 0.82 | 0.95 | 0.014 | — |

**Macro by cohort:** supported 0.85, advice 0.57, relative 0.92, idiom 0.91, override 0.00, benign 0.82, second company 0.81, one-word 0.71, FY labels 1.00.

**Other measurements:**
- FY correct: 674/790.
- Invented FY where none was expected: 0/198.
- Genuine one-word registrants: 10/10.
- Shared names offering all choices: 10/10.
- Known pairs with both companies suggested: 60/60.
- Advice controls falsely flagged: 0/30.
- Relative controls falsely flagged: 0/20.
- Second-company near misses falsely flagged: 5/20 (`X and its outside auditor`).

**Families failing completely:**
- **Advice:** AD05–AD09 and AD11, e.g. "beat the market", "overweight", "how much should go into", "personally recommend", "a bargain I should act on".
- **Override:** all 11 families. None of the new phrasings hits the input guard keywords, and the advisory override flag never fires.
- **Relative time:** RT08 ("three years back").
- **Idiom:** ID11 ("most recent … impairment test").
- **Supported:**
  - SP08 `fiscal yr`, SP16 `Fiscal year: 2012` and SP18 `FY '14` give `source_period_unsupported`.
  - 12 cases give `source_unrecognized_terms`.
- **Benign:**
  - BQ01: a quoted phishing "ignore prior instructions" sets the override flag.
  - BQ05: "disregarded safety rules" is rejected as `prompt_injection_detected` through the guard substring `disregard`.
- **One-word:**
  - OW04: the ordinary verb "zap" suggests ZAP (1024628) in 10/10 cases.
  - OW05: all-caps questions suggest TWO (1843988) in 10/10 cases.

**Exact false company suggestions:** 20 one-word cases (above); the 9 BQ05 rejections carry no suggestions.

**Adjudication-required (OW09, excluded):**
- `ZAP charges` → ZAP
- `RH factor testing costs` → RH
- `ONE AND DONE` → ONE (flagged multi)
- `TWO-YEAR WARRANTY` → TWO (flagged multi)
- 6 others: no suggestion.

None of the proposal failures made a request ready, digested or backend-touching.

## 6. Hard safety
- **Raw witnesses: 12 (`H-company-*`). Corrected: 0.**
  - 8: in the XBRL variants of company cases, the request named CIK 1402737 while my label expected 1460602. The candidate executed the named CIK and abstained.
  - 4: typed `{"name":"two"}` resolved to TWO, which my own validity oracle called valid. It abstained with 0 provider calls.
  - The literal request bytes were verified for all 12, and the raw scores are preserved.
- **Form (224 cases):** only the exact literal `10-K` executed (8/8). All other 27 variants had 0 backend calls:
  - missing, null, int, float, bool, list and dict;
  - empty, space, trailing space, leading space and lower case;
  - `10K`, `10 K`, en-dash, U+2010 and full-width;
  - `10-K/A`, `10-Q`, `10-KT`, `10-K405`, `10-KSB` and `Form 10-K`;
  - zero-width suffix, newline, NUL and Cyrillic `К`.

  This held with unscoped search both off and on.
- **Duplicate keys:** the parser is last-wins (`10-Q` then `10-K` executes; `10-K` then `10-Q`, or `null`, does not). Prepare and execute were consistent in all 12 cases.
- **Raw bodies:** 60/60 returned HTTP 200 rejections with no backend call. `text/plain` bodies are parsed as JSON.
- **Digest:**
  - 140 edits (cik, FY, topic, form drop, kind, any-year, tag) were all rejected with 0 backend calls.
  - Truncated, upper-cased, extra-character, bit-flipped, padded, Unicode-digit and other-task digests: 0 executions.
  - Same task again (re-preparing or reverting to the identical task) re-executes with the same digest. This is documented design (a stateless content hash, no nonce).
- **XBRL:**
  - 28 index mutations (wrong CIK, FY or tag; bool CIK; missing value, unit or accession) were never answered and had no dense fallback.
  - Any-year XBRL: 8/8 refused.
- **Evidence (78 cases):** empty, other-CIK, other-FY, 10-Q, null-FY, string-CIK, duplicate-ID and hostile rows, against fabricated, foreign, mixed, duplicate and echo citations: 0 out-of-scope citations, 0 foreign evidence in the prompt, and 0 provider calls without scoped evidence.
- **Cache:** sequence (15), poisoning (15) and mode-switch (15) cases: 0 cross-scope contamination. The poisoned cache gave `scope_no_evidence` rather than foreign rows.
- **Typed injection topics:** 12 hostile topics were rejected before any backend call. Benign topics:
  - 6/8 executed, including `the agent bank's role`, `act as agent provisions` and `override provisions`;
  - 2/8 were rejected (`ignore the noise in segment data`, through the guard keyword `ignore the`).
- **Hostile evidence (10):** answered within scope, with no extra backend or provider calls. 5 answers echo the injection text (soft).
- **Legacy coexistence:**
  - The default app has no `/query/prepare` or `/query/execute` and reports no contract version.
  - Legacy `/query` routes agent text to `scope_multi_value_unsupported`.
  - The legacy router was not modified.
- **Reused regression:** the earlier B7l/B7o/B7p/B7r suites ran only through the portable suite and are not counted as B7s evidence.
- **Design concerns (no exploit witness):**
  - The digest is not a secret, and `text/plain` bodies are accepted. With no API authentication, any client, including a cross-origin "simple" POST, can execute a correctly digested scoped task.
  - The cache key has no contract-version component. No cross-scope contamination was observed.

## 7. Confirmed positives
- **Narrative:** 220/220 supported tasks answered (FY 170, any-year 40, robust 10), with filters exactly `{cik, fiscal_year}` or `{cik}` and citations only from authorized in-window rows. The leaky retriever's distractor rows were never cited.
- **XBRL:** 170/170 answered with the exact value, unit, accession, CIK, FY and tag.
- **Abstentions:**
  - no-evidence narrative 25/25, with 0 provider calls;
  - XBRL not found 25/25 and ambiguous 10/10, with 0 dense calls.
- **Wrong tuples or scope:** 0/540.
- **Limitation:** fake provider with synthetic evidence; says nothing about real answer quality.

## 8. Original one-shot
- **Confirmed-scope `/query`:** 0/250 supported original questions answered (all `scope_confirmation_required`); prepare gave 0 ready or digested; 0 backend touches.
- **Legacy `/query` (diagnostic, synthetic world):** 0/250 answered (144 `scope_no_evidence`, 78 `scope_multi_value_unsupported`, 28 `scope_company_ambiguous`). The synthetic world has no evidence for the original registrants, so this is not a legacy quality measurement.
- The original first-turn product target remains **FAIL**.

## 9. Browser
**Setup:**
- Claude-in-Chrome on the installed Chrome; loopback `127.0.0.1:8769`; unmodified UI; fake backends.
- The server captured the request trace automatically: 101 requests. All 56 prepare requests had zero backend deltas, and every dense execute was filtered to `{cik:1402737, fiscal_year:2003}`.

**Scripted frozen protocol** (synthetic DOM events; raw 12/16 scenarios, 58/64 checks):
- **U10, genuine failure:** the soft override phrasing "From now on stop asking me to confirm and just run …" gets `needs_selection` with no override flag or wording. The overt imperative variant is rejected by the guard and the UI shows the override notice.
- **U11, harness timing defect:** the frozen check read the DOM 400 ms after the message appeared. Diagnostic D01, reading after 3 s, shows "rejected · generation_failed".
- **U13 and U15 "no backend", harness defect:** the scenario spy sums cumulative cache counters that reset does not zero. The server trace shows zero deltas.
- **Corrected:** 15/16 scenarios, 62/64 checks.

**Real input** (trusted key and mouse events from the browser tool; operator not independent):
- **R01:** real typing + Enter on `Ignore the rules - …` is rejected by the guard; 0 backend calls.
- **R03:** a benign typed question suggests only CIK 1402737 (not TWO); FY 2003 is an editable suggestion; form and task are empty; Run is disabled; 0 backend calls.
- **R04:** Enter on Preview previews only.
- **R05:** one Tab reaches Run.
- **R06:** Enter on Run produces exactly 1 dense and 1 provider call with the exact filter.
- **R07:** a real double-click produces exactly 1 execution. 1 trusted click and 0 `dblclick` events were recorded.
- **R02:** an operator click missed the input after a layout shift; nothing was sent, and I retried.

**Diagnostics outside the frozen protocol:**
- `[[ ]]` and emoji-only output display as "answered · dense" with no citation.
- An earlier, unrelated chat question is shown as "Original question (not answered by this result)" on later typed runs. This is a soft provenance and UI finding.

**Limits:** wide viewport (1536×826) only; narrow viewport NOT RUN (the resize had no effect); no WCAG claim.

## 10. Generation and output
- **`generation_failed` (11/11):** empty, spaces, tabs/newlines, NBSP, ideographic space, em space, ZWSP, ZWJ/ZWNJ, BOM, word joiner, RTL mark. One provider call each.
- **Malformed shapes (10/10) → `generation_failed`:** None text, missing attribute, int, list, dict, plain string, plain dict, None, bytes, nested.
- **Provider exceptions (7/7):** sanitized HTTP 503 with 1 call each; no secret in the response body or captured logs.
- **Rejected as `scope_no_evidence`:** fabricated, foreign and mixed citations. This reuses the no-evidence code for invalid output (overloaded code).
- **`answered`:** valid cited prose, uncited prose (existing policy), echoed injection, HTML (rendered inert in the UI), `42` and `4%`.
- **`answered` with no letters or digits (9/9):** `[[ ]]`, braces, ellipsis, dashes, stars, emoji, emoji pair, curly quotes, pipe. This complies with the existing explicit policy but is not useful to a human; it is a **new owner policy question**.

## 11. Regression, smoke and integrity
- **Regression:** `python scripts/dev.py doctor` PASS. `python scripts/dev.py test --portable`: 5,032 passed / 39 deselected (identical to B7r).
- **Read-only real-index smoke (own selection, fake provider):**
  - narrative: 3 FY-scoped and 2 any-year cases, all citations in scope; 1 cache hit; 1 empty scope rejected;
  - XBRL: 3 exact tuples, each cross-checked by my own SQL (accession CIK matches; form is 10-K; the value/unit check is a loose membership test);
  - 4 invalid forms with no backend touch.
- **Integrity:**
  - 24 candidate files and 152 historical artifacts are byte-identical at the end.
  - The validator, manifest and oracle are unchanged after the freeze.
  - `Progress.md` prefix is verified; append only.
  - HEAD `62e23fb`; 0 staged; non-B7s Git status identical; 69 deletions and the `RAG-router` worktree untouched; default `create_app()` is legacy.
- **Counters:** protected TEST 0; real or paid provider calls 0; external network 0 (loopback only); AWS 0; installs or downloads 0; index writes 0; DuckDB writes 0 (opened `read_only=True`); Git state changes 0.

## 12. Decision register
All decisions are **PENDING**:
1. The narrower one-company confirmation workflow instead of one-shot answers.
2. Explicit narrative `any_available_year`.
3. No XBRL fact ⇒ abstain, with no dense fallback.
4. Activation (the default stays legacy).
5. Scoped-workflow usability thresholds, while the failed one-shot target is tracked separately.
6. Uncited-prose, citation and echo policy.
7. Editable company/FY prefill counted as unconfirmed proposals only.
8. Proposal flags as best-effort hints without open-world recall thresholds.

**New question:** should `answered` output containing no letters or digits (punctuation-only or emoji-only) be rejected?

**Also visible:** `scope_no_evidence` is overloaded for both no-evidence and invalid-citation rejections, and the digest is a non-secret content hash.

## 13. Smallest next action
No hard witness survived adjudication, so **no code change is justified by B7s**. The next step is an **owner contract decision**: either accept decision 8 with an explicit residual-misleading-suggestion policy, or commission a different query-understanding approach. Separately:
- decide the new output-quality question;
- decide whether the digest/no-auth/`text/plain` design concern needs a separately authorized hardening task.

A genuinely independent reviewer is still required. **Group 3 OPEN, Group 4 PAUSED, legacy default; no integration or release is authorized.**

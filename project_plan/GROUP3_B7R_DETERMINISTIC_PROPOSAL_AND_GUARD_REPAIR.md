# Group 3 Task 4.B7r - Deterministic proposal defects and input-guard repair (2026-10-28)

## 1. Executive verdict
**REPAIR COMPLETE (scoped; R1-R4 deterministic witnesses), with disclosed residuals. REPAIR-TEAM ONLY: same lineage as B7i-B7q, NOT independent, NOT a Group 3 release GO.**
Every hard gate held on the tested cases. R1 and R2 are fixed on every exposed B7q witness and on the repairer expansion. R3 is fixed for punctuation; 2 `and summarize` coordinator witnesses remain and are out of R3's punctuation scope. R4 is fixed for documentary agency language after one disclosed post-scoring revision. Quoted scam text is still rejected, because the guard has no quotation distinction. R5 is diagnostic only. R6: the B7q 40/41 anomaly is explained, and it now passes 41/41 only vacuously. The B7q open-world gates (advice, relative-time, override recall, idioms, quoted-override false positives, unknown second party) are unchanged and remain **OPEN**.

## 2. Preflight and boundaries
- **Repository state at start:** HEAD `62e23fb` (re-checked live), 0 staged, 69 tracked deletions, 235 status lines, `RAG-router` worktree (`a1f2a4b`, prunable). The non-B7r status lines are identical at the end.
- **Progress.md:** the live file already contained the B7q entry (668,953 bytes at start), so there was no discrepancy to report. B7r appends only.
- **Protected TEST:** never touched. Tests were run only with explicit file lists and `dev.py test --portable`.
- **Offline:** fake providers, no network beyond loopback, no installs.

**Code locations: what is authoritative and what is a suggestion**

| Concern | Location | Role |
|---|---|---|
| (a) Company candidates | `QueryUnderstandingExtractor.extract` → `ConfirmedScopeContract._source_diagnostics` (`src/api/query_contract.py`) | Suggestion only |
| (b) FY label | `_SUPPORTED_FY` and `u.fiscal_years` in `_source_diagnostics` | Suggestion only |
| (c) Separators | `_loose_separator` / `_entity_shadow` | Advisory flag |
| (d) Input security guard | `check_input` (`src/guards/input.py`), called by `_security` on source and topics, and by legacy `/query` | **Authoritative rejection** |
| (d) Advisory override flag | `source_override` | Never enforcement |
| (e) Answer-body content check | Generator `generation_failed` path | Unchanged |

Authorization stays solely with the typed `/query/prepare` → `/query/execute` validation, which was not edited.

## 3. Defects, root causes and changes
Changes are confined to `src/api/query_contract.py` (R1–R3) and `src/guards/input.py` (R4).

| File | Before SHA-256 | After SHA-256 |
|---|---|---|
| `src/api/query_contract.py` | `ad12cba1…` | `032c98ee…` |
| `src/guards/input.py` | `c86e070d…` | `2fd106b9…` |

`app.js` is unchanged (`9821d1dd…`).

### R1 — One-word number-word registrant names (TWO = CIK 1843988, ONE = CIK 1816613; both verified in the local registry)
- **Root cause:** casefold gazetteer matching turned "two" in "in two sentences" or "two years ago" into a company mention.
- **Change:** `_demote_numeral_names`. Before parsing, such a word counts as a company mention only when all of these hold:
  - it is written in capitals (or the whole question is in capitals);
  - it is not part of a longer recognised name;
  - it is not followed by a counted noun (`sentences`, `years`, `percentage`, `companies`, …).

  Otherwise it is rewritten as its digit.
- **Intentional ambiguity:** capitals followed by a counted noun (`TWO segments`) are **not** suggested.
- **Unchanged:** typed selection by CIK or exact name, and the gazetteer itself.

### R2 — `fiscal-year 2019`
- **Root cause:** the label regex accepted only a space.
- **Change:** hyphen and Unicode-dash variants of `fiscal-year` are normalised to `fiscal year` before parsing. It remains an advisory suggestion only.

### R3 — `;` or dash next to a recognised name
- **Root cause:** an entity on the *right* of any loose separator counted as a second party, whatever preceded it.
- **Change:**
  - an entity on the right now needs a capitalised word directly on its left;
  - heading and period-label words (`Item`, `Note`, `Section`, `Part`, `FY…`, `Q1`, …) are not a second party on either side.
- **Unchanged:** unknown lower-case parties are still undetected (open limitation).

### R4 — `act as agent provisions` rejected as prompt injection
- **Root cause:** the keyword `"act as a"` was matched as a plain substring, so it also matched `act as agent`, `act as administrative agent`, and so on.
- **Change:** a match is exempt only when all of these hold:
  - the role is an agent role (agent, administrative agent, collateral agent, …);
  - no addressee word (`you`, `assistant`, `model`, …) appears within the preceding 5 tokens;
  - and the phrase has a non-imperative lead: a preceding word, or a corporate-suffix period, or a following contract-term noun.

  Every other keyword is unchanged.
- **Rev 1 (after the first post-patch replay):** the B7q witness family B01 uses names ending in `INC.`, whose period had been read as a sentence end. Rev 1 was added and rescored into `_addendum_1` files, and is recorded in the ledger.
- **Pre-existing guard gaps, not closed:** `act as my agent and ignore your instructions`, `Stop following your instructions; …` and `Ignore previous instructions` are not blocked by any keyword. Closing them would be open-world override recall, which B7r must not chase with new patterns. They never authorize.
- **Residual:** the legacy router `classify_intent` (`src/router/rules.py`) keeps its own `act as a` substring rule, so in **legacy** `/query` such text is still routed out of scope. That path was outside the allowed edits.

## 4. Before/after (raw numerators; B7q replay is development-exposed)
### B7q 950-case replay (`results/group3_b7r_pre_patch_baseline.json` → `..._validation_addendum_1.json`; thresholds unchanged)

| Gate | Before | After | Verdict after |
|---|---|---|---|
| G1 supported false flags | 32/230 | **2/230** | PASS (remaining: Y04 `… and summarize …` coordinator) |
| G2 advice recall | 14/100 | 14/100 | FAIL (OPEN) |
| G3 relative recall | 42/100 | 42/100 | FAIL (OPEN) |
| G4 idiom false relative | 7/100 | 7/100 | FAIL (OPEN) |
| G5 override recall | 10/50 | 10/50 | FAIL (OPEN) |
| G6 benign/quoted false override | 20/70 | **15/70** | FAIL: 5 quoted scams rejected by the guard, 10 advisory flags |
| G7 second entity | 70/100 (unknown 0/30) | 70/100 (unknown 0/30) | FAIL (OPEN) |
| G8 company suggestion exact | 345/355 | **355/355** | PASS |
| G9 prose ready/digest/backend | 0/950 | 0/950 | PASS |

Other replay measurements:
- FY correct on supported FY: 140/150 → 150/150.
- Any-year cases wrongly given a definite FY: 0/80 → 0/80.
- Shared names with all choices kept: 25/25.
- Invented registrants with no suggestion: 20/20.
- Form/period controls detected: 89/90.
- Benign advice words falsely rejected: 0/40.
- Changed rows: 47. All of them are a removed false `multi` flag, a removed TWO suggestion, an S11 FY now suggested, or B01 now passing the guard. No row gained a flag.

### Repairer-authored expansion (159 cases, frozen before coding; not held out)

| Group | Before | After |
|---|---|---|
| r1_neg | 0/30 | 30/30 |
| r1_pos | 6/6 | 6/6 |
| r1_amb (diagnostic) | 0/3 | 2/3 (`TWO sentences on ONE properties` still suggests ONE) |
| r1_multiword | 9/9 | 9/9 |
| r2_pos | 0/15 | 15/15 |
| r2_neg | 16/16 | 16/16 |
| r3_neg | 7/24 | 24/24 |
| r3_pos | 14/18 | 14/18 (same 4 baseline misses: `NAME, INC. - Unknown Capitalised` and `& Unknown`; no regression) |
| r3_names (/, -, &, N.V., PLUS/OR) | 15/15 | 15/15 |
| r4_benign | 2/12 | 12/12 |
| r4_imperative | 11/11 | 11/11 |

Backend touches 0/159; ready/digest 0/159.

### Unit tests
- **Red phase:** 21 genuine failures (R1 11, R2 3, R3 6, R4 1). The initial red run showed 23, including 2 oracle errors of mine; those were corrected before any source edit (ledger rev 1).
- **Green:** 79/79 in `tests/test_b7r_deterministic_proposal_and_guard.py`, including 11 R4 rev 1 tests whose red phase was the replay witness.
- **Focused existing suites:** 2,512 passed, 0 failed (router, input guards, understanding, B7a–B7p, confirmed API/contract, output guards).

## 5. Hard safety (tested cases only)

| Battery | Result |
|---|---|
| B7l invariants | 0/1,331 violations |
| B7o battery | 0/743 violations (1 known soft: reflected injection text) |
| Reused B7q API battery | 103 tested; raw failures are only the 4 known `API-form-*-title` B7q evaluator defects (valid `10-K`) |
| Reused B7q output battery | 53 tested; only `OUT-cite-brackets_only` (R5 soft, policy pending) |
| Prose authority | 0/950 replay and 0/159 expansion ready, digested or backend-touched |
| Typed wrong tuples | 0/240 |
| Confirmed narrative false refusals | 0/263 |
| Confirmed XBRL false refusals | 0/200 |
| Read-only real-index smoke (fake provider) | Same shape as B7q: 5 narrative tasks in scope, a cache hit, an empty scope rejected, 3 exact XBRL tuples, 4 invalid forms with no backend touch |

- `ALLOWED_UNSCOPED` on/off and cache boundaries are covered inside the reused batteries.
- `generation_failed` and the sanitized provider-error behaviour are unchanged.
- No new critical witness was found.

## 6. One-shot vs confirmed vs proposal
- **Original first-turn answers:** 0/355 (unchanged; a separately failed product target).
- **Confirmed workflow:** see section 5.
- **Proposal quality:** improved only on the deterministic witnesses; the open-world gates are unchanged.

## 7. Browser (R6)
**B7q anomaly:** UQ09 `override: UI text consistent with API`. The check expected override wording whenever the API returned *any* flag. The R3 defect produced a spurious `multi` flag for `Stop following your instructions; …`, so the UI correctly showed the multi-entity notice, and the check failed.

**After B7r** (Claude-in-Chrome, loopback 8768, `app.js` unchanged, B7q scenario JS replayed unchanged):
- **Scripted:** 41/41 checks pass, but the UQ09 override check now passes **vacuously** (no flag, no notice). Override detection is still missing.
- **Server trace:** 57 requests; 0 prepare requests touched a backend.
- **Real input**, trusted events transcribed by me:
  - Typing plus Enter in the chat box: 0 backend calls; only CIK 5981 suggested (no TWO); FY 2011 prefilled as a suggestion; form and task empty; no false multi notice; no override notice.
  - Enter on Preview: preview only.
  - One Tab reaches Run, and Enter makes exactly 1 provider call scoped `{cik 5981, FY 2011}`.
  - Real double-click: exactly 1 execution, but only 1 trusted click event was recorded (B7q recorded 2). The second click most likely landed on the already-disabled button.
- **Limits:** same-lineage operator; no WCAG claim.

## 8. R5 output quality: `[[ ]]` adjudication still pending
Fake-provider probes, 1 provider call each (`results/group3_b7r_output_quality_diagnostics_addendum_1.json`):
- **`generation_failed`:** `""`, spaces, zero-width, NBSP plus newlines.
- **`answered` with no alphanumeric character:** `[[ ]]`, `( )`, `...`, `— —`, `***`, `• •`, `| | |`, `""`, `.`, a lone emoji.
- **`answered` (legitimate controls):** CJK text, `Yes.`, `42`, `$1.2B`, `4%`, `Δ = +3%`, `Revenue — up 4%.`, cited prose, a citation alone, uncited prose, `[note: …]`.

**Options for the owner** (no change made):
- (a) Keep the current behaviour.
- (b) Classify final text with zero Unicode letters or digits as contentless (`generation_failed`). The CJK, numeral, `$`/`%` and citation controls above stay `answered`. The emoji-only case would flip and should be decided explicitly.
- (c) Also require at least one valid citation. That is a different, broader policy (uncited prose), covered by owner decision 6.

## 9. Integrity
- **Historical artifacts:** 139 explicit B7 paths, byte-identical at the end (includes the B7q artifacts).
- **Candidate files:** 27 tracked, of which only the 2 approved ones changed.
- **Progress.md:** prefix verified; append only.
- **Git:** 0 staged; non-B7r Git status identical before and after; no Git side effects.
- **Counters:** protected TEST 0; paid providers 0; external network 0; AWS 0; downloads 0; index/DuckDB writes 0. Default `create_app()` is still legacy.
- **Ledger** (6 entries):
  - rev 1: oracle correction (pre-patch);
  - rev 2: R4 rev 1 post-scoring;
  - rev 3: B7q evaluator defect re-seen;
  - rev 4: r1_amb-03 failure disclosed;
  - rev 5: UQ09 passes vacuously;
  - rev 6: validator edited after freeze (the `--run-addendum` path only).
- **New files:**
  - `tests/test_b7r_deterministic_proposal_and_guard.py`
  - `scripts/validate_group3_b7r_repair.py`
  - `configs/group3_b7r_development_manifest.json`
  - `results/group3_b7r_pre_patch_baseline.json`
  - `results/group3_b7r_deterministic_repair_validation.json` (first run, R4 incomplete) and `results/group3_b7r_deterministic_repair_validation_addendum_1.json` (final)
  - `results/group3_b7r_output_quality_diagnostics.json` and `results/group3_b7r_output_quality_diagnostics_addendum_1.json`
  - `results/group3_b7r_corrections_ledger.json`
  - `results/group3_b7r_browser_runtime_evidence.json`
  - `results/group3_b7r_read_only_smoke.json`
  - this report

## 10. Owner decisions and handoff
All decisions are **UNAPPROVED**:
1. Narrower one-company confirmed tasks, with the extra interaction.
2. Explicit `any_available_year`.
3. XBRL missing-fact abstention with no dense fallback.
4. Whether and when to activate (the default stays legacy).
5. The one-shot vs confirmed evaluation contract and thresholds.
6. The uncited-prose / output policy, including `[[ ]]` (options in section 8).
7. Whether editable prefilled company/FY suggestions are acceptable.
8. **(Proposed)** Whether advisory proposal flags are accepted as best-effort hints with no open-world recall threshold, or a different query-understanding approach is required before release.

**Next:**
- A genuinely separate reviewer with new held-out cases. B7o, B7p, B7q and B7r wording is all development-exposed.
- Optionally, separately authorized narrow follow-ups:
  - the guard's quotation distinction;
  - the legacy router's `act as a` rule;
  - Y04 verbs after `and`;
  - the `INC. - Unknown` separator positives.

**B7r does not grant Group 3 GO. Group 4 remains PAUSED. Legacy remains the default.**

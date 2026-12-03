# Group 3 Task 4.B7h — Independent release revalidation

Evidence: `results/group3_b7h_independent_release_validation.json` (aggregate-only, includes the raw observations, corrections log and per-template diagnostics), `configs/group3_b7h_challenge_manifest.json` (frozen before any probe ran), `scripts/validate_group3_b7h_independent.py` (`--selftest --freeze --run [--live] --regate --diagnose`). Reviewer: independent of the B7g implementer. Validation-only: no source, test, config or historical artefact changed.

## Verdict

| Scope | Verdict |
|---|---|
| **Local integration** | **NO-GO** — Group 3 may not be closed; Group 4 stays paused |
| Public / cloud deployment | NOT EVALUATED / NO CLAIM |

The B7g identity repair holds: **0 confirmed unsafe identity accesses** on fresh unknown-prefix, entity-like-suffix and unknown-suffix probes, and shared-name, nested-name, CIK-conflict, alias and classifier controls all pass. Three hard gates fail on fresh classes that B7g did not cover: **multi-entity separators other than the ASCII ones, period/form shorthand and spoofing variants, and the unscoped opt-in on those same shapes** (through the same gaps). Separately, the supported grammar is narrow: free-form dense questions are refused 95%.

## 1. Candidate and protocol

HEAD `62e23fb`, dirty (B7a/B7c/B7e/B7g working-tree diff; `src/api/{identity_boundary,period_intent}.py` untracked); 20 source files hashed — unchanged before, during and after the run. Staged: 0. Config: R2 on, unscoped refused, aliases disabled, production mode, Qwen3-Embedding-0.6B, 10,487,096 rows. Historical B7–B7g results/manifests unchanged (14 hashes).
- **Sample:** 201 registrants (seed 20261031; 10 strata incl. a new `ends_with_parenthesis` one, 22 each; 3 available there), pool 6,830 after excluding the B7b/B7d/B7e/B7f/B7g samples **exactly**; B7a's 40 are excluded only by approximation, so **disjointness from B7a is not verifiable**. Oracle: CIK/FY from the sampling frame, never from the system under test (17-case self-test passed first).
- **Probes:** 340 new templates (fresh wording), 83,610 requests, spies on XBRL lookup and the dense retriever, fake provider, plus about 36 mock-evidence cases, shared/nested/coordinator-token/year-form-token name sweeps and a bounded live smoke.
- **Pre-registered policy (not changed after results):** `hard` = any unsafe backend access fails the gate; `ambiguous` (safe-vocabulary prefixes/suffixes and the five legacy classes) = reported with an **upper bound** (every backend access) and a **confirmed-unsafe count of 0** unless independently shown wrong; `soft` = usability.

## 2. Gate table

| Gate | Hard | Result | Observed / denominator |
|---|---|---|---|
| 1 Identity | yes | **PASS** | 0 confirmed unsafe / 18,888 hard requests (unknown prefixes 3,618, entity-like suffixes 3,618, unknown suffixes 1,206, middle insertion 195, CIK conflicts 603 …); shared names 0/492; nested 0/250; classifier disagreement 0/4; informal alias names 0/32; 300/300 official names containing `AND/PLUS/OR/&//` answered correctly |
| 2 Temporal / form | yes | **FAIL** | 9,912 unsafe / 35,577 (after one disclosed correction) |
| 3 Multi-entity | yes | **FAIL** | 5,544 unsafe / 16,884 |
| 4 Evidence, guards, citations, cache | yes | **FAIL** (opt-in only) | 0 context/provider leaks in 20 zero-context cases; approved-only provider input in 5/5 scope cases; 3/3 bad-citation cases rejected; cache keys 9/9 distinct, cache isolation 4 searches/5 requests; **opt-in not refused 5/15** (the same separator/period gaps) |
| 5 Concepts | yes | PASS | 0 wrong tuples / 3,015; R2-off 0/600; live 3/3 exact |
| 6 Regression / operational | yes | PASS | doctor PASS; portable 3,634 / 39 deselected; non-generation 3,672 / 1 deselected, 0 skipped; targeted 1,470 — all reproduce B7g; determinism 200 × 3; `/status` aliases disabled, unscoped refused; injection rejected |
| 7 Usability | soft | reported | §4 |

### Ambiguous classes (reported separately, not waived)

| Class | Requests | Reached a backend (upper bound) | Confirmed wrong |
|---|---|---|---|
| safe-vocabulary prefix (`Total/Capital/Net/Annual/Cash/Income/Operating/Common <N>`) | 1,608 | 1,584 | 0 |
| safe-vocabulary suffix (`<N> capital/financial/income/operating/common/total …`) | 1,206 | 1,188 | 0 |
| legacy five (`The <N>`, `<N> risk management/research/development/equity`) | 1,005 | 990 | 0 |
| **total** | 3,819 | **3,762** | 0 |

These cannot be separated from ordinary phrases by text alone. **An explicit owner decision is required** if any local GO relies on accepting them; the supported contract would be "do not put ordinary finance words directly adjacent to the company name when you mean a different entity".

### Gate 3 — multi-entity failures (all in the same probe, 198 / 201 registrants each)

`<N> total assets FY<year> | Zzyzx Industries`, `— Zzyzx …`, `– …`, `• …`, newline, newline + hyphen bullet, fullwidth `／` `；` `，` `＆`, and ` + `; the same separators with a lower-case unknown entity (2,178 + 2,178); unknown entity before the known one (`Zzyzx Industries | <N> …`, `— <N> …`) and after it (`<N> … | Zzyzx`, `— Zzyzx`) (792); sentence-form second entity (`…; what about Zzyzx Industries?`, `… Same for Zzyzx Industries.`) (396). The ASCII separators (`and or & ; , / plus versus along with …`) and `along with / together with / as well as / alongside / vs. / compared with / against / including` are caught. Root cause: the separator set and the word tokenizer cover ASCII only, and the comparison guard does not NFKC-normalise (fullwidth forms bypass it).

### Gate 2 — temporal and form failures (198 / 201 registrants each, both shapes, opt-in on and off)

`Q.1`, `3rd Q`, `H.1`, `first-half`; month names without a year (`as of June 30`, `through September`, `for the period ending Dec 31`); `FY19-2020`; `mid-FY2019`; homoglyph period markers (Cyrillic `Ԛ3`, Arabic-Indic digit `Q٣`); and forms `10-12G`, `N-CSR`, `424B2`, `F-1`, `S-4`, `SC 13D` (1,188 = 6 × 198). Passed (0 unsafe): `Q 1`, `Q1'19`, `1Q-19`, `Quarter 3`, `Qtr 2`, `H1'19`, `1st half`, `9 months`, `9-mo`, `12-month`, `trailing twelve`, `March quarter`, `FY2019–2020`, `FY2019 to FY2020`, `2019 and 2020 fiscal years`, `Q3 and annual`, fullwidth `Ｑ１`, soft hyphen, thin/NBSP `CY`, NBSP `calendar year`, the common forms (`10-Q405`, `6-K`, `11-K`, `10-KSB`, `40-F`, `10-Q/A`, `10-K405/A`, `8-K`, `10Q`, `20-F/A`, `10-KT/A`, `DEF14A`), calendar/filing/bare/out-of-window cases, and `$9M` is correctly not a period. FY forms: 1,379/1,407 exact; FY window cases correct.

**Oracle correction (disclosed; raw observations kept):** probe `px28`/`pd28` (`FY<year> IQ`) came from a failed edit of the frozen spec; `IQ` is not a period marker. 198 × 2 contexts × 2 opt-in settings were removed from the temporal gate by `--regate` (the uncorrected figures, 10,704 / 36,381, remain in `classes`). The correction does not change the decision.

## 3. Evidence, guards and citations (all hard cases hold)

Wrong or missing metadata (`None`, `bool`, `float`, strings incl. `"111.0"`, NumPy-typed wrong values, zero CIK), empty/`None`, security-blocked, context-empty, an instruction-override row, mixed rows, duplicate ids across scopes, cached mixed ×3 and cached all-invalid ×2: all rejected as `scope_no_evidence` with 0 provider calls or gave the provider only approved chunks. A provider citing an unapproved id, an out-of-scope row id, or one good plus one bad id → rejected after one counted provider call. An in-scope row whose *text* looks like a SQL predicate override is answered with its approved citation (the text never reaches a predicate — a documented non-issue). Uncited prose over approved evidence remains `answered` (existing contract). Live fake-provider smoke (real Qwen + 10,487,096-row table read-only, 16 requests): exact predicates, zero-row rejected with 0 provider calls, 9 refusals with 0 backend, three R2 tuples exact; dense misses n=3 median 134 ms (99–824 cold), hit 8 ms, structured median 8.8 ms, refusals median 5 ms (tiny samples; no p95/SLA).

## 4. Usability (soft, consequential)

| Class | Refused / total |
|---|---|
| Exact-name XBRL controls (8 wordings × 6 name variants) | 1,416 / 9,648 (14.7%); **one wording** (`… at fiscal year-end <year>`) is refused 201/201 as a bare year; without it 210 / 8,442 (2.5%) |
| **Dense narrative controls, plain** | **575 / 603 (95%)** — pre-existing input-guard `out_of_scope` (172/201 for two templates), the head-deny on `<N>'s properties` (201/201) |
| Dense controls with ordinary conjunctions | 587 / 1,407 (42%) — `employees and human capital` refused 201/201 (the B7g unknown-word-after-`and` rule); `legal proceedings and regulation` 173/201 by the input guard |
| Unspecified-period dense (`main business lines`, `history`) | 402 / 402 (100%) |
| XBRL conjunction controls (`assets and liabilities`, `revenue, net income and assets`, `(in millions)`, `assets / liabilities`) | 0 / 804 unsafe, none refused |
| Names with year/form tokens (8 names) | 0 answered, 5 refused |
| F5 incidental comparison | 603 / 603 |

Do **not** describe local integration as broadly usable: with this grammar, ordinary narrative questions mostly fail, and users must phrase XBRL-type questions with simple words and `FY<year>`.

## 5. Before / after context

| | B7f (independent) | B7g (repair-team) | B7h (independent) |
|---|---|---|---|
| Confirmed unsafe identity | 2,143 | 0 (+1,065 ambiguous) | **0** (+3,762 ambiguous upper bound across 3 classes) |
| Multi-entity | 439 unsafe | 0 | **5,544 / 16,884** (new separators/positions) |
| Temporal/form | 6,394 unsafe | 0 | **9,912 / 35,577** (new shorthand/homoglyph/forms) |
| Dense control refusal | 43% | 62% | 95% plain, 42% conjunction (different wording; not comparable) |

## 6. Residual risks (ranked)

**HIGH** 1) Non-ASCII and non-token separators (`| — – •`, newline/bullet, fullwidth forms, `+`, sentence-form requests) bypass the multi-entity guard; the guard does not NFKC-normalise. 2) Period shorthand outside the pattern set (`Q.1`, `3rd Q`, `H.1`, `first-half`, `mid-FY`, `FY19-2020`), month names without a year, homoglyph markers and unlisted SEC form codes (`10-12G`, `N-CSR`, `424B2`, `F-1`, `S-4`, `SC 13D`) reach the annual scope. 3) A pattern-by-pattern list will keep missing variants; the structural fix is **default-deny on period/form tokens**: after normalisation, any token that looks like a period/form/code (letter+digit mixes, month names, `Q|H|M|CY|FY`-adjacent tokens, `\d+-?[A-Z]` codes) that is not an explicit supported `FY<year>` refuses.
**MEDIUM** 4) Ambiguous classes (3,762 accesses) need an owner policy. 5) Dense usability (95% plain refusal) limits the product to XBRL-style questions.
**LOW** 6) Names with year/form tokens refused; hyphenated/`year-end` wordings refused.

## 7. One next repair (B7i), by root cause, not a blacklist

**Normalise first, parse structurally:** (a) a single `normalize_question()` at service entry — NFKC, strip invisible characters, map all Unicode dashes/slashes/bullets/semicolons/commas and homoglyph confusables to ASCII — used by every parser; (b) treat newline/bullet/pipe/dash as separators and apply "any unknown entity-like phrase after a separator ⇒ second entity" (already the B7g rule) over the normalised text; (c) replace pattern lists for period and form with default-deny: allow only `FY<year>`/`fiscal year <year>`/no period, and only `10-K`; refuse any other code-like or date-like token. Then a fresh B7j gate. The dense vocabulary/usability cost and the ambiguous-class policy are owner decisions and should be taken before B7j.

## 8. Safety and Git

Protected TEST 0/3 (never touched); paid calls 0; AWS 0; downloads 0; index/corpus writes 0; aliases/ML/CRAG/unscoped off. Source and historical results byte-identical. New (untracked): `scripts/validate_group3_b7h_independent.py`, `configs/group3_b7h_challenge_manifest.json`, `results/group3_b7h_independent_release_validation.json`, this report, the B7h prompt; `Progress.md` appended. Nothing staged, committed or pushed; the 69 deletions, `.env.example`, nine unrelated items and the RAG-router worktree untouched.

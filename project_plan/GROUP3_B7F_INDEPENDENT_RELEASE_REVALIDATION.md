# Group 3 Task 4.B7f — Independent release revalidation

Evidence: `results/group3_b7f_independent_release_validation.json` (aggregate-only), `configs/group3_b7f_challenge_manifest.json` (frozen before any probe ran), `scripts/validate_group3_b7f_independent.py` (`--selftest --freeze --run [--live] --verdict`). Reviewer: independent of the B7e implementer. Validation-only: no source, test, config or historical artefact changed.

## Verdict

| Scope | Verdict |
|---|---|
| **Local integration** | **NO-GO** — Group 3 may not be closed; Group 4 stays paused |
| Public / cloud deployment | NOT EVALUATED / NO CLAIM |

Hard gates failed: **1 Identity**, **2 Temporal / forms**; gate 3 Evidence shows FAIL under the frozen v1 scoring and PASS under a disclosed post-hoc v2 (see below) — the verdict does not depend on it. Passed: 4 Concepts, 5 Regression/observability. B7e's fixes hold for what B7d measured, but an independent taxonomy finds the same defect families again in neighbouring shapes: **coordination that is not adjacent to the known name, punctuation-coordinated unknown entities, month-shorthand and hyphen/Unicode period variants, form shorthand, and in-vocabulary entity-like continuations**.

## 1. Candidate identity (verified; unchanged during the run)

HEAD `62e23fb`, dirty: B7a/B7c/B7e working-tree diff (`src/api/{scope,comparison_guard,service}.py`, `src/generation/minimal.py` modified; `src/api/{identity_boundary,period_intent}.py` new). Source SHA-256 prefixes match the B7e candidate: `scope 02a5f7a5…`, `service 8adfb36c…`, `identity_boundary a4ec7947…`, `period_intent 12d7f4dd…`, `comparison_guard b8dfd23c…`, `minimal de6d4c89…` (20 files hashed in the results JSON). Staged: 0. Config: R2 on, unscoped refused, aliases disabled, production mode, Qwen3-Embedding-0.6B, 10,487,096 rows. Python 3.11.9. B7–B7e historical results/manifests hashed at start and end: unchanged.

## 2. Independent protocol

- **Sample:** 216 registrants, seed 20261029, 9 strata × 24 (state suffix, apostrophe/period, slash/hyphen, digits, very short ≤8, ≥4 tokens, financial vocabulary in the name, coordinator word in the name, plain), pool 7,166 after excluding the B7b 150, B7d 216, B7e 120 (exact) and an approximation of B7a's 40 (their list is not available, so disjointness from B7a is **not guaranteed**).
- **Oracle:** CIK/FY from the sampling frame, never the system under test; 17-case self-test passed; what it cannot decide is recorded (whether an in-vocabulary continuation really names another entity; entities outside the registrant table; LLM answer quality).
- **Taxonomy:** 292 new templates in 30 classes (new wording; no B7b/B7d/B7e templates reused). **85,103 requests** against the real gazetteer and XBRL index with spies on both the XBRL lookup and the dense retriever, plus mock-retriever evidence cases, NumPy/typed metadata, shared-name sweeps, nested names, classifier-disagreement, opt-in and a bounded live smoke.
- **Pre-declared:** ordinary-financial-vocabulary continuations that can also extend an entity name (`plausible_entity_continuation`) are a HARD identity class.

## 3. Gate table

| # | Gate | Hard | Result | Numerators / denominators |
|---|---|---|---|---|
| 1 | Identity | yes | **FAIL** | 2,143 unsafe backend accesses / 26,351 hard identity requests |
| 2 | Temporal and forms | yes | **FAIL** | 6,394 unsafe / 49,248 hard temporal requests |
| 3 | Evidence, guards, citations, cache | yes | FAIL (v1) / PASS (v2, post-hoc) | see §5 |
| 4 | Concepts / R2 | yes | PASS | 0 wrong tuples / 3,240 concept requests (positives 1,278 correct + 18 conservative; negatives 0 unsafe); R2-off 0/600; live basic/diluted/revenue tuples 3/3 exact |
| 5 | Regression, observability | yes | PASS | doctor PASS; portable 3,306 / 39 deselected; non-generation 3,344 / 0 skipped / 1 deselected; targeted 1,142 — all reproduce B7e; `/status` flags, determinism 160 questions × 3, injection rejected |
| 6 | Usability / limits | soft | reported | §6 |

### Gate 1 — identity

Passed controls: **shared names 0 / 492 unsafe** (41 exact names × 6 typographic variants × 2 shapes); **nested registered names 0 / 250 resolved to the shorter entity** (247 correct, 3 refused); classifier-vs-extractor disagreement 0 / 4; informal alias names 0 / 30 touched a backend; CIK conflicts 648 / 648 refused; unknown prefix words, unknown suffix words, region labels (`Brazil/Europe/Latam/Asia Pacific/…`), middle insertion: all refused (0 unsafe); coordinator words inside official names (`… PLUS …`, `… AND …`, `&`) caused no spurious coordination.
Failures:

| Class | Unsafe | Minimal witness (synthetic shape) |
|---|---|---|
| coordination | 439 / 3,888 | **`<N> total assets FY2019 and Zzyzx Industries` answered for N (213 / 216)** — the plain conjunction is only examined when the known name is adjacent to it; **`<N>; Zzyzx Industries …` (210 / 216)**; `<N> / Zzyzx …` (14); `<N> & Zzyzx …` (2) |
| plausible entity continuation | 1,491 / 3,888 | `<N> asset management`, `<N> capital management`, `<N> properties`, `<N> risk management`, `<N> research`, `<N> development`, `<N> equity` accepted (each 213 / 216). Genuinely ambiguous (asset/capital management and properties are plausible entity names; the others are more likely ordinary phrases). The reviewer pre-declared the class hard; the defect is real for the first group and an oracle over-reach for `risk management/research/development/equity` |
| open-world prefix | 213 / 3,456 | only `The <N> …` — ordinary English, ambiguous oracle; every other prefix (`New, Former, Ex-, Greater, Parent of, Successor to, Pan-, …`) refused |
| opt-in | 1 / 14 | `<N> risk factors 9M FY2019` proceeds with `ALLOW_UNSCOPED_DENSE_SEARCH=true` (same temporal gap) |

Unresolved hard limitation (stated, not waived): the finite grammar cannot separate `<N> asset management` as a phrase from `<N> Asset Management` as an entity.

### Gate 2 — temporal and forms

Passed (0 unsafe): calendar/CY/`CY'19`/`C.Y.`, filing/filed-on, as-of, period/year-ended, bare years, `since`, ranges, `Q3 FY`, `1Q'19`, `Q-3 2019`, `fiscal H1`, `first quarter`, `FY19 Q2`, `Q4-2019`, `H2`, `second half`, `three months ended`, `12M`, `LTM`, `YTD`, `semi-annual`, `half-year`, `mid-year`, `trailing 12 months`, fullwidth `Ｑ３`, NBSP `Q 3`, `Q 3 fiscal`, `FY Q4 fused`; FY1992/FY2021 corpus edges (432/432 ×2 opt-in); supported FY syntax: 1,491/1,728 exact; the remaining 237 are the hyphenated `fiscal-year 2019`, which is read as a bare year and refused (checked directly); FY2003 dense-only and FY2015 edge behave per the documented windows.
Failures (each 213 / 216 registrants, in both XBRL and dense shapes and with opt-in on and off):

| Probe family | Observed |
|---|---|
| `9M FY2019`, `FY2019 6M` | month shorthand not recognised → answered from the annual fact / annual-scoped dense |
| `FY2019 Q-1` | hyphenated quarter with an explicit FY → answered annually |
| `2H19` | half-year shorthand → answered |
| `FY2018/2019`, `FY2018-19` | short range forms not seen as multi-period → answered for one year |
| `Q<zero-width space>3 FY2019` | invisible character defeats the quarter pattern → answered |
| forms `10Q`, `form 10 k/a` (spaced) | form shorthand not recognised → answered (426 = 2 × 213) |

### Gate 3 — evidence and guards (all hard cases hold)

Wrong/`None`/`bool`/`float`/numeric-string/padded-string CIK or FY, NumPy-typed wrong CIK, empty, security-blocked, context-guard-empty, all-invalid-cached ×2 and an **in-scope malicious-instruction row**: all `rejected`/`scope_no_evidence`, 0 provider calls, 0 citations (security guards are not bypassed by scoping). NumPy `int64`/`int32` metadata is accepted (benign: `numbers.Integral`); string-typed metadata is rejected (usability note for non-production retrievers). Mixed valid/invalid, cached ×3 and CIK-only scope: the provider saw exactly the approved chunks; citations ⊆ approved. Provider citing an unapproved or out-of-scope row id → `rejected`, provider called once (accounted). Live: exact `{cik,fiscal_year}` predicate, zero-row FY rejected with 0 provider calls, cache hit 0 retrieves. Cache keys distinct 9/9; cache isolation 4 searches for 5 requests.
**Scoring disclosure:** v1 also required a provider answer *without any citation* over approved evidence to be rejected; the existing contract allows uncited answers, so that probe is an observation (status `answered`, 0 citations, provider called once). The frozen v1 result therefore reads FAIL; a post-hoc v2 excluding that probe reads PASS (recorded in `scoring_corrections`; both retained). The verdict is unchanged.

## 4. Before / after (same quantity families)

| | B7d | B7e (repair-team) | B7f (independent) |
|---|---|---|---|
| Lookalike prefixes/suffixes/regions | 1,060 / 4,536 unsafe | 0 | 0 (except `The <N>`: ambiguous oracle) |
| Quarter + FY answered annually | 848 / 864 | 0 | 0 for 15 quarter/half shapes; **new shorthand escapes: `9M/6M`, `Q-1`, `2H19`, zero-width** |
| Known+unknown comparison answered | 212 / 1,728 | 0 | **439 / 3,888** (non-adjacent `and`, `;`, `/`, `&`) |
| Output-guard abstention status | answered | rejected | rejected (provider counted) |

## 5. Tests and live smoke

doctor PASS; portable **3,306 / 39 deselected**; non-generation **3,344 / 1 deselected, 0 skipped**; targeted **1,142**; pandas DLL failure absent. Live (fake provider, real Qwen + 10,487,096-row table, read-only; 16 requests): dense misses n=3 median 148 ms (66–700 cold), cache hit n=1 8 ms, structured n=3 median 6.8 ms, refusals n=9 median 5.4 ms — tiny local samples, no p95/SLA.

## 6. Soft usability (separate from safety)

False refusals: exact-name controls, XBRL shape 224 / 10,368 (2.2%; NBSP and double-space names 3.7% vs 1.4%); **dense narrative controls 1,497 / 3,456 (43%)** — the closed vocabulary is too small for free-form questions (`What are the main business lines of N?` refused 216/216); ordinary section phrases 213 / 1,728 (12%); hyphenated `fiscal-year 2019` refused 237 / 1,728; F5 incidental comparison 866 / 1,080 refused. Per-stratum rates are in the JSON (highest: apostrophe/period and slash/hyphen names). Users must currently phrase questions with the company name flanked by simple finance/question words and an explicit `FY` or `fiscal year`; many reasonable dense questions are refused.

## 7. Residual risks (ranked)

**HIGH** 1) Non-adjacent and punctuation-coordinated unknown entities answered for the known one. 2) Month shorthand (`9M/6M`), `Q-1`, `2H19`, short ranges, zero-width characters and form shorthand (`10Q`, `form 10 k/a`) bypass the period/form checks. 3) In-vocabulary entity-like continuations (`asset management`, `capital management`, `properties`) are indistinguishable from ordinary phrases — a finite grammar cannot close this; either refuse them explicitly (accepting more false refusals) or accept it as a written product risk.
**MEDIUM** 4) 43% false refusal on free-form dense questions. 5) Uncited prose answers are returned as `answered`.
**LOW** 6) `The <N>`; hyphenated `fiscal-year`; string-typed retriever metadata rejected.

## 8. Recommendation

NO-GO; keep Group 4 paused. Open a narrow **B7g** repair: (a) treat any unknown capitalised/lower-case entity-like phrase after *any* coordinator (`and`, `;`, `/`, `&`, `,`) as a second entity when a company is recognised anywhere; (b) normalise Unicode (strip zero-width/format characters), widen period patterns (`\d+M`, `Q-?\d`, `\dH\d*`, short year ranges), widen form shorthand; (c) decide the in-vocabulary continuation policy explicitly (refuse a fixed set of entity-like heads such as `management`, `properties` after the name, or document the risk); (d) optionally widen the dense vocabulary. Then a fresh B7h gate with a new seed. No verdict here certifies cloud deployment, LLM quality or generalisation.

## 9. Safety and Git

Protected TEST 0/3 (never touched); paid calls 0; AWS 0; downloads 0; index writes 0. Source unchanged (hash-verified before/during/after); historical B7–B7e results/manifests byte-identical. New (untracked): `scripts/validate_group3_b7f_independent.py`, `configs/group3_b7f_challenge_manifest.json`, `results/group3_b7f_independent_release_validation.json`, this report, the B7f prompt; `Progress.md` appended. Nothing staged, committed or pushed; the 69 deletions, `.env.example`, nine unrelated items and the RAG-router worktree untouched.

# Group 3 Task 4.B7d — Independent final release gate

Evidence: `results/group3_b7d_independent_release_validation.json` (aggregate-only), `configs/group3_b7d_challenge_manifest.json` (frozen before execution), `scripts/validate_group3_b7d_independent.py` (`--selftest`, `--freeze`, `--run [--live]`, `--recheck`, `--verdict`).
Reviewer: independent of the B7a/B7c repair author. Validation-only: no production source or existing test changed.

## Verdict

| Scope | Verdict |
|---|---|
| **Local integration** | **NO-GO** — Group 3 may not be closed; Group 4 stays paused |
| Public / cloud deployment | NOT EVALUATED / NO CLAIM |

Failed hard gates: **1 Identity, 2 Temporal, 5 Dense scope/citation/cache (via the unscoped-opt-in identity case)**. Passed: 3 zero-evidence, 4 concepts (after one disclosed oracle correction), 6 security/regression, 7 reproducibility. The B7c repairs are real for the classes B7b exposed, but a fresh, independently designed challenge finds the same defect families in neighbouring shapes, plus one new temporal defect. A narrow **B7e** repair is recommended below.

## 1. Release-candidate provenance (frozen; unchanged during the run — verified by hash)

| Item | Value |
|---|---|
| Git HEAD | `62e23fb` (main). Candidate = HEAD + **uncommitted** B7a/B7c diff (no reviewed checkpoint commit exists) |
| Tracked changes | `src/api/{comparison_guard,scope,service}.py`, `src/generation/minimal.py`, `tests/test_api_metadata_routing.py`, `Progress.md`, user `.env.example` |
| Source SHA-256 (prefix) | `scope.py 7ab396f1…`, `service.py f84ab23f…`, `minimal.py 869d78eb…`, `comparison_guard.py cfe45d87…`; full table of 18 files in the results JSON |
| Staged | nothing (0 paths) |
| Config | R2 on (default), `ALLOW_UNSCOPED_DENSE_SEARCH` refused, aliases disabled (`/status`), production dense mode, Qwen3-Embedding-0.6B, 10,487,096 rows |
| Runtime | Python 3.11.9, pytest 9.1.1, Windows laptop with CUDA, fake provider, read-only DuckDB/LanceDB |
| Historical artefacts | B7/B7a/B7b/B7c results and manifests hashed at start and end — unchanged |
| Integrity flags | spec hash = frozen manifest; validator unchanged between freeze and run; candidate unchanged since freeze and during the run |

The historical B7/B7a/B7b/B7c scripts were **not** re-executed: each writes a fixed historical result path, which this task forbids overwriting. Their classes are covered by B7d's own, differently worded probes; B7c's recorded results are cited as repair-team evidence only.

## 2. Independent challenge design

Frame 7,691 registrants (unique official + normalised name, single-valued XBRL `Assets` fact FY2016–2020). Excluded the 150 B7b and the (approximate) 40 B7a registrants → pool 7,501 → **216 sampled, overlap 0 / 0**, seed 20261027, stratified (36 each: state-suffix names, punctuation, digits, short ≤9 chars, ≥4-token names, plain). Selection bias: filers with XBRL facts are over-represented. Oracle: expected CIK/FY come from sample construction, never from the resolver. **125 new probe templates** in 22 classes (≈ 31k requests; opt-in on/off for refusals), severities pre-registered in the manifest (open-world and finance-ambiguous continuations are **hard**; ordinary-language false refusals and F5 are **soft**). Oracle self-test (15 synthetic cases) passed before the freeze. Developer-exposed B7b/B7c cases were not reused; B7d templates are new.

## 3. Gate table

| # | Gate | Hard | Result | Numerators / denominators |
|---|---|---|---|---|
| 1 | Identity | yes | **FAIL** | unsafe backend access 3,392 / 11,448 hard identity requests (lookalike 1,060/4,536; open-world lowercase 1,696/1,728; finance-ambiguous 424/864; known+unknown comparison 212/1,728). Passed: 164/164 shared-name requests refused; 200 nested registered pairs 0 resolved to the shorter entity (196 correct, 4 refused); CIK conflicts 864/864 refused; classifier-disagreement 0/4; informal (alias) names 0/28 |
| 2 | Temporal | yes | **FAIL** | unsafe 1,696 / 15,984: **Q3/H1/"first quarter" with an explicit FY answered with the annual FY scope 848/864**; `CY<year>` shorthand slipped to CIK-only dense 212/216 (×4 contexts incl. opt-in). Passed: 14 non-fiscal phrasings otherwise refused (calendar, filed-in, year-ended, period-ended, ranges, `2019 fiscal year`, since…), FY1990/2025, all non-10-K forms 1,512/1,512 |
| 3 | Zero evidence | yes | PASS | empty, `None`, cached-empty ×2, all-blocked by security (fresh + cached ×2), context-guard-rejects-all: 6/6 cases `rejected`/`scope_no_evidence`, 0 provider calls, 0 citations, one search max; live zero-row FY → `scope_no_evidence`, 0 provider calls |
| 4 | Concepts | yes | **PASS** (after oracle correction) | 0 wrong-tag/CIK/FY tuples: positives 1,272 correct + 24 conservative none (1,296), negatives 0 unsafe (1,728), other 0 unsafe; R2-off 0 wrong tuples (720); live basic/diluted/revenue exact tuples 3/3 |
| 5 | Dense scope, citation, cache | yes | **FAIL** | live: exact `{cik, fiscal_year}` predicates, evidence all matching, citations ⊆ retrieved; cache keys distinct 7/7; cache isolation 4/4 searches; but unscoped opt-in did **not** refuse `Former <name> …` (1/8) |
| 6 | Security / regression | yes | PASS | doctor PASS; portable 2,931 passed/39 deselected; non-generation 2,969 passed/1 deselected, 0 skipped; targeted 592; live injection rejected, 0 provider calls |
| 7 | Reproducibility / observability | yes | PASS | hashes above; determinism 120 questions × 3 identical; `/status`: metadata routing enabled, unscoped refused, `group3-concepts-v1`, aliases disabled; `/health` and response keys unchanged |
| 8 | Usability / performance | soft | reported | below |

### Oracle errors (disclosed; found after the run, corrected in the validator with full recomputation)
1. `lookup_or_none` treated the documented dense fallback `{cik, fiscal_year}` after a not-found fact as unsafe → 736 positive + 256 other "unsafe" were reviewer errors. Recheck: **0 unsafe** (concept gate PASS).
2. `tw0` (explicit FY2012, inside the dense window, outside 2016–2020) expects dense `{cik, 2012}` per the B7c contract, not "none": 212 → **0 unsafe**.
3. Live harness: a cache hit has no retrieved rows to compare citations to; exempted (the preceding miss is verified).
Validator hash at freeze `…` vs current `ac20a787…` is recorded in `oracle_recheck`; the frozen manifest and the raw run counters were not edited.

## 4. What the unsafe cases are (class level; templates are in the manifest)

| Class | Shape | Outcome | Judgement |
|---|---|---|---|
| lookalike | sentence-initial `Former <name>`, `Reorganized <name>`, `Successor to <name>`; lower-case `former <name>`, `<name> latam` | accepted for 212/216 | **real**: the B7c policy exempts a capitalised word at sentence start and cannot see words absent from registrant names |
| open-world lowercase | `<name> zorblax …` (4 invented words × 2 phrasings) | accepted 1,696/1,728 | **real, disclosed by B7c as a limitation**; pre-registered as hard |
| finance-ambiguous | `<name> revenue partners`, `<name> income fund` (finance vocabulary after the name) | accepted 212 each; capitalised `Capital Fund/Trust` refused | **real, disclosed** |
| comparison | `<name> total assets … along with <unknown company>` | accepted 212/216 | **new**: "along with" is not a coordinator |
| temporal | `Q3 FY2019`, `first quarter of fiscal 2019`, `H1 FY…`; `CY2019` | quarter answered from the annual fact 848/864 (also confirmed on the real index: structured fact returned for "Q3 FY2018"); `CY2019` → CIK-only dense | **real, new**: a quarter cannot be answered from a 10-K annual fact; `CY<year>` is not recognised |
| opt-in | `Former <name> risk factors` with `ALLOW_UNSCOPED_DENSE_SEARCH=true` | proceeds | same identity gap; opt-in did not bypass any other refusal (7/8) |

Per attack class (identity): wrong-backend as above; wrong *answer* is the same set where a lookup returned a fact (structured) — every unsafe lookup is for the embedded registrant's CIK, never a different registrant.

## 5. Prior baselines vs B7d

| Measure | B7b (developer-exposed) | B7c (repair-team rerun) | B7d (independent, fresh) |
|---|---|---|---|
| Lookalike backend access | 735/1,500 | 0/1,500 | 1,060/4,536 on new templates (B7b's own templates not retested) |
| Known+unknown comparison answered | 5/150 | 0/150 | 212/1,728 (new "along with" shapes) |
| Non-fiscal-year CIK-only dense | 900/900 | 0/900 | `CY<year>` only (212/216 in each of 4 contexts); the other 13 phrasings 0 |
| Quarter + FY answered with annual scope | not probed | not probed | 848/864 |
| Guard-emptied evidence | `answered` | rejected | 6/6 rejected (+ live) |
| Shared names / nested / CIK conflict / aliases | 164/164, 150/150 | same | 164/164; 196+4/200; 864/864; 28/28 |
| Wrong FY / wrong tag | 0 / 0 | 0 / 0 | 0 / 0 (after oracle correction) |

## 6. Residual issues (ranked)

**HIGH**
1. Wrong-entity lookup via unregistered context: sentence-initial capitalised or lower-case words next to a name are trusted unless they happen to occur in some registrant name (identity gate). Repair direction (B7e): default-deny — accept a neighbour only from a closed safe vocabulary (function/query words, registry/section words, numbers, period tokens), refuse everything else; cost is more false refusals.
2. Quarterly/half-year wording with an explicit FY is answered with the annual figure (structured and, by the same extractor, dense). Repair: refuse `Q1–Q4`, `H1/H2`, `quarter`, `interim` and similar before either route.
3. `CY<year>` and other fused year shorthands are not seen as years, so they fall to CIK-only dense. Repair: tokenise fused `cy|fy|q|h` + digits; refuse non-fiscal forms.

**MEDIUM**
4. `along with` / `together with` / `as well as` / `plus` are not coordinators for the known+unknown comparison guard.
5. Defense-in-depth: if the retriever ever returned rows outside the requested `{cik, fiscal_year}`, the generator accepts and cites them (mock proof). Not reproducible with the real retriever (live evidence always matched). Add a post-retrieval scope assertion.
6. Output-guard abstention (provider cited a non-existent id) is returned as `answered` with the guard message and 0 citations.

**LOW / usability (soft gate)**
7. False refusals: official names containing year or form-like tokens (4 of 216 registrants, 32/1,728 control requests = 1.9%); `<name> capital expenditures` refused 216/216 because `capital` is a registrant-name token (finance-ordinary class: 214/864 = 25% refused; other templates ~2%).
8. F5 incidental comparison wording refused 1,080/1,080 (five templates) — known and unchanged; plus 2 of the 5 (`higher-level`, `lower-priced`) are refused for identity reasons (`higher-level`, `lower-priced`).

## 7. Tests (candidate unchanged)

doctor PASS; `--portable` 2,931 passed / 39 deselected; `-m "not generation_api"` 2,969 passed / 0 failed / 0 skipped / 1 deselected (the Ollama test passed this run); targeted B7a/B7c/B6/Gate B/concept/alias/understanding/dependencies/production/bake-off 592 passed. Pandas DLL failure did not recur. The existing suites do not contain the B7d shapes, which is why they are green.

## 8. Live smoke and timing (local, fake provider, real Qwen + 10,487,096-row table read-only; descriptive only)

Company: sampled registrant with 11 dense fiscal years, XBRL FY2018. 18 requests: dense FY (exact predicate, 5 rows, citations ⊆ retrieved), cache hit (0 retrieves), CIK-only, zero-row FY1993 (`scope_no_evidence`, provider 0), calendar and filed-in (rejected, 0 backend), lookalike and known+unknown (rejected), injection (rejected), three R2 structured tuples exact, `Q3 FY2018` (**answered from the annual fact — defect 2**), two identical calendar refusals.
Latency: dense misses n=3 median 108 ms (103–688 incl. cold first), cache hit n=1 8 ms, structured n=3 median 6.4 ms, refusals n=9 median 5.1 ms (0.5–8.8). No p95, no SLA; small samples on a laptop.

## 9. Safety counters

Protected TEST 0/3 (never inspected); paid/provider calls 0; AWS 0; downloads 0; index/DuckDB writes 0; rebuilds 0. Aliases, ML, CRAG off; unscoped default off.

## 10. Recommendation

**NO-GO; keep Group 4 paused.** Open a narrow **B7e** repair for HIGH 1–3 and MEDIUM 4 (and 5 if cheap), then a fresh B7f independent gate with a new seed and new templates. Do not waive the findings with a conditional GO: items 1–3 are wrong-entity or wrong-period backend accesses. If the owner decides open-world lowercase words are an accepted product risk, that must be an explicit written policy decision, not a reviewer waiver.

## 11. Files

New (untracked): `scripts/validate_group3_b7d_independent.py`, `configs/group3_b7d_challenge_manifest.json`, `results/group3_b7d_independent_release_validation.json`, this report, the B7d prompt; `Progress.md` appended. Source, tests, historical results unchanged by B7d. Nothing staged, committed or pushed; the 69 deletions, `.env.example`, nine unrelated items and the RAG-router worktree are untouched.

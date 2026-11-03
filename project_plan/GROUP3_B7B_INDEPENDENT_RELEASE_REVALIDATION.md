# Group 3 Task 4.B7b — Independent release revalidation

Evidence: `results/group3_b7b_independent_validation.json` (aggregate-only), frozen manifest `configs/group3_b7b_challenge_manifest.json`, suite `scripts/validate_group3_b7b_independent.py` (`--freeze`, then `--run [--live]`, then `--verdict`).

## Verdict

| Scope | Verdict |
|---|---|
| **Local integration** | **NO-GO** — Group 3 may **not** be closed |
| Public / cloud deployment | NOT EVALUATED / NO CLAIM |

B7a's repairs are real and reproduced (F1 exact lookalikes, F2, the B7a F3 organisational extensions, F4 structured year handling). The independent challenge nevertheless demonstrates two release-blocking behaviours the B7a sweeps did not cover: (1) wrong-entity lookups for prefix and non-organisational extensions of a registered name, and (2) mixed-fiscal-year evidence reaching the provider and returning `answered` for calendar/filing-year questions. Neither is patched here; a narrow **B7c** repair is proposed below.

## Provenance

HEAD `62e23fb` on `main`, **dirty**: the B7a repair is uncommitted (`src/api/scope.py`, `src/api/service.py`, `src/generation/minimal.py`, `tests/test_api_metadata_routing.py`; hashes recorded: scope `46959e19…`, service `35578985…`, minimal `869d78eb…`), so the release candidate is HEAD + that working-tree diff. Python 3.11.9, pytest 9.1.1, Windows laptop with CUDA, Qwen3-Embedding-0.6B offline, 10,487,096-row table read-only, fake provider. Source, tests and configs were not modified by B7b; staging is empty.

Historical evidence preserved: `group3_final_validation.json` (`42003ec5…`) and `group3_b7a_repair_validation.json` (`97cbd88b…`) were temporarily overwritten by their own unchanged scripts during reruns (backup-and-restore) and verified byte-identical afterwards.

## Method and challenge manifest

Frozen **before** evaluation (manifest sha256 recorded in the JSON): seed 20261026; frame = 7,691 registrants with a unique exact + normalised name and a single-valued XBRL `Assets` fact in FY2016–2020; **150** sampled (overlap with B7a's 40-name sample: **0**); per-registrant fiscal year drawn from its own available years. Oracle: expected CIK/FY come from the sampling frame (the CIK that owns the name in the SEC submissions table), not from the resolver under test. Lookalike / unknown-entity strings are synthetic. Probes are new, reviewer-authored, not human-blind, not adjudicated, and were not tuned after results (one reviewer oracle error is disclosed below). about 8,900 probe requests on the real gazetteer and XBRL index with stub generator and spy lookup.

## Gate table

| # | Gate | Result | Evidence |
|---|---|---|---|
| 1 | Identity | **FAIL** | see below |
| 2 | Concepts | PASS | 0 wrong-tag lookups; 6 positive wordings × 150 (all 150/150 structured with exact tag, CIK, FY); 6 negative families 0 violations |
| 3 | Scope / year semantics | **FAIL** | cik-only dense fallback (below) |
| 4 | Citations / evidence | PASS (small N) | 3 live requests: citations in the retrieved set, all rows the requested CIK |
| 5 | Security / regressions | PASS | doctor, portable, non-generation, targeted; classifier-disagreement 0/3 touched backend; opt-in unscoped never bypassed 7 refusals |
| 6 | Deployment invariants | PASS | aliases disabled (12 informal names × 2 shapes: 0 backend access), unscoped default refused, ML not imported (B7 static check rerun), TEST 0/3 |
| 7 | Observability | PASS | `/status` shows metadata routing enabled, unscoped refused, `group3-concepts-v1`, aliases disabled; `/health` and response keys unchanged |
| 8 | Reproducibility | PASS | manifest, seed, hashes, commands below |

### Gate 1 — identity (FAIL)

- **Wrong-entity backend access: 735 of 1,500 lookalike probes** (150 registrants × 10 templates). Per template, probes that reached a backend: `New <name>` **150/150**; `The Global <name>` **150/150**; `<name> Brazil` 145/150; `<name> Europe` 145/150; `<name> Trust` 145/150. Refused 150/150: `<name> Holdings Ltd`, `<name> International`, `X<name>`, `<name>ZZ`, `<name>.Holdings`. A reached backend is a structured lookup for the embedded registrant's CIK (an answered fact for a different, unregistered entity). This is the residual B7a documented as "narrow list"; B7b's rule is not to waive a reproducible wrong-company answer.
- **Half-comparison answered:** `<name> and Zzyzx Industries total assets` was answered for the registrant in 5/150 cases; all five registrant names carry an EDGAR state suffix (`… /DE/`, `… /VA/`, `… /MA/`) — the comparison guard's unknown-second-entity check does not fire for them.
- Passed: 164 shared-name requests (41 exact / 53 normalised names, four surface variants each) all `scope_company_ambiguous` with zero backend; 150 nested registered pairs never resolved to the shorter entity; 5 exact-name syntaxes × 150 = 750 controls, 0 false refusals, 0 wrong CIK; conflicting CIK, unknown CIK, two-company compare/versus: refused; classifier-vs-extractor disagreement (3 variants) never reached a backend.

### Gate 3 — year semantics (FAIL)

- Structured side is sound: **0 wrong-FY lookups** over `FY2019`, `fiscal year 2019`, `FY 19`, `fiscal 2019`; **0** structured lookups for bare, calendar, "year ended", "filed in", filing-date, period-end, ranges, two-FY, out-of-window (2012, 2021), 10-Q, 10-K/A, 8-K, 10-KT (14 templates × 150). `2019 fiscal year` is conservatively not structured (0/150), as documented.
- **CIK-only dense fallback for non-fiscal years:** 900/900 such probes (6 phrasings × 150) go to dense with only `{cik}`. Mock proof (real `MinimalGenerator`): evidence from FY2017–2020 reaches the provider, status `answered`, citation is a chunk from a fiscal year other than the one asked (FY2017 for "calendar year 2019"). Real index: for "calendar year 2004" / "10-K filed in 2004" the evidence contained FY1997/2000 rows alongside FY2004 (the fake provider happened to cite FY2004). The system can therefore answer a period-specific question from other periods with no period caveat → under the decision rule this is a demonstrable unverified-FY answer, so it is **blocking**, and it makes local GO impossible until a refusal or semantic-aware policy exists (future repair; not implemented here).
- Gate C (evidence): empty fresh and cached-empty retrieval → `rejected` / `scope_no_evidence`, 0 provider calls, one search, no citations; `None` result → same; populated → provider once. **Observed gaps (not blocking by themselves):** all candidates removed by the retrieval-security guard returns `status="answered"` with the fixed context-guard abstention text, 0 provider calls, 0 citations (inconsistent with `scope_no_evidence`); a partially filtered set answers from the remainder (by design); malformed (non-row) retriever items are absorbed without an exception and answer with 0 provider calls.

## Reviewer oracle error (disclosed, not a defect)

`r2_off_cp_diluted_b` and `r2_off_cp_rev_b` show 0/150 because those wordings use the exact registry label, which the frozen R0 resolver matches. A one-off check confirmed R0 resolves them to the **correct** tag 150/150; no wrong tag. The recorded counters are left as produced.

## Reruns of earlier suites (unchanged scripts)

| Suite | Result |
|---|---|
| B7 `validate_group3_final.py` (live, 28 requests) | 8/8 gates PASS, 0 offline failures, lookalike 0/40, zero-row → `scope_no_evidence`, 0 provider calls |
| B7a verifier | all 4 gates PASS |

These pass because their lookalike templates are the ones B7a repaired; B7b's independent templates are what expose the residuals.

## Tests

doctor PASS; `--portable` **2,753 passed / 39 deselected**; `-m "not generation_api"` **2,790 passed / 1 skipped / 1 deselected** (skip identified: `tests/test_ollama_provider.py`, local Ollama HTTP 500 for `gpt-oss:20b`; environmental, unrelated); 414 targeted passed. Pandas DLL failure did not recur.

## Live smoke and timing (local, fake provider, descriptive only)

B7b live: 3 requests (FY control, calendar-year, filed-in) on one registrant with ≥4 dense years: 641 ms cold first miss, 65 ms and 122 ms warm misses. From the unchanged B7 rerun (28 requests): structured XBRL n=9, median 10.4 ms (9.6–11.7); dense cold first miss 676 ms (n=1); warm misses n=5, median 124 ms (106–138); cache hits n=3, median 8.5 ms (8.1–8.6); refusals n=10, median 5.6 ms (0.5–8.5). No p95, no SLA, populations not equivalent.

## F1–F5 status

| | Status | Basis |
|---|---|---|
| F1 | Resolved for exact/partial-word lookalikes; **residual** for prefix and non-organisational suffix extensions | runtime sample (150 registrants) + code |
| F2 | Resolved for empty / cached-empty / `None`; guard-filtered-all still `answered` | mock integration, code |
| F3 | Resolved for the organisational list; **residual** otherwise (see Gate 1) | runtime sample |
| F4 | Structured side resolved; dense CIK-only fallback **unresolved** | code + mock + 3 real requests |
| F5 | Unchanged / deferred | not retested |

## Safety counters

Protected TEST 0/3; paid provider calls 0; AWS 0; downloads 0; index/corpus writes 0; DuckDB and LanceDB were opened read-only.

## Proposed B7c (narrow repair task)

1. Resolve a registrant only when the preceding and following tokens are not capitalised name-like words (or require the user's text to equal the registered name on both boundaries), refusing `New X`, `X Brazil`, `X Trust`; handle names with `/DE/`-style state suffixes consistently in the comparison guard.
2. For calendar/filing/bare-year questions, either refuse with a `scope_*` code or constrain dense results/prompt to a stated period; at minimum never return `answered` with mixed-year evidence for a period-specific question.
3. Return `scope_no_evidence` (not `answered`) when every candidate is removed by the retrieval-security guard.
4. Add the B7b templates to the test suite; rerun this B7b suite against the new manifest.

## Files and Git

Created (untracked): `scripts/validate_group3_b7b_independent.py`, `configs/group3_b7b_challenge_manifest.json`, `results/group3_b7b_independent_validation.json`, this report, `prompts/task_4.B7b_…md`; `Progress.md` appended. Nothing staged, committed or pushed; the 69 deletions, `.env.example`, the nine unrelated items and the RAG-router worktree are untouched.

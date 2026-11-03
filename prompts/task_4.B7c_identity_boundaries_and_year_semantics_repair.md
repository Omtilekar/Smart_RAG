# Task 4.B7c — Identity Boundaries, Non-Fiscal-Year Safety, and Post-Guard Abstention

**Workstream:** Production RAG / Group 3 corrective maintenance  
**Execution environment:** Claude Code, main repository `C:\Om\Codes\RAG`  
**Classification:** Narrow implementation + red/green regression testing; **NOT** a release sign-off  
**Prerequisites:** B7 historical NO-GO; B7a repair; B7b independent challenge NO-GO  
**Next task:** a fresh, independently authored B7d release validation  
**Required output:** implementation, tests, reproducible aggregate-only results, report, append-only `Progress.md` note; **no commit or push** unless explicitly authorized.

## 0. Objective and nonnegotiable constraints

Repair **only** three demonstrated Group 3 deficiencies from B7b:

1. **P0 identity:** company-name lookalikes (`New <registrant>`, `The Global <registrant>`, `<registrant> Brazil`, `<registrant> Europe`, `<registrant> Trust`) and `.../DE`-style names in partial comparisons must not silently select a substring registrant or contact the XBRL/dense backend under its CIK.
2. **P0 year semantics:** calendar-year, filing-year, and bare-year queries must not get answered from a **CIK-only dense search** that may contain unrelated fiscal years. Adopt a conservative **fail-closed refusal** for ambiguous/non-fiscal period intent on both routes. Do **not** implement period conversion, ANN, fan-out, or new date inference in this task.
3. **P1 post-guard evidence:** when retrieval returns evidence but security/context filtering removes **all approved evidence**, return a deterministic refusal (`status="rejected"`, `reason_code="scope_no_evidence"`, no citations, no provider call), just like zero-row and cached-empty results. Preserve existing guard ordering and output schema.

A green B7a suite is insufficient. B7b independently tested ~8,900 cases and found **735/1,500 lookalike probes reaching a backend** and **900/900 non-FY dense queries performing CIK-only searches**. Treat these as acceptance baselines, not as results to re-create by assertion only. Source of truth is the actual B7b report, manifest, result JSON, source and tests in the repository; reconcile counts and contracts before editing.

**Never access the protected SEC TEST set** (remaining usage **0/3**), call any paid/free external LLM API, AWS, download models, rebuild/change the 10,487,096-row production index, mutate SEC source files or XBRL DuckDB, train/promote a classifier, enable curated aliases, change CRAG/reranking, modify deployment infrastructure, or launch Group 4 work. Use local read-only data, fake/stub providers, offline cached models only where necessary. No indexing, no side effects on import.

## 1. Preflight: inspect before changing anything

- Run `git status --short`, `git log -5 --oneline`, verify correct **main** worktree. Expected known baseline HEAD `62e23fb` plus B7a uncommitted tracked changes and B7/B7a/B7b untracked reports/scripts/prompts. **Do not assume that HEAD or status is unchanged**: inventory reality and report deviations.
- Preserve exactly: **69 pre-existing tracked deletions**, user's modified `.env.example`, nine unrelated untracked items, all ignored `artifacts/`, and the old `RAG-router` worktree (reported prunable). Never restore, stage, clean, prune or delete these.
- Read `Progress.md` tail and the following when available: `project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md`, `project_plan/GROUP3_B7A_IDENTITY_AND_ABSTENTION_REPAIRS.md`, `project_plan/GROUP3_B7B_INDEPENDENT_RELEASE_REVALIDATION.md`, `project_plan/GROUP3_PRODUCTION_ROUTING_INTEGRATION.md`, `results/group3_b7b_independent_validation.json`, `configs/group3_b7b_challenge_manifest.json`.
- Inspect live call graph: `src/api/app.py`, `src/api/service.py`, `src/api/scope.py`, `src/api/comparison_guard.py`, `src/api/dependencies.py`, `src/router/understanding.py`, `src/router/rules.py`, `src/generation/minimal.py`, and existing guard/evidence interfaces. Confirm actual signatures rather than trusting this prompt.
- Capture current hashes of the **historical B7 and B7a results files**. **Do not overwrite them.** Preserve B7b manifest and results, too. Do not silently rewrite baseline metrics.
- Run `./.venv/Scripts/python.exe scripts/dev.py doctor` and `./.venv/Scripts/python.exe scripts/dev.py test --portable` from PowerShell, or use the platform-correct venv executable; report preflight exact counts and intermittent environment skips/failures honestly. Latest reported baseline: 2,753 portable passed/39 deselected; 2,790 non-generation passed/1 skipped/1 deselected (Ollama HTTP 500 skip), 414 targeted passed.
- If the uncommitted B7a source is missing or a known reference artifact is unavailable, **stop implementation and report the precise missing prerequisite** rather than inventing a replacement.

## 2. Define the safety contract explicitly before implementation

Write a compact decision table in the report **before coding**. Required invariant: a backend call may occur only when a fully validated, unambiguous *identity* and supported *period semantics* have been established for that route. Extraction must remain authoritative, with no fallback to classifier substring matches and no first-match resolution.

Identity safety cases:

| Shape | Required behavior |
|---|---|
| Exact registered name, punctuation, possessive, ordinary preposition | Retain correct CIK, no false refusal |
| Registered longer name that contains shorter registered name | Select the **actual longer registered entity** (if unique), not shorter |
| Shared exact/normalized registrant name mapping to several CIKs | `scope_company_ambiguous`, **zero backend calls** |
| `New X`, `The Global X`, `X Brazil`, `X Europe`, `X Trust`, `X Holdings`, glued `XZZ`, `X.International` | Refuse as ambiguous/unverified identity unless the **whole extended name is itself a uniquely registered entity** |
| Two-company query, including one known and one unknown name, and names ending `/DE` or equivalent suffix | Refuse unsupported multi-entity scope, or conservatively ambiguous; never use only the known CIK |
| No verified company, conflicting explicit CIK and name, unknown numeric CIK | Existing appropriate `scope_*` refusal, no backend |
| Company-like ordinary prose and safe surrounding question words | Avoid new blanket refusals; quantify collateral refusals |

**Design constraint:** Do not merely append `Brazil/Europe/Trust/New/Global` to a blacklist and call the identity problem solved. Inspect tokenization, company-name spans, left/right boundaries, lexical context, authoritative registered longer-name precedence, gazetteer overlaps, and comparison cues. Define a small, auditable, fail-closed boundary policy that generalizes across unregistered prefixes and continuations, while preserving natural question syntax. If exact identity cannot be proved, refuse. Report the unavoidable recall trade-off and known open-world limitations (without claiming universal entity detection). Avoid fuzzy matching, suffix stripping, internet lookups or alias activation.

Year policy:

| Shape | Required behavior |
|---|---|
| `FY2019`, `fiscal year 2019` within route-supported window | Existing scoped behavior preserved |
| `2019 fiscal year`, `fiscal 2019`, `FY '19`, if unambiguous and already supported or safely normalized | Prefer consistent detection; otherwise documented refusal; **no CIK-only fallthrough** |
| `calendar year 2019`, `filed in 2019`, `10-K filed in 2019`, date-of-filing questions, bare `2019`, ambiguous/mixed period cues | Explicit safe `scope_*` refusal **before XBRL, dense retrieval, provider** |
| 2+ years/year range | Existing `scope_multi_value_unsupported` or equivalent safer refusal |
| Explicit fiscal year out of structured 2016–2020 but within dense 1993–2020 | Preserve documented route-specific behavior without lying about XBRL coverage |
| Fiscal year outside supported corpus; unsupported filing form | Existing precise refusal preserved |
| No year at all but known company | Existing CIK-only **year-unspecified** policy may remain if clearly distinguished from an *explicit but non-fiscal year* |

Use existing `scope_*` reason-code vocabulary when semantically accurate. If a new `scope_year_semantics_unsupported` or similar code is truly needed, document why, include UI/backward-compatible contract tests, and verify status/reason labels and observability; **do not overload `scope_company_required` for a year error**. There must be no opt-in `ALLOW_UNSCOPED_DENSE_SEARCH` bypass for unsafe or ambiguous year semantics.

## 3. Red tests first — reproduce independent B7b blockers

Create focused tests **that fail on the current B7a code** before implementation, with a recorded red-phase summary. Reuse B7b's frozen challenge data *without editing it*. In addition construct new seeded, deterministic regression variants for diversity: vary prefixes/suffixes, punctuation, casing, registered nested names, `/DE` tokens, explicit conflicting names/CIKs, safe possessives/prepositions, fiscal and non-fiscal word orders. Keep a clean distinction between: (a) B7b development-exposed regression cases, (b) newly authored developer tests, and (c) **later independent B7d** cases (which this task must not author or tune on).

Minimum tests:

1. Parameterized mock `/query` requests asserting **zero XBRL lookup, retriever and provider calls** for invalid identity; correctness and requested CIK for valid exact and nested registered names.
2. Explicit `/DE`-style registrant names in a `known + unknown` comparison, including punctuation boundaries; never silently answer one side.
3. All six B7b non-fiscal-year phrasings: **zero dense retrieves, XBRL calls, provider calls**, with explicit stable rejection status/reason. Include `ALLOW_UNSCOPED_DENSE_SEARCH=true` and dev-mode contract if relevant; don't introduce bypasses.
4. Fiscal-year positives in structured (2016–2020) and dense (1993–2020) windows, with exact CIK/FY filters and no regression.
5. Real approved evidence goes through retrieval-security/context guard and is entirely discarded: both fresh and **cached** paths must return `scope_no_evidence`, with zero provider calls/citations. Partial surviving evidence must still proceed through existing guards.
6. Input-guard ordering, scope refusal before backend, cache isolation, no unfiltered retry, citation integrity, typed `HTTP 200` rejected response contract; exact status/route/reason keys match existing UI.
7. Import/config invariants: aliases and ML disabled; existing R2 toggle behavior preserved; no setup-time retrieval or network calls.

Do not weaken previously accepted assertions to achieve green tests. Fix erroneous fixtures only with an explicit before/after rationale.

## 4. Implement the smallest correct repair

- Centralize the **validated company-span/identity result** for both XBRL and dense path; do not allow classifier or string containment to authorize lookup identity. A uniquely matching registered longer entity must take precedence; ambiguous overlapping/prefix/suffix contexts must fail closed. Restrict edits to the smallest needed router/scope/comparison/service interfaces.
- Treat **explicit non-fiscal temporal references** as a separate, affirmative reason for refusal, not the same as "no year specified". Precheck before either backend. Preserve named-entity detection, non-10-K refusals, dense/scoped index windows, and never silently convert filing/calendar year into fiscal year.
- Move the **approved-evidence nonempty check after all retrieval and context-security filtering** and before provider invocation. Ensure status/citations/route are coherent, no context-less answer is returned as `answered`, and caches store/reuse only properly keyed data. Consider that security guards may yield empty strings, empty sequences or None; distinguish those from transient backend exceptions.
- Leave R2 concept matcher unchanged unless a truly necessary compatibility adjustment is backed by targeted tests. Do not edit `src/router/aliases.py`/configs, `classifier.py`, `cascade.py`, XBRL storage or frozen data.
- Changes must be understandable, typed where existing conventions require it, and avoid heavyweight import-time dependencies.

## 5. Reproduce B7b plus independent mechanical sweeps

After code/tests are green:

- Re-run **unchanged** `scripts/validate_group3_b7b_independent.py` against its original frozen manifest and compare exact counts/failure classes to historical results. Run `scripts/validate_group3_final.py` and `scripts/validate_group3_b7a_repairs.py` unchanged where feasible. Preserve all historical results by writing fresh **B7c-named** outputs; if old scripts overwrite historical files, use an isolated output path or copy-and-byte-verify restoration without destructively overwriting committed/source artifacts. Record hashes.
- Real local gazetteer/XBRL read-only tests: previous B7b sample had **150** registrants (0 overlap with B7a's 40), **750 exact controls**, **164 shared-name requests**, **150 registered nested pairs**, **1,500 lookalikes**, **900 non-FY dense probes**. State exact coverage actually rerun; if fewer cases are possible, explain and do **not** claim the full suite reproduced.
- Target: **0 of those 1,500 unsafe lookalikes access backend**, **0/900 non-fiscal-year probes reach any retrieval or provider**, **750/750 exact controls correctly resolve** and **all 164 shared-name cases refuse**; registered longer names must still resolve correctly. For a substantially different boundary design, clarify which ambiguous probes are conservatively refused and why.
- Add bounded real-index **read-only** smoke requests using the existing cached Qwen encoder, real index and **fake** generation provider only if available locally. Do not run an unscoped 33-second scan or download anything. Verify the exact CIK/FY predicates, zero-row abstention, citation/source integrity. Report tiny local timings honestly; no invented p95/SLA.
- Ensure old B7a fixes remain intact; particularly raw substring lookalikes and organizational suffixes. Test old F1–F4 reproductions and known F5 over-refusal (document, do not fix).

**Important:** This is repair-team verification, **not independent B7d sign-off**. Do not seed/tune on B7d's future fresh blind probes.

## 6. Regression and safety verification

Run, reporting **exact exit code, counts, skips, deselections and failures**:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api" --tb=short
```

Also run relevant grouped targets: B7a identity/empty-evidence, B6 routing, Gate B, concept matching, API deps/service, and any new B7c files. Do not claim all-green if environment-related skips/failures remain. If pandas Windows Application Control or Ollama HTTP 500 recurs, separate environmental evidence from newly introduced regressions. Avoid potentially paid `generation_api` tests; no external calls.

Confirm: protected TEST **0/3**, OpenRouter/external LLM **0**, AWS **0**, downloaded models **0**, index/data writes **0**, full-index rebuild **NO**, aliases **OFF**, classifier **OFF**, CRAG **OFF**, unscoped retrieval **OFF by default**, no weakened guards.

## 7. Required deliverables

Suggested names (adapt only to match repo conventions, report exact paths):

- `tests/test_b7c_identity_boundaries.py` — boundary and comparison red/green tests.
- `tests/test_b7c_year_semantics.py` — fiscal vs calendar/filing/bare-year and window tests.
- `tests/test_b7c_post_guard_abstention.py` — guards, cached/uncached empty approved evidence tests.
- `scripts/validate_group3_b7c_repairs.py` — read-only reproducible repair verifier, deterministic manifest if needed.
- `configs/group3_b7c_regression_manifest.json` — frozen test inputs/seed and hashes, no private data.
- `results/group3_b7c_repair_validation.json` — **aggregates only**, no raw question text, paths, credentials, or PII.
- `project_plan/GROUP3_B7C_IDENTITY_BOUNDARIES_AND_YEAR_SEMANTICS.md` — root causes, changed contracts, before/after B7b counts, red/green evidence, risks and separate component GO/NO-GO.
- `Progress.md` — append-only historical entry. Preserve earlier B7 NO-GO and B7b NO-GO findings; don't rewrite them into success stories.

If a named file already exists, update consistently instead of overwriting unrelated material. Avoid results containing raw DEV questions. Create no large files under tracked paths. No API keys or local personal absolute paths in outputs. Log only metadata/scope labels, not sensitive text.

## 8. Git hygiene and stop conditions

No stage, commit, push, tag, rebase, worktree pruning, `git reset --hard`, `git clean`, mass restore or delete. In particular do not touch the 69 pre-existing deletions, `.env.example`, nine unrelated untracked items, old `RAG-router` worktree, historical B7/B7a/B7b files/results, or ignored artifacts. Produce a precise changed/new-file manifest and `git status --short` summary. Note B7a source was uncommitted at B7b, so separate the **preexisting changes** from changes made by B7c.

**Stop and report NO-GO** if any real wrong-CIK lookup survives, any explicit non-fiscal-year case can be answered with unqualified fiscal-year evidence, any context-security-filtered empty evidence still gets `answered` status, or any accepted shared-name collision starts resolving to one CIK. Do not claim Group 3 complete even if all B7c tests pass.

## 9. Final response template

Conclude with:

1. **B7c repair verdict:** GO / CONDITIONAL GO / NO-GO, separate from Group 3 release status.
2. **Before/after table** for B7b's 735/1,500 lookalike backend accesses; 900/900 non-FY dense searches; post-guard empty evidence; exact controls; shared names; registered longer-name matches.
3. **Implementation summary** with actual files/functions and reason codes, including any unavoidable false-refusal tradeoffs.
4. **Independent-style verifier results** with manifest/hash, real-data sample sizes, backend spy counts, regressions and exact passed/failed/skipped test totals.
5. **Remaining limitations** (open-world company mentions, F5, unsupported calendar/filing periods, classifier/alias disabled, model-independent answer quality not proven).
6. **Safety counters** and Git status; no commit or push.
7. **Explicit next step:** **B7d fresh independent release revalidation**, to be performed in a separate task with new unseen probes and a new GO/NO-GO decision. **Never auto-promote Group 3 or start Group 4.**

The principal optimization target is **eliminating unauthorized backend calls and misleading evidence**, not increasing acceptance rate or maximizing DEV classification metrics.

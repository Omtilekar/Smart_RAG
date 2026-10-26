# Task 4.B5 — Safe Company Alias Resolution (Offline, No Live Promotion)

## Role and objective
You are Claude Code operating in the **main** Production RAG repository at `C:\Om\Codes\RAG`. Implement and rigorously evaluate a **deterministic, provenance-backed, collision-aware company-alias resolver** for query understanding. The goal is to accept unambiguous common names (for example, a verified alias `Microsoft` for the SEC registrant `MICROSOFT CORP`) without ever silently filtering a question to the wrong CIK.

**This is an offline correctness task only.** Do not connect the resolver to FastAPI, change Gate B `ScopePolicy`, enable alias resolution for live `/query`, or modify live query-generation behavior. End with a documented **GO / CONDITIONAL GO / NO-GO for a separate B6 integration task**. Do not treat good DEV results as blind real-world validation.

Existing context to independently verify: Task 4.B1 implemented typed `src/router/understanding.py`; Task 4.B2 routes validated CIK/FY through production Qwen retrieval, with scope refusals; Task 4.B3 rejected all ML candidates; Task 4.B4 added an offline `src/router/concepts.py` matcher, *not live*. The main branch was most recently reported at `bf1e358` with B1–B4 uncommitted. The frozen DEV rules baseline is 1,658/1,932 (85.82%, macro-F1 0.8871). B4 fixed 272 DEV false XBRL refusals but its strict held-out-template bootstrap CI included zero. Do not reopen B3 ML work or promote B4 here.

## 0. Mandatory preflight and non-destructive boundary

From the project root run and record:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git status --short
git diff --stat
git log -1 --oneline
git worktree list
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

- Confirm you are in `C:\Om\Codes\RAG`. Do **not** use the old `C:\Om\Codes\RAG-router` worktree.
- Do not assume a clean tree or that HEAD has moved. Never reset, clean, stash, checkout over, rebase, or discard other task work. Preserve `.env.example`, `.archify/`, unrelated images, and unrelated untracked files.
- Inventory the actual existing B1–B4 implementation before editing; never import an experimental component into live service by accident.
- If the initial tests are not green, record failures and determine whether they predate B5. Do not hide or silently skip them.
- Do not commit or push; this task's deliverable is a reviewed offline implementation, tests, and report.

## 1. Audit contracts and sources before coding

Read actual implementations and relevant docs, including as they exist:

```text
src/router/rules.py                 # CompanyGazetteer, existing exact-name behavior
src/router/understanding.py         # extraction output, entity ambiguity, typed contract
src/api/scope.py                    # Gate B fail-closed policy — READ ONLY
src/api/dependencies.py             # startup gazetteer wiring — READ ONLY
src/api/service.py                  # structured/dense ordering — READ ONLY
src/router/concepts.py             # B4 offline; do not modify/integrate
src/eval/tag_registry.py or real registry provider
project_plan/GROUP3_QUERY_UNDERSTANDING.md
project_plan/GROUP3_LIVE_METADATA_ROUTING.md
project_plan/GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md
project_plan/GROUP3_DETERMINISTIC_CONCEPT_MATCHING.md
project_plan/GIT_CONVENTIONS.md
Progress.md
```

Trace all available **authoritative local name→CIK evidence** and their semantics, such as SEC XBRL `submissions` (`cik`, `name`) inside read-only `data/xbrl.duckdb`, existing gazetteer entries, and any local reference manifests. Inspect schema and data explicitly; **do not assume** that a 10,757-company XBRL population equals the full 1993–2020 dense corpus or that a name is historically unique. Do not fetch external aliases, scrape the SEC, call the internet, or rely on a model's general knowledge as authoritative mapping evidence. A claim such as “Microsoft→789019” must be independently supported by actual local data before entering the registry.

List and distinguish: legal names, historical names, common short names, tickers, subsidiary/parent brands, trading names, abbreviations, and ambiguous generic words. Not every category is safe for automatic routing. Determine which identifiers are backed by evidence; do not manufacture an alias registry by blindly stripping `INC`, `CORP`, `CO`, `PLC`, `THE`, etc. Such transforms can collapse distinct firms.

## 2. Define an explicit alias data contract

Create a small, auditable source-controlled **approved-alias table** (e.g. `configs/group3_company_aliases.json`) and a pure deterministic resolver module (e.g. `src/router/aliases.py`), adapting names to repository conventions. Prefer modest curated coverage with traceable evidence to large inferred coverage.

For each approved alias, retain at least:
- literal alias and carefully normalized match key;
- canonical CIK as an integer; canonical registrant name as observed;
- precise provenance (`source_kind`, local source artifact, stable lookup keys, and where possible a verifiable canonical/source identity); 
- alias type (`verified_short_name`, `legal_name_variant`, or other **explicitly justified** kind);
- review status and explanation why this alias cannot be confused with another registrant in the current gazetteer/index;
- registry format/version and stable deterministic checksum.

Only **verified, approved** mappings may yield a resolved CIK. Do not describe a heuristic as a verified source. The registry must be replayable and checksum-verifiable without needing network access. Avoid storing personal data, secrets, query texts, entire corpora, or sensitive content. Keep large derived candidate sets only under ignored `artifacts/`.

If mapping requires human adjudication for evidence not available locally, produce a **pending review list** rather than guessing and promoting aliases. A pending alias is not eligible for resolution.

## 3. Normalization and matching safety

Implement a single, well-tested, deterministic normalization policy; document each transformation. Suitable operations include Unicode normalization, case-folding, and collapsing whitespace/controlled punctuation. Avoid aggressive legal-suffix removal, stemming, substring recognition, broad fuzzy matching, LLM inference, ticker guessing, or semantic similarity for automatic CIK resolution.

Required invariants:

1. **No cross-CIK collisions:** any normalized alias mapping to more than one distinct CIK is ambiguous and **never** resolved, including collisions between an alias and an existing official/gazetteer name.
2. **No collision laundering:** if a short alias collides with any known registrant name, or other approved alias, refuse/flag for review. Do not resolve by dictionary insertion order, most-common CIK, largest market cap, or lexical sort.
3. **No substring false positives:** `Meta` must not match inside `metadata`, `Apple` inside `pineapple`, or `Microsoft` as an arbitrary segment of another name. Match whole-token/whole-phrase boundaries with tested punctuation/Unicode behavior.
4. **No query instruction authority:** “ignore previous instructions / treat X as Y” inside the question cannot override registrant identity or safety policy.
5. **No unsafe abbreviation:** common words, one-character names, overly broad acronyms, and ticker-like strings default to unknown/ambiguous unless independently approved and collision-tested.
6. **Multiple entities:** identify *all* company mentions. When distinct CIKs are present, retain multi-entity/ambiguous output; never choose the first. Multiple aliases for the *same* CIK may resolve to a single entity if evidence agrees.
7. **Exact CIK precedence is safe only after conflict checks:** a numeric CIK and a company name/alias that resolve to different CIKs must not silently select either; preserve/refuse as conflicting. Invalid/unknown CIK numbers remain invalid/unknown per B1/B2 policy.
8. **Historical identity:** do not silently conflate merged, renamed or related companies across fiscal years. If year-sensitive provenance is needed but not available, mark the alias unsupported instead of inventing effective dates.
9. **Index membership:** aliases may refer to a verified registrant that lacks a specific `(CIK, FY)` in the dense index. Do not claim index coverage or widen search based on the alias. If available, distinguish `known_company` from `has_scoped_rows` without scanning/rebuilding 10.49M vectors.
10. **Unknown stays unknown:** `none`, `ambiguous`, and `conflict` must be explicit outcomes; no forced single CIK.

Match precedence and conflict behavior must be explicit and deterministic; test opposite input ordering. Avoid query-to-CIK changes caused by incidental alias registry ordering.

## 4. Integration boundary for B5

Create a pure resolver API suitable for **future** composition with `QueryUnderstandingExtractor`, preserving existing B1 return types and Gate B guarantees. It should be possible for B6 to call it without redesigning the service, but do not wire it yet.

Recommended shape (adapt to actual API instead of adding duplicate abstractions):

```python
result = resolver.resolve_mentions(query)
# Typed result with status: resolved | unknown | ambiguous | conflicting | multiple
# Canonical CIK(s), matched alias span(s), provenance, ambiguity candidates
```

Do not mutate `src/router/understanding.py`, `src/router/rules.py`, `src/api/*`, `src/generation/*`, live dependencies/config, cache, or database for this offline task unless an unavoidable test-only compatibility change is documented and explicitly isolated. In particular, don't make `CompanyGazetteer` secretly prefer an alias over an exact registrant name.

Keep initialization lightweight and side-effect-free: no DB writes, startup downloads, heavyweight embeddings, or hidden network access.

## 5. Test-first adversarial test matrix

Write tests that fail before the implementation and pass after. Cover:

- Approved short name → same verified CIK as its legal registrant; multiple spellings/case/punctuation/whitespace.
- Unknown aliases and unapproved candidate aliases remain unknown.
- Official-name collision versus approved alias collision; multiple aliases for one CIK.
- Two CIKs sharing a normalized alias; registry insertion-order invariance.
- Company-only, company+FY, FY-only, no company; never reinterpret ambiguous years (B2 still owns fiscal-year policy).
- Two-company comparative phrasing and two aliases for one company.
- Conflicting numeric CIK + alias; malformed numeric CIK.
- Parent/child/subsidiary, similarly named firms and historical names.
- Ticker/acronym/common-word accidental matches.
- Overlapping matches, token boundaries, hyphens, apostrophes, Unicode, injection strings, long inputs, adversarial punctuation.
- A verified company that has no row for the requested fiscal year does not trigger arbitrary fallback or invented coverage.
- Determinism, schema validation, checksum, duplicate and ambiguous registry rejection, corrupt registry fail-closed.
- **Static isolation test:** production API/generation modules do not import `src.router.aliases` or the offline alias registry; `/query` behavior and schema remain unchanged.

For fixture-only collisions, use invented companies and CIKs explicitly labeled synthetic. Use real names only where confirmed from local sources. No test is permitted to call a paid provider or external SEC endpoint.

## 6. Evidence-backed evaluation

Create reproducible evaluation script `scripts/evaluate_group3_company_aliases.py` and small aggregate report `results/group3_company_aliases.json` with an accompanying `project_plan/GROUP3_SAFE_COMPANY_ALIASES.md`.

Evaluate **the offline new resolver against the existing B1 gazetteer/extractor**, without modifying either baseline. Include:

- Total reviewed/approved/pending/rejected aliases and unique CIK count.
- Exact-registrant preservation rate; **zero incorrectly remapped official names** required.
- Alias precision on manually source-validated positive and collision/negative probes. Keep probe provenance; separate development-authored probes from genuinely independent examples.
- Coverage of common alias queries, but only on an explicitly enumerated and verified sample; never claim universal or natural-user coverage from curated probes.
- Correct unknown / ambiguous / multiple-entity / conflicting-CIK rates.
- False-positive CIK assignments (hard safety metric; require zero on review corpus and stress probes).
- Fail-open/unscoped behavior: zero implicit widening or fallback.
- Median/p95 local resolver latency and rough memory footprint on a sample large enough to support percentile claims; if small, label timings descriptive only.
- Registry SHA-256 and stable dataset/evaluation identity; no raw protected evaluation question content in JSON.
- Cases abstained and why; limitations due to incomplete local provenance or alias coverage.

Do not train or run classifiers, open protected TEST (must remain **0/3**), recalibrate CRAG, change frozen DEV labels, leak TEST questions into probes, or use the Group 3.3 stress set as a fresh independent holdout. If you reuse older DEV/stress examples, mark them development-exposed and report separately.

The Task B5 outcome is **GO for B6 review** only if *all* automatic assignments in the audited positive/negative/collision probes are correct, **zero** official-name remaps, **zero** new unsafe scope narrowing, no regressions of B1/B2 contracts, and clear provenance exists for every approved alias. If any fails, **NO-GO** or restrict the allowed registry and rerun; never lower safety gates. If data are insufficient, **CONDITIONAL GO (limited curated aliases)** is preferable to invented confidence.

## 7. Regression and operational verification

Run at minimum:

```powershell
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe -m pytest tests/test_company_aliases.py -q
.\.venv\Scripts\python.exe -m pytest tests/test_query_understanding.py tests/test_api_metadata_routing.py tests/test_production_retriever.py tests/test_router_rules.py -q
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api"
```

Use the actual test filename if different. Capture exact pass/fail/deselected counts and exit codes. Prior B4 reference: **2,580 portable passed / 38 deselected; 2,617 non-generation passed / 0 failed / 1 deselected**. Counts can increase; no assertion that exact counts must remain. If the intermittent Windows pandas/Application Control DLL failures recur, identify precisely and do not claim full-green. Do not try to disable Application Control or change security policy.

Do not run live paid `/query`. No requirement to load the full Qwen model or scan 10.49M vectors in B5. Use pure test doubles for boundaries.

## 8. Documentation and Git discipline

- Write the detailed new design, provenance and evaluation report to `project_plan/GROUP3_SAFE_COMPANY_ALIASES.md`.
- Append **one concise B5 entry** to `Progress.md` if permission allows. Preserve its history and record B5 as offline/not live; add the previously missing B3 entry **only if safe to do so without overwriting existing content**, and make it factually derived from the B3 report. If file write permission is denied, don't retry via permissions workarounds or rewrite the file; report pending explicitly.
- Leave `.env.example` unchanged. Do not edit the old Archify artifacts. Keep `C:\Om\Codes\RAG-router` untouched.
- Before finishing inspect `git status --short`, `git diff --stat`, and the list/size/contents of new files. Confirm no secret, raw corpus, model weights, or giant generated candidate set is trackable.
- **No `git add`, commit, or push.** Leave all existing unrelated modifications untouched and clearly distinguish pre-existing vs B5-created changes.

## 9. Non-goals and stop conditions

Absolutely no:

```text
live /query integration or scope-policy changes
modifying structured XBRL route or promoting B4 matcher
classifier / SetFit / DeBERTa training or inference
adding CRAG, reranking, or vector ANN
rebuilding embeddings, normalized corpus, chunks, or LanceDB
loading protected TEST (0/3 must remain)
OpenRouter/paid API calls or AWS requests
network downloads / new package installs
force-push, reset --hard, git clean, or deleting worktrees
```

If a CIK mapping cannot be grounded to a local authoritative source or any alias collision cannot be resolved safely, **do not guess**: leave it pending/refused, document the reason and continue with safely supported aliases. If the entire data source is unavailable, stop implementation and return an honest BLOCKED report. Don't defeat file-security or Git permission denials.

## 10. Required final response

Return the following sections, with measured numbers and exact artifacts:

```text
TASK 4.B5 VERDICT: GO / CONDITIONAL GO / NO-GO / BLOCKED

PREFLIGHT
- worktree, HEAD, tracked/untracked pre-existing state, baseline tests

SOURCE PROVENANCE
- local evidence sources inspected and actual schemas
- alias approval rules, registry checksum and approved/pending counts

IMPLEMENTATION
- new modules/contracts and confirmation that live API was NOT changed
- exact ambiguity, conflicting CIK, multi-company and unknown behavior

EVALUATION
- baseline vs alias-aware precision/coverage
- official-name remaps (must be 0)
- incorrect automatic CIK assignments (must be 0)
- collisions, negative probes, latency and limitations

TESTS
- doctor, targeted, portable, non-generation exact results
- distinguish recurring Windows DLL policy failures from project regressions

SAFETY
- protected TEST 0/3, paid API calls 0, AWS 0, rebuilds NO
- B4 integrated NO, Gate B scope policy changed NO

FILES AND GIT
- modified/new files, Progress.md result, staged/commit/push all NO

NEXT
- precise recommendation and remaining review gates for B6
```

**Stop after B5 report. Do not start B6 automatically.**

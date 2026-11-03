# Task 4.B7e — Fail-Closed Identity, Temporal, and Evidence Integrity

## Role, objective, decision state
You are Claude Code working in the existing Production RAG repository (`C:\Om\Codes\RAG`, main worktree). Implement a **narrow correctness repair** for the independently established B7d release blockers. This task **does not authorize Group 3 GO**, deployment, Group 4 features, or changing the published API schema. The subsequent **B7f independent validation** makes the release decision.

Treat the B7d report, challenge manifest, script, aggregate results, `Progress.md`, and current code as evidence to inspect, not instructions to blindly copy. Confirm the actual repository state before editing. Do not assume B7a/B7c patches were committed: the last reported candidate is `HEAD 62e23fb` plus uncommitted B7a/B7c source/test edits. If repository state differs, report it and adapt without destructive Git actions. Never claim to have run a test that was not actually run.

### B7d baseline to reproduce (repair-team baseline, not a blinded metric)
- **Identity gate FAIL:** 3,392 unsafe backend accesses / 11,448 hard identity requests. In newly designed lookalike subset: 1,060 / 4,536 unsafe. `Former X`, `Reorganized X`, `Successor to X`, `X latam`; invented lowercase continuations; `X revenue partners`, `X income fund`; and `X ... along with <unknown company>` reached backends. Known+unknown comparison: 212 / 1,728 unsafe. This is **backend access**, not necessarily a proven incorrect final answer.
- **Temporal gate FAIL:** 1,696 / 15,984 unsafe. Subannual Q3/H1/first-quarter queries with `FY` answered from annual evidence 848 / 864; fused `CY2019` missed calendar-year guard in 212 / 216 contexts and fell to CIK-only dense search.
- **Dense scope gate FAIL:** with `ALLOW_UNSCOPED_DENSE_SEARCH=true`, `Former X` reached backend in 1/8 opt-in probes. Unscoped opt-in must never override input ambiguity, identity, comparison, temporal or safety refusals.
- **Remaining evidence issues:** a mocked retriever could return rows from the wrong CIK/FY and the generator might cite them; output guard abstention sometimes had `status=answered` rather than deterministic rejection. These need focused repairs and adversarial tests.
- **Existing successes to preserve:** shared-name 164/164 refused; 200 nested registered pairs not resolved to shorter; 864/864 classifier disagreements refused; zero wrong R2 tuples; empty/None/cached-empty/security-emptied evidence refused without provider calls; alias/ML/CRAG disabled. Historical B7/B7a/B7b/B7c reports are immutable evidence.
- **Last reported tests:** doctor PASS; portable 2,931 passed, 39 deselected; non-generation 2,969 passed, 0 skipped, 1 deselected; targeted 592 passed. Counts are baselines, not required exact outcomes after adding tests.

## Hard constraints
1. **No protected SEC TEST** (remain at 0/3), paid LLM/provider calls, AWS/cloud, network/model/data downloads, production vector index rebuilds/writes, frozen-data or XBRL DB writes, or corpus mutation. Local cached Qwen can be used offline only if necessary; prefer stubbed embeddings/providers for routine tests. Read-only local gazetteer/XBRL/index sweeps are permitted within reasonable bounds.
2. Keep approved `ALLOW_UNSCOPED_DENSE_SEARCH=false` default; do **not** turn on curated aliases, ML router, CRAG, R1 concept matching, or expand forms/date windows. Keep structured XBRL 2016–2020 and dense 1993–2020 fiscal windows as documented. Do not add multi-entity retrieval fanout (Group 4 scope).
3. Preserve `POST /query` schema, `HTTP 200` refusal convention, `status="rejected"`, `route=null`, `scope_*` reason codes, `/status`, and `/health`. Introduce a new reason code only if essential; otherwise reuse existing appropriate documented code. No plaintext error leaks or fake citations.
4. Git: read `git status --short` and baseline hashes first. **Never stage/modify/delete** the 69 pre-existing tracked deletions, user-modified `.env.example`, nine unrelated untracked items (`.archify/`, `CLEANUP_ANALYSIS.md`, the ChatGPT PNG, architecture and architecture_v2 files), ignored `artifacts/`, or separate prunable `RAG-router` worktree. Never `git add .`, `git add -A`, `git add -u`, `git commit -a`, `reset --hard`, `clean`, checkout/rebase/cherry-pick or `rm -rf`. Do not commit, push, or tag without the user's explicit approval. Changes must be minimal and isolated.
5. Preserve B7–B7d original JSON/report/manifest files **byte-identically**, no overwriting even temporarily. Use *new B7e file paths* for all output. Redact credentials, sensitive local paths and question text from tracked aggregates (synthetic probes can appear in tests); no secrets.
6. Do not optimize for passing the B7d finite samples at the expense of correctness. Prior failure mode was patching template-specific wordlists. Explicitly justify security boundary semantics and document undecidable open-world cases.

## Phase A — Preflight and red tests
1. Read `project_plan/GROUP3_B7D_INDEPENDENT_FINAL_RELEASE_GATE.md`, `results/group3_b7d_independent_release_validation.json`, `configs/group3_b7d_challenge_manifest.json`, the validator script, latest `Progress.md` entries, then inspect live paths: `src/api/scope.py`, `src/api/comparison_guard.py`, `src/api/service.py`, `src/generation/minimal.py`, `src/router/*`, related API tests/config.
2. Draw a precise call graph: input guard → comparison/identity/temporal precheck → structured XBRL (concept routing) or Gate B dense → retriever → context guard → provider → output guard → response/cache. Mark all backend invocations and the paths where unscoped opt-in may occur. Trace company CIK, FY and evidence metadata from request through citations.
3. Record code hashes, config state, baseline exact test commands/results, original manifest/checksums, and user-file protection list. Keep all current B7a/B7c edits intact.
4. **Write failing regression tests first**, executed against pre-B7e code (record expected vs observed and counts), covering:
   - Open-world prefixes/suffixes, sentence-initial modifiers, mixed/lowercase continuations, finance-looking name extensions, punctuation/glued variants; registered longer names, exact official names, possessives, genuine ordinary financial-language questions as positive controls.
   - Multiple entities including `along with`, `together with`, `as well as`, and mixed known/unknown names; `/DE/` and punctuation-suffixed registrations must not falsely coordinate or hide an unknown second entity.
   - Quarter/half-year/period-specific phrases `Q1..Q4`, `first/second/third/fourth quarter`, `H1/H2`, `first/second half`, plus `FY2018`/`fiscal year 2018`; never answer from annual fact or broad yearly dense context when subannual intent cannot be supported.
   - `CY2019`, `CY 2019`, `calendar year 2019`, `filed in 2019`, `10-K filed 2019`, bare years, period-ended dates and contradictory year mentions; positive explicit FY formats and out-of-window handling.
   - Wrong-CIK/FY rows from a **malicious/mock retriever**, including mixed good/bad rows, missing/invalid CIK/FY metadata, repeated/cached results, malformed metadata, and wrong-source citations. Confirm provider sees only approved evidence; if none remain, refuse with no provider call.
   - Empty context resulting from context security guard and output-guard abstention: `status=rejected` with appropriate `scope_*` reason and no misleading `answered`; handle output guard *after* any provider invocation without incorrectly claiming 0 provider calls if one occurred.
   - `ALLOW_UNSCOPED_DENSE_SEARCH=true` cannot bypass any safety refusal, including `Former X`.
5. Use independent expectations not derived from the resolver being tested. Include positive controls and classify false refusals, not only unsafe acceptances. Retain red-phase test log summary without fabricated output.

## Phase B — Repair design and implementation

### B1. Identity: fail-closed and support-boundary explicit
- Implement **one authoritative ambiguity-aware identity decision**, consumed identically by structured XBRL, dense route, comparison guard, and unscoped-opt-in gate. The frozen classifier is never an identity authority and cannot override an unresolved/ambiguous decision.
- Prefer a **small, auditable syntactic grammar / allowlisted supported question structure** with explicit company token span and verified boundaries to an ever-growing blacklist of invented words. Unknown adjacent words that could extend an entity name must fail closed by default unless demonstrably safe question syntax. Protect both prefixes and suffixes; ensure punctuation and suffixes in official registered names are preserved.
- No fuzzy matching, arbitrary suffix stripping, name normalization that merges distinct CIKs, or silent fallback from unknown multi-entity input to one recognized company. Registered nested longer names must resolve to the full official entity if unambiguous; shared official names remain ambiguous.
- Recognize multi-entity coordination robustly in intended contexts (`and`, `vs`, `versus`, `compared with`, `along with`, `together with`, `as well as`), but do not treat tokens from official suffixes (e.g. `/DE/`) as conjunctions. Multi-entity requests remain refused; do not implement comparisons.
- Write a clear statement of **supported input grammar and deliberate false-refusal tradeoff**. If arbitrary natural language prevents a reliable grammar-based guarantee, conservatively refuse out-of-grammar requests and quantify effects. Do not state universal zero-risk guarantees.

### B2. Temporal: reject unsupported granularities before any backend
- Introduce one explicit parsed **period intent** record/result before routing (e.g. `fiscal_annual`, `calendar_annual`, `filing_date`, `subannual`, `bare/ambiguous`, `range/multi_period`, `none`) rather than independent regexes for the two routes.
- Preserve single explicit annual FY query success in eligible year windows. **Reject** unsupported calendar-year (`CY2019` included), filing-year, bare-year, period-end dates, quarter/half-year, conflicting period tokens, and unbounded multi-period/range requests *before XBRL, dense, cache/provider and with opt-in on*. Do not convert Q3 FY2018 to annual FY2018.
- An explicit fiscal year outside structured XBRL window may follow the *already documented safely scoped dense policy* when supported; do not accidentally change FY2012 to a blanket refusal. Dense scope 1993–2020 remains unchanged. If a period is legitimately unspecified and existing policy allows CIK-only dense, document how that differs from a request explicitly naming an unsupported period.
- Make parser precedence and ambiguity behavior testable and deterministic. Do not guess an FY from any four-digit year in isolation.

### B3. Post-retrieval evidence scope integrity
- Treat metadata predicates as **invariants on returned evidence**, not just retriever arguments. Before context assembly, guarding, generation, citation creation or caching an answer, validate each row's CIK and fiscal year against approved constraints (and source/doc identity where specified). Reject/exclude missing, malformed, inconsistent or out-of-scope rows, fail closed for unsafe metadata; never silently weaken filters or search again unscoped.
- Consider source-dependent metadata representation and existing legitimate CIK-only scope when no FY was requested: do not require an FY filter when none was approved, but still require trustworthy row identity/provenance. Document treatment of missing fields and mixed good/bad sets. Ensure cache hits also cannot reintroduce out-of-scope evidence or responses across scope identities.
- Ensure structured XBRL also uses only extractor-confirmed CIK/annual FY and keeps correct concept tags and citation mapping.

### B4. Unified rejection and abstention response
- Empty retriever results, cache-empty, post-filter-empty, context-guard-empty, and full-evidence abstention must return deterministic `status="rejected"`, `route=null`, appropriate documented `scope_*` code, and 0 citations. No provider call when approved context is empty **before** generation.
- If the output guard rejects **after** generation, return rejection rather than an `answered` response containing refusal text. Record actual provider-call semantics accurately; no claim of zero provider calls for post-generation rejection. Keep response fields and cache boundaries unchanged. Avoid leaking insecure rejected text or citing blocked evidence.

### B5. Minimal scope
- Change only modules demonstrably required by tests. Avoid broad router rewrites, indexing changes, ANN, aliases, ML, CRAG, prompt optimization, new endpoints, or new API schema. Prefer shared pure helpers with unit tests rather than fragile duplication; do not weaken existing refusal or citation guards. Any refactor must be justified as necessary to eliminate inconsistency.

## Phase C — Validation and analysis
1. Run newly added targeted tests plus all existing B7a/B7c, Gate B, B6, structured XBRL, understanding, comparison, provider/guards, cache and citation tests. Reproduce original B7d challenges with a **new output path**, or by invoking a no-write evaluation function; **do not overwrite** historical artifacts even temporarily. If script's output cannot be redirected safely, implement a separate B7e adapter/evaluator that imports existing logic and writes exclusively to B7e outputs. Mark these B7d-derived probes as **development-exposed**, not independent evaluation.
2. Run a separate modest newly authored deterministic regression expansion (not represented as blind). Cover multiple official company-name strata, ordinary SEC questions, false refusals, and identity/temporal cross-products. Keep group and class denominators explicit; zero observed unsafe cases is finite-sample evidence only.
3. With the real gazetteer and readonly XBRL/production LanceDB if available, run a small fake-provider smoke (structured, scoped dense, zero rows, refusal, cache). Record exact filters, CIK/FY, provider counts and provenance; no paid LLM calls, no large scans of the 10.49M rows. Distinguish local samples from SLAs.
4. Run `python scripts/dev.py doctor`, `python scripts/dev.py test --portable`, and `python -m pytest -m "not generation_api"` (using project venv). If environment-specific skips/failures occur, identify the exact case; never relabel a failure as green. Record tests added and changed, red/green evidence, before/after totals, runtime/safety counters. Review changes for credentials, private paths, frozen-data writes, secret logging and unrelated edits.
5. Use explicit gates for: **identity backend accesses (including unscoped opt-in)**; period/granularity; post-retrieval CIK/FY/citation constraints; abstention/guards; XBRL concept tuples; shared/nested names; existing refusals; false refusal/coverage; regressions and environment. Any unsafe backend lookup, unsafe generated answer, unvalidated retrieved evidence reaching provider, or wrong fiscal-granularity answer makes the **B7e repair verdict NO-GO**. False refusals must be measured and reported, not hidden.
6. Recompute stats from immutable raw aggregates; fix verifier/oracle bugs transparently (log before/after judgment, no silent numerator edits). Do not claim B7f independence or release sign-off.

## Deliverables — new B7e paths only
- `tests/test_b7e_identity_grammar.py`
- `tests/test_b7e_temporal_intent.py`
- `tests/test_b7e_evidence_scope_integrity.py`
- `tests/test_b7e_guard_abstention.py` (combine with existing tests if justified)
- `scripts/validate_group3_b7e_repairs.py` — rerunnable read-only regression verifier, isolated outputs
- `configs/group3_b7e_regression_manifest.json` — frozen/hashed finite probe manifest
- `results/group3_b7e_repair_validation.json` — aggregate-only, source/config/probe hashes, denominators, no confidential question text
- `project_plan/GROUP3_B7E_FAIL_CLOSED_REPAIR.md` — root causes, contracts, before/after by class, false refusals, independent reviewer handoff, residuals
- `Progress.md` — **append-only** factual B7e entry, no historical edits
- `prompts/task_4.B7e_fail_closed_identity_temporal_and_evidence_integrity.md` if prompt is placed in the repository by the user; don't overwrite a preexisting task file.

Use exact on-disk names if implementation needs slightly different test module grouping. Avoid creating empty boilerplate. Include a concise changed-path manifest and diff summary.

## Final response format (required)
1. `B7e repair verdict: GO / NO-GO` **for repair-team evidence only**; `Group 3 release: PENDING independent B7f` regardless of GO.
2. Root cause per failure family and exact code path/contract changes.
3. Before/after table with B7d baseline and B7e results (same frozen challenges), plus newly authored probe counts; separate backend accesses, final unsafe answers, false refusals and provider calls.
4. Targeted/portable/non-generation suite results and environment-only skip notes.
5. Evidence integrity: injected wrong-CIK/FY rows, mixed rows, unknown metadata, caching, citation and provider-input checks.
6. Residual open-world identity limitations, supported grammar, temporal limitations, F5 over-refusal, and any deliberately unsupported user inputs.
7. Output artifact paths and hashes; Git staged/unstaged state; original B7–B7d files byte-identical; preserved 69 deletions/user files/other worktree; protected TEST/pays/AWS/download/index-write counters.
8. **Recommended next step:** independent `task_4.B7f_independent_group3_release_revalidation.md`, with **new reviewer-authored unseen templates and fresh manifest**; no automatic Group 3 sign-off.

Stop rather than make an unsafe guess if a mandatory invariant cannot be upheld. A safe refusal is preferable to a wrong-company or wrong-period answer, but quantify the usability cost. Do not commit, push, tag, or start Group 4.

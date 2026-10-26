# Task 4.B6 — Safety-Gated Production Routing Integration

**Execution target:** Claude Code, in `C:\Om\Codes\RAG` (the main repository only).  
**Task ID:** `task_4.B6_safety_gated_production_routing_integration.md`  
**Phase:** Group 3, production query understanding and routing.  
**Decision authority:** Existing frozen contracts, test evidence, and explicit GO/NO-GO gates below. Do not claim a production success unless verified on the actual runtime path.

## 1. Mission and acceptance philosophy

Integrate **only verified deterministic** improvements from Tasks 4.B4 and 4.B5 into the live `POST /query` service without weakening Group 2/Gate A or Group 3/Gate B protections. Two components have separate release decisions:

- **B4 R2 concept matcher:** eligible for live structured-XBRL routing after proving correct tag, company, FY, fallback, factual lookup, citation/provenance, and security behavior through the actual API path. Never integrate the unsafe B3 R1 variant.
- **B5 curated company aliases:** **conditional**, and must remain offline/disabled unless the independent adjudication, collision repair, multi-company detection, and end-to-end gates all pass. If independence is unavailable, explicitly mark alias promotion **NO-GO**, still complete and validate the concept-only integration, and document the split decision.

A higher match rate is **not** sufficient. No wrong CIK assignment, wrong basic/diluted EPS mapping, silent single-company narrowing, misleading factual answer, cross-scope cache leakage, lost citation, or altered guard behavior is acceptable in safety gates. Fail closed rather than guessing.

**No ML:** B3 selected NO-ML. Do not train, import, load, or promote LogisticRegression, SetFit, DeBERTa, classifier/cascade inference, or CRAG. Leave experimental modules standalone.

## 2. Mandatory preflight and repo safety

From PowerShell:

```powershell
cd C:\Om\Codes\RAG
git status -sb
git worktree list
git log -1 --oneline
git diff --stat
git diff --cached --stat
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
```

1. Inspect `project_plan/PROJECT_EXECUTION.md`, `project_plan/GIT_CONVENTIONS.md`, `Progress.md`, `project_plan/GROUP3_QUERY_UNDERSTANDING.md`, `GROUP3_LIVE_METADATA_ROUTING.md`, `GROUP3_ROUTER_CLASSIFIER_BAKEOFF.md`, `GROUP3_DETERMINISTIC_CONCEPT_MATCHING.md`, and `GROUP3_SAFE_COMPANY_ALIASES.md` (all under `project_plan/` except `Progress.md`). Inspect the actual modules and tests before choosing patch sites. The user-provided completion summaries are hypotheses to verify against disk.
2. Expected historical baseline is `main` at `bf1e358`, with B1–B5 uncommitted; **do not assume** that remains true. Confirm live status. Do not reset, stash, clean, cherry-pick, switch worktrees, or lose any tracked/untracked user work.
3. `C:\Om\Codes\RAG-router` is abandoned and must not be touched. Preserve user-modified `.env.example` exactly; add config documentation somewhere else when necessary. Preserve unrelated untracked files and existing prompt files.
4. Before modifying code, inventory exact Group 3 files and record any unexpected conflicts. **Do not proceed with destructive Git actions.** If a checkpoint is needed, recommend an explicit **path-specific** stage list, show the staged diff, and get authorization before commit/push. Do not use `git add -A` or `git add .`.
5. Baseline from B5 report: doctor PASS; portable **2,645 passed / 38 deselected**; non-generation **2,682 passed / 0 failed / 1 deselected**. These are historical references, not guaranteed current counts. The intermittent pandas/Windows Application Control DLL issue remains environmental and must be reported honestly if encountered.

## 3. Inspect actual call graph; write design before edits

Trace the real `POST /query` path and startup construction (suggested areas: `src/api/app.py`, `dependencies.py`, `service.py`, `scope.py`, `src/router/rules.py`, `understanding.py`, `concepts.py`, `aliases.py`, `src/generation/minimal.py`, `src/retrieval/production.py`, existing XBRL lookup and guards, and caches). Determine from code:

- Which component classifies an XBRL fact versus dense query; which one decides the actual SEC concept/tag; which one resolves CIK and fiscal year for the XBRL lookup; and what order the input, retrieval, context, and output guards run.
- Whether XBRL requests bypass the dense scope policy and what checks still protect them. B4 claims `resolve_xbrl_concept` is called by `classify_intent`; check the exact effect of replacing or augmenting it.
- Current company gazetteer source, duplicate-handling semantics, and how it is shared between XBRL and dense scope. B5 found **53 ambiguous normalized names in local XBRL pairs**, with **41 silently overwritten in the production gazetteer**. Reproduce and explain counts before fixes; they refer to potentially different populations and need not be numerically identical.
- Current result/refusal API schema, UI behavior, status fields, cache key components, query-provider invocation rules, citation integrity, and index/model identity. Do not modify outward schema silently.

Produce a short written design (can be a section in B6 documentation) identifying integration seams, security invariants and rollout choices before implementing them. Use smallest sensible changes; no framework rewrite.

## 4. Gate 1 — Correct official-name/CIK collision behavior BEFORE enabling aliases

1. Construct a **read-only**, deterministic multi-map for company names to all CIKs. Never rely on `dict[name] = cik` last-write-wins. Preserve all verified conflicting mappings and provenance.
2. Fix any production company-lookup implementation that silently chooses a CIK for an exact normalized name shared by multiple registrants. A shared exact name must be **ambiguous**, not guessed, even when aliases are disabled. Exact unambiguous official names retain the same CIK as before. Maintain stable result order independent of input ordering.
3. Ensure that **an alias may never override a verified exact official registrant name**; reject aliases that collide with official names or span names of other CIKs, as established by B5. Explicit CIK plus contradictory company mention must remain `conflicting` or an appropriate existing refusal. Numeric CIK handling must reject malformed/unknown CIKs without inventing identity.
4. Handle any new ambiguity through the existing `scope_*` error code vocabulary, introducing a new code only if essential and backwards-compatible, with UI/tests updated accordingly. Maintain HTTP and response contracts.
5. Test all known collision groups from the real local source read-only, plus permutations, mixed case, punctuation and overlapping mentions. Include a regression that fails against the old silent-overwrite implementation. No accidental widening to unscoped dense retrieval.

## 5. Gate 2 — Comparison and multi-entity detection BEFORE filter acceptance

The B5 report identifies a concrete critical hazard: `"Compare Microsoft and Apple"` may resolve only Microsoft because Apple is intentionally unresolved. Do **not** rely only on the number of successfully resolved CIKs.

- Add an independent, conservative comparison/multiple-entity guard **upstream of any company-filter acceptance**, in the appropriate existing policy boundary. Cover: `compare`, `versus`, `vs`, `between`, `relative to`, `difference`, side-by-side, coordinated companies, multi-year comparisons, year ranges, mixed fiscal/calendar-year terms, and explicitly conflicting CIK/name combinations. These are examples, not an exhaustive list; use bounded, explainable rules.
- Distinguish benign text mentioning comparison idioms from actual multi-entity or multi-period request when feasible. **For ambiguous apparent comparison, refuse** rather than silently narrowing. Reject unsupported fan-out with existing `scope_multi_value_unsupported` semantics. Do not implement fan-out here.
- Specifically assert `"Compare Microsoft and Apple"`, `"Compare Microsoft and <unknown-company>"`, `"Microsoft vs Apple FY2018"`, `"FY2018 vs FY2019 for Microsoft"`, and `"Compare EPS across two companies"` never reach retriever or factual provider as a one-company answer. Add cases where one side is an unresolved/blocked alias, official company, generic phrase, or unknown organization.
- Ensure structured XBRL routing cannot bypass the comparison guard to answer half a comparative question. The check must run after input safety controls and before either XBRL or dense answer selection, without reducing guardrail coverage.
- Preserve the Gate B policy for fiscal-year ambiguity, unsupported forms, multi-value periods, unknown CIKs, and absent company. Defaults stay fail-closed; `ALLOW_UNSCOPED_DENSE_SEARCH` remains opt-in only and must **not** bypass explicit ambiguity/comparison refusals.

## 6. Gate 3 — Independent alias evidence: explicit GO or NO-GO

B5's 31 aliases / 30 CIKs, 49 developer-authored probes, 13,177 official names, and 53 shared normalized names are **not independently human-adjudicated evidence**. Do not relabel developer-origin examples as blind.

**Required before alias promotion:**

1. Obtain independent approval evidence for every alias to be enabled (e.g. externally supplied, non-author adjudication records with exact alias, CIK, legal name, source, reviewer, date, collision risk). The agent's own repeated reasoning, auto-generated probes, or a second scripted review **do not qualify** as independent human verification.
2. Build or receive a **held-out**, independently authored probe set covering aliases, competing CIKs, same-token non-company contexts, mergers, unusual form mentions and comparison phrasing. Do not fabricate the set and call it blind. Mark developer-authored probes honestly as developer-authored.
3. Validate source evidence and checksum/fingerprint from `configs/group3_company_aliases.json`, associated seed/probe files, and `data/xbrl.duckdb` (read-only). Aliases without source support must remain disabled. No fabricated tickers/brands/effective dates.
4. **If independent approval and probes are not present**, alias promotion verdict must be **NO-GO**. Keep the curated registry and resolver offline and disabled by default; preserve the live exact-name resolver except the safety correction for duplicate names. Do not ask to waive this gate or silently self-certify it.
5. If evidence does exist, enable only the independently approved subset, behind an explicit disabled-by-default, validated configuration switch, with tests for off/on behavior and startup artifact checksum/version fail-closed. Document the approved list, rejection/pending list, provenance and exact behavior. Do not modify `.env.example`.

It is entirely acceptable—and likely—to complete B6 with **concept integration GO / alias promotion NO-GO**. Do not hold concept correctness hostage to unverifiable aliases.

## 7. Gate 4 — Integrate B4 R2 carefully into the structured XBRL path

- Use **`src/router/concepts.py`**'s R2 resolution only where the structured XBRL route genuinely consumes a concept/tag. Inspect its typed return values, ambiguity/unknown status, supported FY guard (2016–2020 for the historical DEV evaluation) and whether production XBRL serving has a different actual supported range; never silently assume one equals the other. Check the true XBRL serving coverage and truth-contract semantics.
- The B4 R2 wrapper changed only `no_known_concept_matched` cases and only when exactly one concept and supported fiscal years were present. Preserve that limited override and every prior unanswerable/out-of-scope/advice behavior. Do not use the buggy B3 R1 `rules_with_label_variants` candidate.
- Ensure the XBRL lookup accepts the **exact intended tag** for basic EPS vs diluted EPS and RevenueFromContractWithCustomerExcludingAssessedTax (or the actual exact registry tags; verify file contents rather than assume spellings). A concept's name/label is not enough: trace the actual query into XBRL lookup and verify correct fact selection. No unit swapping or basic/diluted conflation.
- Ambiguous `"basic and diluted EPS"`, bare `"EPS"`, `"net income per share"`, `"net sales"`, bare `"revenue"`, mixed basic/diluted phrasing and unrelated concept mentions must not become falsely supported single-tag factual routes. Correctly typed resolution `ambiguous`/`unknown` should follow the pre-existing safe fallback/refusal policy, **subject to Gate B**; do not force a costly unscoped scan or unsupported structured answer.
- Maintain input guard first, correct scope/period validation for both structured and dense paths, context/output guards, no provider call on refusal, numeric citation integrity, provenance, stable response schema, and unchanged behavior for the other 12 registry tags. Do not assume because R2 improved `classify_intent` that the API consumes the resulting concept correctly.
- Prefer a narrow integration adapter and versioned matcher identity over changing `rules.py` globally. If a runtime flag is appropriate, default to the historical safe behavior until all integration gates pass and document the configured value accurately. Do not invent a rollout that cannot actually be verified.

## 8. API testing matrix and safety assertions

Create new focused tests or extend `tests/test_api_metadata_routing.py`, `tests/test_concept_matching.py`, `tests/test_company_aliases.py`, API service/XBRL tests as appropriate. Tests must be reproducible, network-free, and exercise **real orchestration** (fake provider/retriever and temporary/mock lookup; never a paid model).

Minimum scenarios:

| Scenario | Required property |
|---|---|
| Official unique company + FY, concept from old 12 tags | Same route, tag, and answer/provenance as before |
| Shared exact official company name across two CIKs | Ambiguous refusal, no arbitrary CIK, no retriever/provider |
| Approved or pending alias with alias switch off | No new alias acceptance |
| Independently approved alias with switch on, if allowed | Correct CIK, scope, evidence and cache key |
| Comparison of one known and one unknown company | Refusal, no one-company retrieval or XBRL answer |
| Two known names or CIKs | Existing multi-value refusal, no fan-out |
| Multi-year or year range | Existing refusal, no partial period answer |
| Unsupported form (10-Q / 10-K/A / 8-K / 10-KT) | Existing refusal and code |
| Basic EPS / diluted EPS / contract revenue FY supported | Correct XBRL tag and lookup, citation intact |
| Ambiguous/bare EPS, bare revenue, net sales | No guessed tag or factual answer |
| No match for sound dense filter | No unscoped retry |
| Same query, different effective CIK/FY/switch/matcher policy | No cross-scope cache hit or stale answer |
| Prompt injection and guard regression | Original input/context/output behavior preserved |
| `GET /status`, `GET /health`, UI /query consumer | Honest flags and backward-compatible schema |

Do not claim cache safe based only on source inspection: construct hit/miss instrumentation. If any resolver policy changes cached results, ensure version/scope identity prevents reuse across old/new policy; explicitly test the version boundary or invalidate caches safely. Never flush unrelated user runtime state as a shortcut.

Add property/regression tests for permutation invariance and exact-name precedence, and adversarial phrases such as `"diluted net income per share"`, `"basic and diluted earnings per share"`, `"compare Microsoft and Apple"`, competing-company substrings, malformed numeric CIK, and whole-token boundaries.

## 9. Reproducible evaluation and smoke

1. Reproduce **R0 / R2** on the unchanged frozen 1,932 DEV questions with the project's scorer; cite source/hash and distinguish intent score from factual lookup correctness. Previous B4 reported R0 `1658/1932`, macro-F1 `0.8871`; R2 `0.9990` accuracy, `0.9870` macro-F1, zero newly unsafe XBRL routes, but grouped G1 95% CI lower bound `0.000`. Do **not** claim statistically established generalization or promote untested narrative intents.
2. Compare before/after **actual API routing outcomes** on a small, explicitly documented set containing all three concept repairs, untouched concepts, ambiguities, comparisons, refusal codes, and alias flag off/on when eligible. Distinguish author-created probes from independent data.
3. With user-local production index present and explicitly selected, run a **small bounded live `POST /query` smoke** with the real Qwen production retriever and an isolated fake generation provider; no OpenRouter/other paid calls. Verify selected filters, citation/source metadata, status/route, cache hits/misses, and zero accidental ~33-second unscoped scan. Do not trigger full-index operations or repeat expensive experiments. If the required index is unavailable, skip live smoke with an honest BLOCKED/NOT VERIFIED status; never claim live proof.
4. Record measured timing and sample size for startup alias setup (if enabled), query understanding, routing decision, lookup, scoped search and full `POST /query` separately. Do not extrapolate tiny-sample medians into p95/SLA claims. No need for an unscoped benchmark.
5. Run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_router_rules.py tests/test_concept_matching.py tests/test_company_aliases.py tests/test_api_metadata_routing.py tests/test_query_understanding.py tests/test_api_service.py tests/test_citation_integrity.py -q
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py test --portable
.\.venv\Scripts\python.exe -m pytest -m "not generation_api" --tb=short
```

If a named test path differs on disk, adapt after inspection and report the actual command. Record counts, deselected items, warnings, failures and Windows Application Control behavior separately.

## 10. Formal per-feature gates

Create a concise machine-readable aggregate under `results/group3_b6_integration_review.json` (only small non-sensitive summaries, schema and baseline hashes) and a detailed report under `project_plan/GROUP3_PRODUCTION_ROUTING_INTEGRATION.md`:

**Cross-cutting release blockers:** any wrong CIK, silent multi-company narrowing, lost guard, unsafe concept fact route, cache leakage, lost citation, XBRL/dense confusion, schema break, an actual test regression, protected TEST access, provider call, index mutation or unverifiable test claim.

**Concept GO** only if: correct exact tag and real lookup trace verified for all 3 fixes; independent adversarial synthetic test suite passes; 12 other tags unaffected; ambiguity/fallback correct; regression suites healthy; smoke passes if available. Note that development-set-informed selection and G1 CI lower bound 0 are external-validity limits, not automatic permission to advertise 99.9% production accuracy.

**Alias GO** only if: Gate 1 & Gate 2 pass; every enabled alias independently adjudicated; independently authored blind probes provided and pass; false CIK assignments zero in all tested sets; feature flag defaults off with provenance/version checks and cache isolation; end-to-end tests pass. If any evidence is missing: **alias NO-GO** with continued offline registry, not a half-enabled feature.

**Gate B preservation GO** only if: scoped filters accurate, refusals never reach retrieval or provider, unsupported forms/years/multi-value remain blocked, no fallback to unscoped by accident, dev mode behaves as documented, status/health truthful.

The **overall B6 status must state separately**: `concept_integration`, `company_collision_fix`, `comparison_guard`, `alias_promotion`, `production_smoke`, `portable_regression`, `non_generation_regression`, with GO/NO-GO/BLOCKED as appropriate. Partial success is acceptable. Stop production changes if a safety gate fails; retain test evidence and report the exact blocker.

## 11. Documentation, progress, and Git deliverables

- Append a factual B6 section to `Progress.md` **without rewriting history**. The B3 entry was added retroactively in B5; confirm it is present and do not duplicate it. If write is denied, report that honestly and supply the proposed entry in the B6 report for user approval; do not claim an append succeeded.
- Record actual alias decisions, exact-name collisions, comparison policy, R2 integration seam, feature switches and defaults, result codes, API route behavior, citation test evidence, cache identity, DEV evaluation, bounded runtime measurements, and all known limits.
- Keep artifacts under existing naming conventions: `src/router/`, `src/api/`, `tests/`, `configs/`, `scripts/`, `results/`, `project_plan/`. Don't produce large files in tracked directories. No fake `narrative` or `numeric_narrative` labels.
- Report the complete touched-file list and before/after `git status --short`. **Do not commit or push** absent explicit permission. Do not stage user-modified `.env.example`, unrelated files or old worktree content. Do not alter Docker/AWS, frontend diagrams, or Archify artifacts unless a minimal change is required for correctness of a status indicator; explain any such change.
- Output a short final engineering summary with per-feature gate outcomes, exact regression counts, a few representative XBRL fact/lookups and collision/comparison refusal examples, unresolved blockers, and the next narrowly scoped task.

## 12. Absolute prohibitions

- **Protected SEC TEST: 0/3 must remain 0/3**; do not open the protected TEST split, run official TEST evaluations, inspect sealed questions or infer labels.
- **Zero paid provider calls**, including OpenRouter; use fake provider only. No AWS, S3, deployment, model downloads, installs, embedding rebuild, LanceDB index rebuild, 10.49M-row scan, or CRAG/reranker experiments.
- No new ML classifier or rules/ML cascade in live routing. No retriever search as a fallback for explicitly ambiguous or unsupported queries.
- No blind alias generation, suffix stripping, fuzzy matching, ticker guessing, or source-free historical corporate identity claims.
- Do not silently alter model/index versions, factual source provenance, fiscal-year semantics, HTTP schema or safety guards.
- No dangerous Git cleanup, reset, stash, wholesale staging, commit, push or worktree modification.

**Finish condition:** Deliver a documented, tested, honestly gated integration. Prefer **B4 concept GO plus alias NO-GO** over an unsafe comprehensive promotion.

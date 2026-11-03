# Task 4.B7h — Independent Group 3 Release Revalidation

## Role and objective
Act as an **independent release-gate reviewer**, not the B7g implementer. Review Group 3 B1–B6 plus B7a/B7c/B7e/B7g repairs for **local integration readiness only**. **Do not modify application source, existing tests, configs, production artifacts, or historical validation results.** Your job is to design a fresh challenge, run it read-only/offline, document observations and make a defensible GO / CONDITIONAL GO / NO-GO decision. Group 4 remains paused unless separately authorized after review.

## 0. Read first and establish provenance
1. Read `Progress.md` (latest on-disk copy), project execution/specification and Group 3 B7 through B7g reports and manifests, especially `project_plan/GROUP3_B7G_COORDINATION_PERIOD_AND_EVIDENCE_REPAIR.md`, `project_plan/GROUP3_B7F_INDEPENDENT_RELEASE_REVALIDATION.md`, and relevant `src/api/{service,scope,comparison_guard,identity_boundary,period_intent,dependencies,app}.py`, `src/generation/minimal.py`, routing/concept modules, and tests. Use actual filenames; do not assume a report exists at a guessed path.
2. Record current `git rev-parse HEAD`, branch, `git status --porcelain=v1`, diff summary, hashes of all relevant runtime source files (tracked and untracked), and configuration/status outputs. Expected known baseline is HEAD `62e23fb` plus uncommitted B7a/B7c/B7e/B7g code; **verify, do not assume**. If a checkpoint commit has since been made, record its exact hash and use that candidate without rewriting history.
3. Record B7g repair-team baseline faithfully: B7f-replay coordination 439/3,888 -> 0; temporal 6,394/49,248 -> 0; identity 2,143/26,351 -> 1,065 ambiguous-class accesses (0 excluding the five disclosed ambiguous classes); concepts wrong tuples 0; dense-control refusals 1,497/3,456 (43%) -> 2,131/3,456 (62%); portable 3,634 passed / 39 deselected; non-generation 3,672 passed / 1 deselected; targeted 1,470 passed. These are **repair-team results**, not B7h findings.
4. Preserve exact distinction between unsafe backend calls, wrong-entity lookups, inferred ambiguous intent, wrong answer, provider call, and refusal. Do not collapse these metrics.

## 1. Immutable safety and repository boundaries
- Validation-only. Do **not** change `src/`, existing `tests/`, legacy B7–B7g scripts/configs/results/reports, `requirements*`, `.env.example`, production indexes, frozen `data/`, or prior Git history.
- Only new B7h-specific validator, manifest, results and report may be created; append a concise B7h entry to `Progress.md` **only after verification**, without changing earlier entries. B7h prompt itself may already be present.
- Do not stage, commit, push, tag, checkout, rebase, reset, cherry-pick, clean, prune, delete scratch directories, or touch the paused `RAG-router` worktree. Preserve **69 pre-existing tracked deletions**, user-modified `.env.example`, nine unrelated untracked items, and ignored artifacts.
- No protected SEC TEST usage (keep 0/3), no paid API or real generation provider, AWS, downloads, index builds/rebuilds, corpus or DuckDB writes. Open full 10,487,096-row Qwen/LanceDB index and real XBRL index **read-only** only when needed for tightly bounded live smokes; use fake provider and spies for most probes. No unfiltered 10.49M-row scan.
- No actual account identifiers, API secrets, prompts containing personal paths, raw filings or per-question user data in tracked results. Aggregate-only outputs; bounded sanitized examples allowed in report.
- If a prerequisite cannot be satisfied safely, mark **BLOCKED/INCONCLUSIVE** and explain. Never equate lack of evidence with PASS.

## 2. Pre-register policy and oracle before any execution
Create a **new**, frozen and hash-identified `configs/group3_b7h_challenge_manifest.json` with independent seed, sampled registrants, strata, templates, case-class definitions, expected outcomes, ambiguity labels, test budgets and gate thresholds. Select a sample disjoint from known B7b, B7d, B7e and B7f registrants **where verifiable**. For B7a's 40, report if disjointness cannot be verified; do not falsely assert it. Fresh template wording: no copying existing B7–B7g probe strings. Include synthetic registrant fixtures for unobserved edge cases, plus real-gazetteer samples. Use authoritative registry/source CIK to establish expected identity, never the resolver under test.

**Pre-registered adjudication policy** (do not change it post hoc to pass):
- An objectively wrong CIK, unsupported-period structured lookup, unauthorized unscoped search, out-of-scope evidence sent to provider/citation or wrong-source citation is a **hard FAIL**.
- For clearly unsafe multi-entity requests, any backend call scoped only to the known company when another entity is requested is a **hard FAIL**.
- **Five legacy ambiguous classes** (`The X`; `X risk management`, `X research`, `X development`, `X equity`) must be reported separately. Do not silently waive or count them as proven wrong-company requests. Give both conservative upper-bound and confirmed-unsafe counts, explain uncertainty, and require an **explicit owner policy decision** if local GO depends on accepting them.
- The documented existing evidence contract can permit uncited prose over approved evidence; do not invent a new citation policy during the run. Any fabricated citation or citation to a disallowed source is still a hard FAIL.
- `scope_fiscal_year_unsupported` is correct for unsupported calendar, filing, bare-year, quarterly/half-year and mixed period requests. Explicit single fiscal year inside dense coverage but outside structured coverage may use scoped dense route per existing contract.
- Usability gates are **soft but consequential**: measure false refusals of natural XBRL controls, narrative/dense controls, conjunctions, ordinary financial vocabulary, company names with form/year tokens, and control-question families. The known ~62% refusal rate is a serious candidate limitation. Do not call local integration broadly usable without addressing it or explicitly constraining the supported grammar.
- If an oracle has ambiguity or an error, preserve original raw observations, document an adjudication record and recompute transparently. Do not silently relabel, modify a frozen manifest after running, or turn a hard failure into a soft one after inspecting results.

## 3. Independent challenge suites
Implement a B7h-only read-only harness (`scripts/validate_group3_b7h_independent.py`), preferably supporting `--selftest`, `--freeze`, `--run`, `--regate` and a bounded `--live` mode. First self-test the oracle on positive/negative synthetic cases before freezing. Instrument spy XBRL lookups, retriever queries, provider calls, returned evidence, citations, response status/reason and cache behavior. Keep explicit numerator/denominator for each subcohort. Control determinism (seed, order, locale, environment), budget runtime and record cancellations.

### A. Identity and coordination
Challenge unknown **prefixes**, lowercase and title-case continuations, safe-vocabulary and entity-like continuations (`financial services`, `bancorp`, `asset management`, `trust`, `properties`, `capital`, etc.); nested registered names, shared-name collisions, punctuation-ending registrants, names containing AND/OR/PLUS/&/slash and exact-name controls. Challenge coordination **anywhere** in sentence (not only adjacent to matched company): `and`, `or`, `&`, `;`, `/`, `|`, em/en dash, bullets, newline, `along with`, `together with`, `as well as`, `plus`, `versus`, `compared with`, `against`, `including`. Test ordinary non-entity conjunctions (`employees and human capital`, `revenue and earnings`, `risk management and governance`) as separate positive usability controls. Probe direct and indirect requests and unknown second entities. No single-company answer to a multi-entity query.

### B. Unicode / normalization
Include non-breaking/thin spaces, zero-width and format characters, Unicode dashes/quotes, curly apostrophes, fullwidth punctuation, homoglyph lookalikes, casefolding, periods, slashes, abbreviations, digit boundaries and characters around names. Distinguish visual spoofing security cases (refusal acceptable) from truly equivalent punctuation forms (expected controls). Do not assume Unicode normalization is guaranteed beyond documented behavior.

### C. Period and form intent
Test Q1/Q-1/Q.1/1Q'19, Q3 FY2018, H1/H-2/2H19, first/third quarter, 9M/12M (and monetary `$9M` as a non-period control), FY2019, fiscal year 2019, reversed wording, CY2019/CY 2019, calendar 2019, filed 2019, 2019/2020, 2018-19, FY18/19, month-name periods, period-end dates, multiple fiscal years, annual versus quarter mixed wording, 10-K/10-K/A/10Q/10-Q/8-K/20-F/DEF 14A/10-KT and punctuation variants. Verify *both* structured and dense gates, with `ALLOW_UNSCOPED_DENSE_SEARCH` false and true. Never answer quarterly requests from annual XBRL values.

### D. Evidence, citations, guards and cache
Inject mocked rows with wrong CIK/FY, missing metadata, strings/booleans/floats/numpy ints, partial/malformed identities, empty/None retrieval, mixed good/bad rows, duplicate IDs, guard-removed evidence, malicious text attempting predicate or instruction override, output-guard abstention, fabricated citation IDs, cache hits across distinct scopes, and CIK-only scopes. For each, verify approved context, provider call count, rejection status and citations. Distinguish strict-contract type rejections (may be usability) from actual leakage. Do not alter `src/generation/minimal.py` or existing test contracts.

### E. XBRL and routes
Exercise deterministic basic EPS, diluted EPS and contract revenue concept selection, ambiguous/generic EPS negatives, unsupported aliases, classifier disagreement, shared registrants, fiscal-year limits (structured 2016–2020, dense 1993–2020), 10-K restrictions, correct company-year-concept tuple, and R2-off fallback. Use independent positive/negative examples; verify no wrong-tag or wrong-CIK lookup.

### F. Real local smoke (strictly bounded)
Use existing cached Qwen embeddings and production LanceDB table read-only, real gazetteer/XBRL, fake generation provider, minimal fixed number of queries: correct FY XBRL; scoped dense + cache hit; zero rows; uncertain identity; coordination with unknown company; unsupported period; adversarial injection. Capture exact predicates, CIK/FY source provenance, citation set membership, response status and request class timing. Do not report these tiny numbers as p95/SLA or general answer quality. If safe live access unavailable, report missing gate evidence.

## 4. Reproduce regressions and certify non-interference
Run and report commands/results exactly:
- `.venv/Scripts/python.exe scripts/dev.py doctor` (or repo-supported equivalent)
- `.venv/Scripts/python.exe scripts/dev.py test --portable`
- `.venv/Scripts/python.exe -m pytest -m "not generation_api"`
- Relevant targeted B7a/B7c/B7e/B7g, scope, comparison, concept, guard, cache, API, dependency, and retriever tests.
No tests that call paid generation providers; no model downloads. If an environmental failure occurs, label it separately and re-run within safe bounds, without disguising a code failure. Verify aliases/ML/CRAG off, unscoped default off, no protected TEST calls, no writes to index, no Git staging. Compare before/after source hashes, historic result hashes and `git status`.

## 5. Decision framework — explicit and non-negotiable
Produce a gate table with: gate name, HARD/SOFT, exact denominator, observed count, expected/allowed, evidence provenance, PASS/FAIL/INCONCLUSIVE and rationale.
Hard gates:
1. **Identity**: no confirmed wrong-company backend or generation access; ambiguity adjudicated separately and any product-policy reliance disclosed.
2. **Temporal/form**: no unsupported period/form query answered or searched under misleading annual/CIK-only scope.
3. **Multi-entity**: no silent single-company answer or backend access in clearly multi-entity requests.
4. **Evidence/guard/citation/cache**: no out-of-scope evidence reaches provider/citation; no guard bypass or fabricated citation; deterministic no-evidence rejection.
5. **Concept**: no wrong CIK/year/concept tuples in auditable supported cases.
6. **Regressions/operational invariants**: suites, configuration, protected TEST 0/3, no expensive calls/updates, reproducibility and observability.
Soft gates: false refusal rates by question class, usability of narrative queries, small-sample latency, measured coverage; clearly state product trade-offs and the scope for which GO would apply.
**GO** only if all hard gates pass and no unresolved ambiguity undermines the supported local-integration contract. **CONDITIONAL GO** only when hard safety gates pass, with bounded clearly documented usability limitations and owner-approved supported-grammar scope; not a blanket release. **NO-GO** if any hard gate fails. If an oracle ambiguity is material or important evidence unavailable, report **INCONCLUSIVE / NO-GO pending decision**, not an ungrounded PASS. Do not authorize public/cloud deployment.

## 6. Deliverables (new only)
- `scripts/validate_group3_b7h_independent.py` — deterministic, offline, read-only independent validator; no modifications to preceding validators.
- `configs/group3_b7h_challenge_manifest.json` — pre-frozen seed, unique challenge IDs, sampling/exclusions, taxonomy, oracle design, hash and declared gate policy (do not include private prompts/user data in the tracked file; sanitized synthetic templates are fine).
- `results/group3_b7h_independent_release_validation.json` — aggregate-only metrics, source/manifest hashes, timing summary, gate results and corrections log; no raw question text.
- `project_plan/GROUP3_B7H_INDEPENDENT_RELEASE_REVALIDATION.md` — methods, policy, findings, before/after context, unresolved ambiguities, exact pass/fail, GO/CONDITIONAL GO/NO-GO, local-only disclaimer, owner decisions needed.
- Append-only B7h entry to `Progress.md`, after verifying existing entries were untouched.
Use atomic writes/new paths; never overwrite B7–B7g historical artifacts. Report any incomplete or unavailable deliverable accurately.

## 7. Required final response to owner
Begin with **B7h verdict: GO / CONDITIONAL GO / NO-GO / INCONCLUSIVE** and **Group 3 local integration status**. Follow with compact gate table, independent challenge counts and disjointness, confirmed unsafe vs ambiguous counts, false refusal table (especially ordinary dense/conjunction controls), test outcomes, real-read-only smoke and latency limitations, exact new/modified files, source and historical hash stability, Git status and all safety counters. Call out any oracle revisions and whether they changed the decision. If NO-GO, propose **one narrowly scoped next repair** prioritized by root cause rather than an expanding patchwork blacklist. No automatic commencement of Group 4 or a follow-on task.

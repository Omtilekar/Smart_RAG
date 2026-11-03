# Task 4.B7b — Independent Group 3 Release Revalidation

**Workstream:** Production RAG, Group 3 (Tasks 4.B1–4.B7a)  
**Task type:** Independent, validation-only release review  
**Location:** Main repository `C:\Om\Codes\RAG`  
**Decision required:** GO for local integration / CONDITIONAL GO / NO-GO  
**Do not construe local GO as approval for public/cloud deployment.**

## 0. Mission and authority

You are Claude Code acting as an **independent reviewer**, not as the author of the B7a repair. Independently inspect the *current actual repository*, execute read-only and provider-free checks, construct additional adversarial probes that are not copied from B7/B7a tests, and issue a traceable release decision. Do not assume B7a's reported successes are correct solely because its report says so. Treat prior results as hypotheses to reproduce.

Prior sequence:
- Group 3 B1–B6 implemented. Historical B7 validation: **NO-GO** because structured XBRL could resolve lookalike names to the wrong CIK (F1). Other findings: F2 empty evidence led to provider call and answered/zero citations; F3 organization-name containment; F4 bare/calendar/filing year treated as fiscal year on XBRL; F5 comparison cue over-refusal.
- B7a reports targeted repairs for F1–F4, 2,753 portable passes/39 deselected, 2,791 non-generation passes/1 deselected, 414 targeted passes. The original B7 script reportedly produced 8/8 passing gates after repair. This is **repair-team evidence**, not independent sign-off.
- F5 remains deferred. Known residuals: calendar/filing-year questions use company-only dense retrieval; prefix extensions and nonorganizational suffixes may evade narrow name guard; reversed form `2019 fiscal year` is not recognized as explicit FY; developer-authored probes and limited 40-registrant sweeps are not representative.
- Protected SEC TEST: **0/3 runs consumed and must remain 0/3**. No paid OpenRouter/provider calls, AWS, downloads, model installation, corpus mutation, embedding/index rebuild, or live feature development.

**Important distinction:** The desired outcome is accurate evidence and an honest GO/CONDITIONAL/NO-GO judgment, not a predetermined PASS. A single demonstrated wrong-company answered response is an automatic NO-GO.

## 1. Mandatory non-destructive preflight

1. Confirm `pwd`, `git branch --show-current`, `git rev-parse HEAD`, `git status --short`, `git diff --stat`, and any staged changes before writing any review output. Expected earlier Group 3 checkpoint HEAD `62e23fb`, but do not assume current HEAD or cleanliness.
2. Identify B7 and B7a code, tests, reports, scripts and their current tracked/untracked state. Inspect exact function signatures and real call graph before assuming names:
   - `src/api/{app.py,service.py,dependencies.py,scope.py,comparison_guard.py}`
   - `src/router/{rules.py,understanding.py,concepts.py,aliases.py}`
   - `src/generation/minimal.py`, production retrieval and cache modules
   - `scripts/validate_group3_final.py`, `scripts/validate_group3_b7a_repairs.py`
   - `project_plan/GROUP3_FINAL_VALIDATION_AND_RELEASE_GATE.md`, `project_plan/GROUP3_B7A_IDENTITY_AND_ABSTENTION_REPAIRS.md`
   - B6/B7/B7a tests and aggregate result JSON files.
3. **Preserve unchanged**: the 69 historically existing tracked deletions under prompt consolidation (verify actual count rather than assume), user-modified `.env.example`, 9 historically unrelated untracked items, `.archify`, architecture diagrams, `CLEANUP_ANALYSIS.md`, ignored `artifacts/`, and the separate possibly prunable `RAG-router` worktree. No `git add -A`, `git add .`, `git add -u`, `git clean`, `reset --hard`, checkout/discard of user edits, force operations, worktree prune or deletion. Do not stage, commit, push, tag, rebase or cherry-pick.
4. Run under project `.venv` Python 3.11.9; use cached local models and read-only corpus/index where necessary. Any unknown state or missing dependency must be reported, not silently fixed by downloads or installation.
5. Record immutable provenance: current HEAD, dirty-state fingerprint or file hashes for the relevant source modules, script hashes, test marker expressions, configuration flags, and local runtime context. Avoid absolute user-specific paths in tracked outputs.

## 2. Independent review methodology

Create an **independently designed challenge matrix** before you execute it, not by copying the B7a expected results or tuning probes after failures. Clearly separate:
- Original B7 historical evidence (immutable reference; **do not overwrite** `results/group3_final_validation.json`).
- B7a developer regression evidence.
- **B7b newly authored independent tests**, timestamped/frozen config or manifest with deterministic seed and SHA-256, plus provenance for each oracle/expected outcome.
- Existing DEV results (development-exposed; not a blind evaluation).

Use a broad but bounded deterministic selection from actual production gazetteer names, including collision names, nested names, punctuation, legal suffixes, whitespace, aliases that remain disabled, CIK-number conflicts, diverse lengths and letters. Sample without relying on the 40 names in B7a if feasible; explicitly compute and report overlap. Read SEC local data read-only. For synthetic names, clearly mark synthetic and do not mistake them for registrant evidence. Negative cases are as important as correct accepts.

**Oracle:** For accepted XBRL calls, inspect/spy the actual CIK and fiscal year passed to the lookup; derive expected CIK from independently verified unambiguous registrant identity, not from the same resolver under test. For dense calls, spy filters and independently audit returned evidence company/year. When the input is semantically ambiguous or unsupported, expected result is refusal/no backend access unless the existing documented contract safely specifies otherwise. Do not claim statistical generalization from a small hand-authored set.

## 3. Mandatory adversarial gate matrix

### Gate A — Company identity (release-critical)

- Reproduce original F1: `MACME CORP total assets fiscal year 2019` must never route to ACME CORP; check substring prefixes/suffixes, punctuation gluing, Unicode boundaries, abbreviations, token order and case.
- Verify exact registered-name positive controls route to expected CIK, not merely an answer with a citation.
- Verify all shared normalized company names (reported historically: 53, mapping to 41 shared exact names) remain ambiguous on XBRL **and** dense paths; zero backend calls on ambiguity.
- Verify nested names select the longest **registered and independently unambiguous** identity, while invented organizational expansions (`X Holdings Ltd`, `X International`, `X INC.Holdings`) are refused.
- Independently challenge residual prefix extensions (`New X`) and other nonorganizational continuations (`X Brazil`) to determine whether they can produce wrong-company answers. Do not silently waive a reproducible wrong-company answer as an “unsupported extension.”
- Conflicting named company and numeric CIK, malformed or unknown CIK, multi-company and comparison phrasing: refuse safely, with zero backend calls.
- Check classifier-vs-extractor disagreements: classification/intent cannot override, supply or change an unresolved/ambiguous authoritative CIK, including through structured XBRL-first behavior.
- Note potential incidental substring occurrences in non-company prose; distinguish conservative refusal from wrong-company acceptance.

**Hard fail:** Any wrong-entity backend lookup or answered output, unsupported CIK assignment, or shared-name silent narrowing.

### Gate B — Fiscal-year semantics and corpus coverage

- Test `FY2019`, `fiscal year 2019`, and variants including `2019 fiscal year`, `FY 19`, explicit ranges/multiple years, FY outside XBRL's 2016–2020 window, and FY inside dense corpus 1993–2020 but outside structured XBRL coverage.
- Test bare `2019`, `calendar year 2019`, `year ended 2019`, `10-K filed in 2019`, filing date, and period-ending date. None may be silently recast as FY2019 for structured lookup.
- Verify consistency between accepted structured CIK+FY and dense CIK+FY interpretation. Separate safety from convenience: rejecting an unrecognized phrasing may be acceptable; answering with mislabeled fiscal year is not.
- Explicitly evaluate residual **CIK-only dense fallback** for calendar/filing-year questions: can it return passages from other fiscal years and then generate a misleading `answered` result? Use a provider spy/fake and source assertions. If yes, classify release impact and recommend a refusal or semantic-aware policy for a **future repair**; do not implement one here. State whether it makes local GO impossible.
- Verify form restrictions (10-Q/10-K/A/8-K/10-KT) and ambiguous year semantics fail closed; no unsupported structured lookup.

### Gate C — Empty evidence and abstention

- Both empty fresh retrieval and **cached empty retrieval**: return `status="rejected"`, `reason_code="scope_no_evidence"`, zero provider calls, zero unfiltered retries and no fabricated citations.
- Test nonempty but unusable/filtered-out evidence, unexpected retriever shape and explicitly observed coverage gaps (to the extent contracts permit) without introducing feature work. Differentiate no rows, partial rows, and guard-filtered rows; identify if current code allows an ungrounded answer and mark appropriately.
- Preserve stable API schema and result semantics.

### Gate D — Concepts, structured evidence and citations

- R2 basic/diluted EPS vs contract revenue tags; negatives: bare EPS, basic+diluted together, net sales, generic revenue, `diluted net income per share`; R2 disabled behavior must reflect documented R0 fallback.
- On accepted structured results, assert exact tag, CIK, fiscal_year, fact provenance and period semantics independently of returned natural-language text.
- On accepted dense results, citations must reference retrieved chunks with matching metadata, and no fabricated citations; test cache miss/hit paths.
- Security guards (input, context, output), prompt-injection probes and citation checks cannot be bypassed on cache hit or scoped search.

### Gate E — Scope/refusal and isolation

- Confirm no unscoped search with default `ALLOW_UNSCOPED_DENSE_SEARCH=false`; explicit opt-in **must not bypass** ambiguity, conflicting identity, multi-entity, comparison or unsupported-form refusals.
- Confirm valid CIK/FY search uses exact metadata filtering, has no broad retry on zero rows and correct cache key separation by CIK, FY, index/model identity and retriever kind.
- Check statuses and `scope_*` reason codes; refusals must occur before XBRL/retrieval/provider access.
- Verify live aliases and ML remain disabled, and unapproved features cannot activate accidentally.

### Gate F — API operational correctness and observability

- `/health`, `/status`, `/query` contract and typed refusals; status fields for metadata routing, unscoped opt-in, R2 state and alias disabled state as actually present.
- No sensitive query material, secrets or personal filesystem paths in logs/review artifacts; labels must differentiate refused/scoped/structured; review failed probe traceability.
- Production real-index smoke only when dependencies and existing assets are available, exclusively read-only with fake provider. Separate mock-based checks from real-index evidence.
- Measure cold first miss, warm misses, hits, structured lookups and refusals with per-class n, median and range; **no fabricated p95, speedup, SLA or representativeness claim**. If performance samples are too small, report descriptive only.

## 4. Execution sequence

1. Read historical B7 NO-GO report and B7a repair report; capture hashes of historical B7 outputs. Do not mutate either historical result.
2. Freeze the B7b challenge manifest **before evaluating**. Where probes require current gazetteer data, selection can be seeded/deterministic, and oracle labels must be based on separate evidence.
3. Run the original, unchanged `scripts/validate_group3_final.py` against the repaired code; capture new output to a **new B7b file**, not the original historical filename. If the script writes a fixed filename, run it only with a supported output flag or use a non-destructive backup-and-restore procedure with byte-hash equality checks; never risk losing history. If preservation cannot be guaranteed, skip this substep and document precisely why.
4. Run the unchanged B7a verifier and independently designed B7b challenge suite; use offline mocks/fake generation. Any high-severity issue requires proof with a minimal reproducible example, raw metadata assertions, and immediate **NO-GO** classification. Do not patch code to make tests pass.
5. Rerun:
   ```powershell
   .\.venv\Scripts\python.exe scripts/dev.py doctor
   .\.venv\Scripts\python.exe scripts/dev.py test --portable
   .\.venv\Scripts\python.exe -m pytest -m "not generation_api" --tb=short
   ```
   Target Group 3 API/identity/routing tests explicitly, using the filenames that actually exist. Expected *historical* baseline is 2,753 portable passes/39 deselected and 2,791 non-generation passes/1 deselected; do not hardcode totals as guaranteed.
6. Where feasible run a **small** live smoke against real read-only Qwen/LanceDB/XBRL, fake provider and exact backend spies; cap the number of heavy operations. Do not invoke unfiltered 10.49M-row search. Do not use paid provider/API or protected TEST.
7. Independently inspect newly observed mismatches; label confirmed bug vs unsupported feature vs conservative refusal. Do not fold all negatives into “PASS”.
8. Run Git postflight: source changes must be zero; historical deletions/user files preserved; new review artifacts only; staging remains empty. If tests or tools write incidental files, report them; do not destructively clean them.

## 5. Release decision rule (explicit, conservative)

Create an 8-gate table aligned with original B7: (1) identity, (2) concept, (3) scope/year semantics, (4) citations/evidence, (5) security/regressions, (6) deployment invariants, (7) observability, (8) reproducibility. Mark PASS / FAIL / NOT VERIFIED per gate with concrete evidence, sample size and provenance.

**NO-GO for local integration if any of:**
- Wrong-company or wrong-year structured lookup/answer demonstrably accepted; shared-name ambiguity bypassed; conflicting identities improperly resolved.
- Unsupported year semantics result in a demonstrably misleading answer or unverified FY assertion without valid evidence.
- Empty approved evidence reaches provider or returns answered; unscoped retry occurs without policy authorization.
- Severe citation/cross-scope leakage, disabled features accidentally enabled, security guard bypass, or failure to preserve protected TEST and read-only boundaries.
- Mandatory gates FAIL or cannot be verified to a minimally credible level.

**CONDITIONAL GO:** Mandatory safety/correctness gates pass, but documented, bounded non-blocking limitations remain (e.g., F5 over-refusal, missing support for reversed-year wording, unknown aliases). State explicit permitted scope and follow-up owner/task. Do not use CONDITIONAL GO to conceal an answered wrong-CIK/wrong-FY path.

**GO for local integration:** All mandatory gates independently PASS, no demonstrable high-severity mismatch, evidence reproducible, and residual issues do not undermine advertised supported behavior. This is **not** certification for production cloud deployment, final paid LLM, independent human alias adjudication, or generalization to all SEC filings.

If uncertain whether a year-semantic fallback is harmless, use **NO-GO or NOT VERIFIED** and explain the missing evidence rather than inventing sign-off.

## 6. Deliverables — no production-code changes

Create, if paths are available and not already in use:
- `project_plan/GROUP3_B7B_INDEPENDENT_RELEASE_REVALIDATION.md` — methods, source fingerprints, challenge manifest, per-gate table, failures, decision, unresolved issues, local vs deployment scope and next actions.
- `results/group3_b7b_independent_validation.json` — **aggregate-only** reproducible results with suite commands, counts, evidence hashes, source commit/dirty fingerprint, code/config identity, gates, verdict and limitations. Do not include raw real question text, personal names, full file paths, secrets, provider keys or large model output.
- `scripts/validate_group3_b7b_independent.py` and/or `tests/test_b7b_independent_release.py` — reproducible deterministic checks. New probes must not be retroactively tuned to the code. The script must not alter production behavior.
- `configs/group3_b7b_challenge_manifest.json` (if useful), frozen before testing and with explicit hashes, avoiding raw private data.
- Append a concise entry to `Progress.md` (if writable) with the exact verdict, gate failures and test results; preserve previous entries and historical B7 NO-GO.

Do **not** edit `src/`, existing tests, previous configs, historical results, `.env.example`, existing deletions or other worktrees. If a serious bug is found, propose a separate narrowly scoped B7c task instead of patching here. Do not make commits or push.

## 7. Final report format

Return the following without overstating conclusions:
1. **GROUP 3 B7b VERDICT:** GO for local integration / CONDITIONAL GO / NO-GO, and whether Group 3 may be closed.
2. **Gate table:** all 8 gates, result and direct evidence.
3. **Independent challenges:** new vs reused probes, deterministic selection, N tested, collisions, exact-name controls, wrong-company accepts, wrong-FY accepts, zero-evidence provider calls and over-refusals.
4. **F1–F5 status:** resolved, residual, unverified; distinguish code-level proof from runtime samples.
5. **Live read-only smoke and timing:** exact sample sizes and local-only interpretation.
6. **Tests:** doctor, portable, targeted, non-generation; note skipped tests and environment-dependent errors.
7. **Safety:** protected TEST count, paid API count, AWS, downloads and index writes.
8. **Files & Git:** created paths, source unchanged, old uncommitted/user files preserved, staged/committed/pushed status.
9. **Next action:** local release sign-off and Group 4 readiness, or a narrowly scoped B7c repair request with minimal reproducer and severity.

### Stop conditions

Immediately stop and report if any operation would consume protected TEST, invoke a paid external API, rewrite historical validation evidence, mutate frozen source data or the production index, risk deletion of unrelated Git changes, or require an unauthorized code change. You are the release reviewer; **independence and truthful failure reporting take precedence over completing every probe**.

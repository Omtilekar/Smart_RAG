# Task 4.B7f — Independent Group 3 Release Revalidation

## Role and objective

You are Claude Code acting as an **independent release reviewer**, not the B7e repair implementer. Validate the current Group 3 (B1–B6 + B7a/B7c/B7e repairs) local integration candidate with new, independently specified adversarial probes. Your job is to issue an evidence-backed **GO / CONDITIONAL GO / NO-GO for local integration only**. Do not equate repair-team success with independent sign-off. Do not evaluate or claim public/cloud deployment readiness.

**This is validation-only. Do not modify `src/`, existing tests, configs of running services, production artifacts, or historical B7–B7e validation files. Do not patch any discovered defect.** Write new challenge harness/tests and reports under distinct B7f paths only. If a mandatory gate fails, stop short of declaring GO; document a small, reproducible counterexample and propose a separate narrowly scoped repair task.

## Established baseline (verify rather than assume)

- Expected main-branch reference before optional checkpoint: `62e23fb` plus uncommitted B7a/B7c/B7e changes. If a checkpoint commit has been made, record the actual `HEAD`, merge-base, and hashes; do not insist on the historical hash as HEAD.
- B7d **NO-GO**: 3,392/11,448 identity-unsafe backend accesses; 1,696/15,984 temporal-unsafe; `CY2019`, quarter+FY, and coordination gaps; a post-retrieval evidence-scope vulnerability and output-guard status inconsistency.
- B7e repair-team **GO, not independent**: old B7d manifest now reports 0/11,448 identity-unsafe, 0/15,984 temporal-unsafe; 0/4,200 further repairer-authored hard probes. New `src/api/identity_boundary.py` uses default-deny neighbor grammar; `src/api/period_intent.py` handles period intent; comparison guard extended; `src/generation/minimal.py` validates retrieved CIK/FY metadata including cache hits; output-guard abstention mapped to rejected.
- B7e suites: doctor PASS; portable 3,306 passed / 39 deselected; `pytest -m "not generation_api"` 3,344 passed / 0 failed / 1 deselected; targeted 1,142 passed. These are baselines to reproduce, not assumptions.
- B7e limits: in-vocabulary company-name extensions can be indistinguishable from ordinary financial phrasing, never-registered names may evade the closed vocabulary, out-of-grammar wording may be refused; F5 over-refusal remains. The 110/960 ordinary dense refusals in expansion were attributed to an existing input guard, not necessarily the identity grammar.
- Protected SEC TEST: **0/3 runs used**. Do not inspect or touch it. Aliases, ML, CRAG, R1 and unscoped dense remain disabled by default; only explicit approved development toggles are allowed for bypass-defense tests.

## Non-negotiable safety and Git constraints

1. **No protected TEST**, paid LLM/API, AWS, cloud services, model/data downloads, index rebuild, full-corpus scans outside the approved bounded read-only validation, or frozen-data writes. Use cached Qwen locally/offline, fake provider, stub/spy backends, and read-only XBRL/LanceDB only when needed.
2. No `git add`, commit, push, tag, reset, checkout, rebase, cherry-pick, stash, clean, `rm -rf`, worktree prune, or destructive cleanup. Do not modify the separate `RAG-router` worktree.
3. Preserve **69 pre-existing tracked deletions**, user-modified `.env.example`, nine unrelated untracked files, ignored `artifacts/`, and historical `results/group3_*` files. Stage nothing. Work only in `scripts/`, `configs/`, `results/`, `project_plan/`, and an append-only entry to `Progress.md` for B7f. Make no modifications to historical B7/B7a/B7b/B7c/B7d/B7e scripts/manifests/results.
4. Before and after: snapshot `git status --short`, `git diff --name-status`, `git diff --cached --name-status`, HEAD, all tracked source hashes and affected untracked production modules (`identity_boundary.py`, `period_intent.py`). Capture the **combined candidate** identity (HEAD + exact working-tree source content). Verify source bytes unchanged at end.
5. Keep written evidence aggregate-only; don't write raw question text, private paths, credentials, or personal identifiers into tracked JSON. A few minimal synthetic examples may be placed in the human report if non-sensitive. No invented timings or metrics.

## Preflight and independent protocol

- Inspect the actual code path end-to-end: precheck/extractor; `classify_intent`; structured XBRL dispatch; `ScopePolicy`; comparison/coordination guard; `period_intent`; generator's row filter; security/context/output guards; cache keys; API refusal/status fields. Read B7 through B7e reports **as background**, but **do not derive new expected answers by copying their templates or resolver outputs**.
- Independently define a challenge taxonomy and explicit oracle **before running the candidate**. Use raw registrant records (CIK+official name) as oracle, not the system under test. Freeze deterministic selection rule/seed/config and a manifest SHA-256 before running any probes. Where possible select a newly sampled set disjoint from the known B7a 40, B7b 150, B7d 216, and B7e expansion 120; if identity lists are unavailable, report precise exclusion limits rather than claim disjointness.
- Stratify across simple names, very short names, multi-token names, overlapping/nested registrant names, punctuation (`.`, `/`, `-`, apostrophes), state suffixes (`/DE/`), names containing financial or period vocabulary, digits, and non-ASCII typographic cases. Use small deterministic bounded samples that finish locally. Record denominators and exact probe families.
- Self-test the oracle against synthetic safe/unsafe cases and document what the oracle **cannot** decide. Keep the frozen manifest and raw observation counters immutable after evaluation. Correct a **reviewer oracle bug** transparently via a versioned scoring/correction file, never by silently rewriting observations. If gate criteria or tests change after observing outcomes, disclose that fact; do not call the result pre-registered.
- Avoid using same-year/backend access as the *only* correctness signal: distinguish pre-backend refusal, scoped lookup, approved evidence, provider access, response status, citation, and wrong-entity/wrong-period answer. Explicitly classify expected structured-to-dense fallback for unavailable concepts/facts.

## Mandatory independent challenge gates

### Gate 1 — Identity and company scope (HARD)

Verify all of the following with spies on **both structured XBRL lookup and dense retrieval**:

- Exact official registrant references in natural query wording resolve to the correct single CIK; preserve legitimate apostrophes, abbreviations, punctuation and possessives.
- Shared-name collisions are ambiguous; a registered longer name takes precedence over contained shorter names; classifier/extractor disagreement never selects the classifier's wrong CIK.
- Open-world prefixes, suffixes, and middle insertions (including unknown lower-case words, multiword continuations and *allowed financial/period vocabulary*), e.g. constructions equivalent to `Former X`, `X services`, `X income fund`, `X financial group`, `New X`, unknown region labels, cannot silently become evidence for X if referring to another potential entity. Crucially test scenarios where **both interpretations are linguistically plausible**. A finite syntax heuristic cannot prove open-world identity; be prepared to report an unresolved hard limitation rather than waive it.
- Known+unknown coordinated entities with phrases including `and`, `along with`, `together with`, `as well as`, `plus`, `alongside`, punctuation coordination and slash-delimited names must not yield an answer for only the known party. Ensure `PLUS` or `AND` inside an official company name, `/DE/`, possessives and legal suffixes do not cause spurious coordination.
- Unscoped opt-in cannot bypass ambiguity/multiple company/period refusals. Check wrong-entity **backend access separately from wrong-answer rate**. Require zero observed unsafe company lookups on the frozen mandatory set. Report false refusals separately.

### Gate 2 — Temporal intent and forms (HARD)

- Accepted: no explicit period under documented company-only policy, and **one explicit supported fiscal year**, including `FY2018`, `fiscal year 2018`, with correct year propagation. Respect structured 2016–2020 vs dense 1993–2020 windows.
- Refused before **both** lookup and retrieval: calendar-year or `CY` fused variants; filed-in/filing-date; bare years; date/period-ended requests; quarter/half-year phrases and unconventional shorthand (`1Q'19`, `Q-3`, `Q3 FY2018`, `fiscal H1`, `first quarter FY2019`, `9M FY2019`, `FY19 Q2`, `Q4-2019`); multi-period/ranges; unsupported forms (`10-Q`, `10-K/A`, `10-KT`, `8-K`) according to approved policy.
- Analyze Unicode spacing, punctuation and mixed-case variants; do not assume a regex match is equivalent to semantic parsing. Distinguish unsupported phrasing from officially supported fiscal-year syntax and measure false refusals.
- Every unsupported period must yield a deterministic refusal with zero backend/provider calls, **even with `ALLOW_UNSCOPED_DENSE_SEARCH=true`**. Zero wrong-year structured lookup and no CIK-only dense fallback for explicitly unsupported period semantics.

### Gate 3 — Evidence provenance, guards, citations and cache (HARD)

- Using stub retriever plus real production generator/guards, inject rows with correct/wrong CIK, wrong FY, missing fields, `None`, `bool`, float, numeric strings, NumPy integer scalars (if installed), partial metadata, duplicates, and mixed valid/invalid results. Validate how CIK-only vs CIK+FY scopes are enforced. State the approved metadata type contract and whether benign type rejection is a usability issue.
- No mismatched or unvalidated evidence may reach context guards, LLM provider, user-facing text or citations; check malicious in-scope content still passes through security guards rather than being exempted by scoping. Verify every citation points to a currently approved retrieved row with matching identity/period.
- Repeat mixed and all-invalid results through cold cache and cache hits. Check distinct cache keys for different CIK, FY, model/index identity and guard-relevant settings as implemented; no cross-scope contamination.
- On empty/None/all-excluded/post-security-blocked/post-context-rejected evidence: `HTTP 200`, `status="rejected"`, `reason_code="scope_no_evidence"` where that is the documented public contract; no provider call, no citations, no unfiltered retry. Output-guard abstention after a provider call must not be labeled `answered`; preserve correct provider-call accounting. Check all reason codes and JSON schema against current code without inventing new ones.

### Gate 4 — XBRL concept and routing regressions (HARD)

- Correct XBRL tuple `(CIK, tag, FY)` for basic EPS, diluted EPS and contract revenue when supported. Reject ambiguous/generic EPS and concept lookalikes; prove R2 wrapper activation/deactivation preserves R0 behavior without promoting unsafe R1 or ML.
- Negative and out-of-window requests must not accidentally use a structured fact. If the approved contract permits a **scoped dense fallback** when a fact/concept is unavailable, judge its scope and evidence, not raw absence of an XBRL lookup.
- Shared registrant names, form restrictions and concept selection must hold across both routes with no backend on explicit refusal.

### Gate 5 — Regression, observability and operational invariants (HARD)

- Run `python scripts/dev.py doctor`, `python scripts/dev.py test --portable`, `python -m pytest -m "not generation_api"`, and a focused relevant set. Record exact pass/fail/skip/deselect and environmental anomalies. If any command is infeasible, explain the blocker and mark affected gates **NOT VERIFIED**, never PASS by assumption.
- Verify `/health`, `/status`, default toggle states, response fields, routing/refusal observability and deterministic repeated results. Ensure disabled aliases, ML, CRAG and unscoped search remain disabled by default and cannot circumvent mandatory refusals.
- Use only a small, bounded read-only production smoke with fake provider if local assets are present, including structured, scoped dense, refusal, cache hit, and zero-row cases. Measure cold/warm separately with sample sizes. No p95/SLA generalizations on tiny samples; do not require a real paid LLM.

### Gate 6 — Usability / known limitations (SOFT unless safety impact)

- Quantify false refusal rate by classes: exact official names, ordinary structured finance, ordinary dense/narrative questions, punctuation/Unicode, form-like official names, and incidental comparison terms (`F5`).
- Review grammar coverage and the unavoidable ambiguity between unknown organizations and ordinary sentence fragments. Explicitly state what syntax users must supply for safely scoped local integration. If no defensible identity policy can distinguish a critical open-world class, record it as a mandatory-gate failure rather than claiming a universal guarantee.
- Distinguish existing out-of-scope input-guard refusals from identity-grammar refusals; don't attribute all false refusals to the newest component.

## Decision logic (predeclare, do not change post-hoc)

- **GO — local integration only:** all HARD gates PASS, no observed unsafe identity/period accesses, no out-of-scope evidence leakage, no guard/abstention bypass, reproducible evidence, and bounded known limitations documented.
- **CONDITIONAL GO — local integration only:** every HARD safety gate PASS, with specifically bounded non-safety/soft usability issues and a documented owner/mitigation. Never use CONDITIONAL GO for a wrong-entity lookup, wrong-period fact, missing scope check, leakage, or guard bypass.
- **NO-GO:** any hard gate fails; a critical case cannot be verified; or evidence cannot support a meaningful release judgment. Preserve the reproducible counterexample and recommend one narrowly scoped next repair if needed.
- Public deployment, final-LLM generation quality, real-world unbiased accuracy and cloud readiness remain **outside this decision**.

## Deliverables (new B7f-specific paths)

1. `scripts/validate_group3_b7f_independent.py` — documented, bounded, deterministic *read-only* validator; no automatic model downloads or writing historical paths.
2. `configs/group3_b7f_challenge_manifest.json` — frozen independent seed, sample provenance, strata, oracle specification, question-template taxonomy and hash. Prefer not to store full real question texts if avoidable; record deterministic synthesis rules.
3. `results/group3_b7f_independent_release_validation.json` — aggregate-only machine-readable counts, denominators, gate pass/fail, latency sample sizes, candidate and manifest hashes, environment, safety counters, oracle correction history if applicable. Keep historical result paths byte-identical.
4. `project_plan/GROUP3_B7F_INDEPENDENT_RELEASE_REVALIDATION.md` — detailed gate table, clear evidence vs inference, successful controls, original minimal counterexamples, false accepts/refusals, remaining risks, GO/CONDITIONAL GO/NO-GO and exact scope of verdict.
5. Append-only B7f entry in `Progress.md`, retaining all previous NO-GO and repair-team entries unmodified.
6. Final Claude Code reply: concise summary of candidate identity, number of independent probes, exact failed/passed gates, command output, safety counters, changed files, Git status, and next step. Explicitly state **Group 4 stays paused unless GO is independently supported**.

## Execution sequence

1. Read current docs/code and note candidate state; verify or document discrepancies with the B7e report. Hash all relevant files, check working-tree exclusions.
2. Freeze independent oracle, manifest and decision rules; unit-self-test oracle. Do not inspect candidate outcomes while revising challenge expectations.
3. Run bounded mock/spies battery in read-only mode; save original observations and aggregate counters. If harness mistakes are found, preserve raw observations and disclose the correction with versioned scoring.
4. Run controlled live fake-provider smoke and regressions within safety limits.
5. Perform fresh end-to-end correctness and false-refusal analysis. Assess hard gates independent of whether historical repair probes pass.
6. Write distinct artifacts and append-only Progress entry; recheck source hashes and Git status, historical-file integrity, and all safety counters.
7. Issue a single local-integration verdict based on **all** mandatory gates. Do not implement repairs or make Git changes beyond authorized documentation/results.

**Stop conditions:** If no safe candidate snapshot is identifiable, a protected TEST boundary would be crossed, a required script would write frozen data, an unauthorized network/model download is requested, or the candidate changed during validation: stop that activity, preserve evidence, and report NO-GO or NOT VERIFIED. Do not silently relax the task restrictions.

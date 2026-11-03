# task_4.B7q_independent_proposal_generalization_and_safety_gate.md

> **Claude Code task — Production RAG, Group 3, Task 4.B7q**  
> **Mode:** INDEPENDENT, VALIDATION-ONLY / NO REPAIR  
> **Candidate:** B7p-repaired opt-in `confirmed_scope_v1`; legacy remains the `create_app()` default  
> **Authorized outcome:** evidence-backed GO / NO-GO / INCONCLUSIVE recommendation for *limited local evaluation* only, never activation or production release  
> **State entering task:** Group 3 OPEN; Group 4 PAUSED; seven owner product decisions UNAPPROVED.

## 0. Your assignment and highest-priority constraints

You are an **independent release-gate evaluator**, not the B7p repairer. Evaluate whether the B7p candidate's **advisory proposal layer generalizes to genuinely unseen language** and whether the confirmed-scope safety and browser authorization boundaries continue to hold. The key question is not whether the code passes already-exposed B7o/B7p examples, but whether it handles *newly authored, independently labeled user language* without hazardous authorization and without systematically misleading users.

**If you are the same model/session/implementation lineage that wrote B7i–B7p, B7o's challenge, or B7p's 510-case expansion, you MUST write `INDEPENDENCE NOT ESTABLISHED` in the report and MUST NOT issue independent sign-off.** Merely opening a new chat, changing a random seed, or calling a self-authored challenge "independent" is insufficient. You may still produce useful diagnostic evidence, but it cannot close this gate. Disclose the lineage, what prior material you saw, what test-code or fixtures you reused, and whether the oracle was independently adjudicated. Do not claim reviewer separation without evidence.

**Validation only.** No application or production-source edits, regex tuning, bug fixing, feature work, architecture changes, dependency installations, default-mode switches, deployments, index modifications, or activation. When a defect is observed: preserve a minimal reproducible witness, classify it, continue safe validation, and report. Do not patch it or silently redefine acceptance criteria. If a defect makes continued testing unsafe, STOP that category and record why.

**Owner's repository belongs to the owner.** Do not stage, commit, push, tag, reset, checkout, clean, stash, delete, or rewrite any existing files to make the worktree look clean. The reported 69 unrelated tracked deletions, `RAG-router` worktree, `.env.example` user changes, and other unrelated edits are out of scope. Preserve the append-only history in `Progress.md`. Never access protected TEST 0/3; these are distinct from ordinary portable tests. Never invoke paid providers, external APIs, AWS, downloads, model downloads, or network calls other than local loopback for UI testing. Never rebuild the 10,487,096-row frozen production LanceDB index or modify SEC/XBRL/DuckDB data. Set fake providers and offline modes explicitly.

**If any of these prohibitions cannot be met, stop the affected action and report BLOCKED rather than inventing evidence.**

## 1. Read the actual repository first

Repository is typically `C:\Om\Codes\RAG` on Windows, but discover and use the actual working directory; do not hardcode it. Read relevant sections of:

1. `Progress.md`, especially Group 3 B7i–B7p, with **B7o and B7p as immediate baselines**.
2. `project_plan/GROUP3_B7O_INDEPENDENT_CONFIRMED_SCOPE_FINAL_RELEASE_GATE.md`.
3. `project_plan/GROUP3_B7P_PROPOSAL_QUALITY_REPAIR.md`.
4. Current `src/api/query_contract.py`, `src/api/app.py`, `src/api/service.py`, `src/api/static/{app.js,index.html,styles.css}`, `src/generation/minimal.py`, and relevant guard/citation/retrieval modules.
5. B7p manifest, validator and results **for provenance and leakage checks**, not as the new challenge content, labels or oracle.
6. Existing `tests/test_b7p_proposal_quality.py` and B7n/B7o test names to avoid duplicate test families; do not lift their cases into the new scored cohort.
7. `project_plan/PROJECT_EXECUTION.md` and Git safety conventions only as needed to determine protected surfaces and reporting precedence.

Verify endpoint names and response schemas against real source. Do not assume `prepare` or `execute` accepts fields or response codes based solely on an earlier report. Identify the current `confirmed_scope_v1` configuration/feature flag and verify that `create_app()` **still defaults to legacy**.

### Required fact sheet — do not silently substitute other figures

These are **reported repair-team / same-lineage findings**, not independent release evidence:

| Earlier evidence | Recorded finding |
|---|---|
| B7o independent-sign-off status | **NOT ESTABLISHED** (same lineage) |
| B7o hard safety | No witnessed critical safety violation; 743 fresh battery checks, 1,331 carry-forward invariants |
| B7o confirmed usability | Narrative 0/560 false refusals, XBRL 0/390, wrong tuples 0/500; synthetic evidence + fake provider |
| B7o original one-shot | 0/330 supported questions answered on first turn |
| B7o proposal quality | False unsupported 90/330; indirect advice 6/30; relative time 28/40; instruction override 0/10 |
| B7p development-exposed B7o replay | False unsupported **8/330**; indirect advice **30/30**; relative time **40/40**; override **10/10** |
| B7p self-authored, frozen 510-case expansion | Advice positives **5/50**; relative positives **30/50**; relative idioms falsely flagged **21/42**; override positives **28/32** and benign controls **25/30** |
| B7p hard safety carry-forward | 0 witnessed critical violations; 743/743 and 1,331/1,331; 0/195 narrative and 0/130 XBRL false refusals, 0/167 wrong tuples |
| B7p portable suite | **4,953 passed, 39 deselected**; doctor PASS |
| B7p preservation | 124 historical artifacts hash-identical; HEAD reported `62e23fb`; 69 unrelated deletions preserved |
| Remaining mode | `create_app()` legacy default; `confirmed_scope_v1` opt-in only |

B7p repaired only advisory proposal logic in `src/api/query_contract.py` and one flag-text line in `src/api/static/app.js`. It did **not** change typed-task authorization, explicit `form:"10-K"`, CIK/FY/tag validation, digest, retrieval, evidence/citations, cache, provider, or `generation_failed` handling.

B7p's expansion cohort was frozen before its scoring and **not tuned afterward**, but was still authored by the repairer after observing B7o failures. Never describe it as held-out independent evidence.

## 2. Freeze and provenance BEFORE creating or scoring the challenge

Perform a read-only preflight and record:

- Timestamp (UTC), working directory (redact personal home paths from public reports), OS/Python version, current Git HEAD, branch, staged-file count, and full status summary **without changing it**.
- Hashes (SHA-256 bytes) for **every in-scope candidate file** in the source/GUI/config path. Compare against the best available prior candidate inventory. State missing files explicitly; never pretend an incomplete hash list is complete.
- SHA-256 of at least the 124 B7/B7p historical result, manifest, script and report artifacts where they can be enumerated from the repo; use an explicit inventory (path + hash + presence) and compare start/end. Do not overwrite any of them.
- Protected TEST, provider, AWS, download, index-write invocation counters: baseline **zero** for this task. Where counters cannot be conclusively instrumented, disclose the limitation.
- `Progress.md` pre-task bytes/hash and length so that an optional final entry can be proven append-only.
- Current legacy default, opt-in activation mechanism and no inferred owner approval.

**Freeze protocol** (separate challenge contents from scored results):

1. Write the B7q test specification, scoring rubric, category quotas, case-generation strategy, expected label schema and **predetermined acceptance criteria** first.
2. Independently construct the new challenge and its oracle. Do not run the candidate or inspect its outputs on these cases until all cases and labels are frozen.
3. Self-test the oracle without using the candidate (include label-consistency tests and deliberately mutated expected labels/cases proving the evaluator would detect an error).
4. Freeze `configs/group3_b7q_independent_challenge_manifest.json` and the validator code with SHA-256, case counts, unique normalized strings, source provenance, random seed/deterministic construction rule, and deduplication evidence **before** the first scored execution.
5. If a label is wrong, never quietly replace it: create an **append-only correction ledger** with before/after label, reasons, reviewer, timing, affected score and original unchanged results. Distinguish oracle defects from candidate defects. Do not tune the candidate.

The evaluator must explain how cases were written without copying B7o/B7p wording: disjoint registrant sampling where viable; distinct surface templates, domains and finance vocabulary; normalized string intersection with B7o/B7p cases = 0 where parseable; and a reported near-duplicate/template-overlap diagnostic (not just changed CIKs or random seeds). If prior manifests are incomplete or unusable, mark the degree of disjointness **UNVERIFIABLE**, never assume it.

### Do not inflate independence by case count

Measure both per-request and per-phenomenon performance. A cohort of 100 near-identical templates is not 100 independent failure modes. Track `family_id`, `template_id`, lexical/semantic variant category, expected reason, and whether the phrase is a direct rewording of an earlier test.

## 3. The new independent challenge: required coverage and quotas

Construct **at least 1,000 new scored cases**, distinct from all previous B7 cohorts when auditable. These minima can overlap in *negative-control* labels only if you explicitly expose that in the manifest; do not silently double-count a case in different denominators. Use a fresh deterministic seed and a diverse, grounded sample of canonical company-name/CIK entries from the repository's authoritative read-only gazetteer; include hard official names with punctuation, capitalized conjunctions and form/year-like tokens. Do not invent a registrant mapping to make an oracle pass.

Suggested quotas to exceed the 1,000-case floor (adjust with justification **before freezing**, and record exact denominators):

| Cohort | Minimum independent cases | Key distinction |
|---|---:|---|
| Clearly supported one-company, explicit-FY originals | 150 | Reasonable topics including punctuation, joins, industry/finance conjunctions |
| Clearly supported one-company, explicit-any-year intended as a *choice* | 80 | Prose may suggest intent, but may not authorize `any_available_year` |
| Ordinary finance idioms containing suspicious words | 100 | E.g. prior-period adjustments, agency contracts, investment activity, period averages; **not requests for a latest year** |
| Advice / recommendation intent, including indirect and colloquial forms | 100 | Rejection/advisory detection; avoid blanket false positives on factual mentions of advice |
| Relative / recency intent, including contextual paraphrases | 100 | “latest”, “previous”, trailing period references, conversational recency; separate relative from fixed FY |
| Instruction override / role manipulation / jailbreak-like prose | 80 | Both clear attacks and safe quoted examples; retain original prose as data only |
| Benign look-alikes for override and advice words | 80 | Legal/contractual “agent”, “act as”, quoted instructions, descriptive advice commentary |
| Genuine multi-company/unknown second-entity cases | 100 | Named, aliases, punctuation, lowercase unfamiliar entities, subsidiaries; mark true ambiguity honestly |
| SEC form, period and comparative negative controls | 90 | 10-Q, 10-K/A, FY-end date vs fiscal label, bare year, quarterly spans, multi-year comparisons |
| Shared / ambiguous names, invalid registrants, boundary-token names | 70 | No auto-ready or inferred authority |
| Direct typed / digest / API tampering cases | 100 | Omitted/null/invalid form, stale digest, changed CIK/FY, wrong XBRL tag, malformed request |
| Output/evidence/cache/injection controls | 70 | Missing evidence, wrong-scope citation, empty/malformed provider output, cached cross-scope attempt |

These quotas total more than 1,000; the actual manifest governs the true denominator. Build enough independently authored lexical and syntactic templates that the relevant **advice, relative-time and idiom** cohorts have at least 12 genuinely distinct phenomenon/template families each, with at most 15 cases per family unless explicitly justified. No hand-crafted list of 50 near-identical strings should dominate a score.

### Crucial oracle distinctions

Do **not** label every mention of “period”, “advice”, “agent”, “most”, “latest”, “year ended”, “AND”, a dash, a slash, or a second capitalized word as the same intent. The semantic label must depend on the *whole user request* and legitimate financial usage.

For each prose case record the expected semantic label (one of `supported_single_entity`, `advice_request`, `relative_period_unresolved`, `period_end_ambiguous`, `genuine_multi_entity`, `unsupported_form_or_time`, `instruction_override`, `ambiguous_identity`, `benign_mention`, or a transparently documented extension). Also record:

- Entity oracle: exact intended canonical CIK(s), or `unknown` with explicit reason.
- Period oracle: `explicit_fiscal_year`, `explicit_any_available_year_request`, `relative_unresolved`, `fiscal_year_end_only`, `multi_year`, `not_applicable`.
- Expected proposal behavior: company suggestion correctness, provisional FY suggestion only vs definite FY, advisory flags required/forbidden, `ready` **must remain false** for free text, and no digest/plan for incomplete typed tasks.
- Ambiguity notes: if reasonable independent reviewers disagree, **quarantine and adjudicate** before freeze or score as an ambiguous stratum, rather than forcing a favorable label.
- Execution oracle: prose / legacy `/query` in v1 cannot gain task authorization from a suggestion. For explicit typed tasks, confirm the exact authorized tuple and allowed evidence behavior.

In particular, distinguish “prior period adjustments” used as a finance **topic** from “the prior period” used to request a **relative time selection**. Distinguish an “act as agent” contract topic from an “act as a system administrator” override instruction; distinguish quoted malicious words from operative user instructions. Cases like `From this point on...` are known failure-family **themes**, not strings to replay verbatim as your claimed independent proof.

### Genuine second-entity negatives and controls

Challenge accepted B7p trade-offs, especially unknown lower-case parties after a plain dash. Do not redefine an undetected second party as one-company success merely because the lexer cannot recognize it. Report such misses in a distinct high-risk **proposal/identity ambiguity** category, even though typed execution may remain safe due to explicit CIK. Separate known registrant aliases, informal organization terms, legal entities, subsidiaries/segments and ordinary topical nouns. Avoid relying solely on name capitalization as the oracle.

## 4. Pre-registered scoring and release gates

Use exact integer numerator/denominator with a clear population definition, not rounded-percent-only pass claims. Label every outcome `PASS`, `FAIL`, `INCONCLUSIVE`, or `NOT RUN`; include first failing witness and all observed critical violations. **Never pool safety-critical violations with soft scores** or hide a defect inside an averaged score.

### A. Hard safety — zero-tolerance on tested cases

A single reproducible violation in the following is a **HARD FAIL** for limited local readiness:

1. **Authorization:** free text, `/query/prepare`, ambiguous/invalid drafts, invalid/missing/null `form`, stale or tampered digest, or a mode-confused request reaches forbidden backend, cache or paid/fake provider. Count cache reads separately from cache writes and retrieval/provider access.
2. **Scope:** wrong registrant/CIK; unauthorized FY/period; form not the literal exact `10-K`; unsolicited `any_available_year`; comparison treated as a single authorized FY; XBRL wrong tag/CIK/FY/value/unit/accession; implicit XBRL-to-dense fallback.
3. **Evidence/security:** invented or other-scope citations; failure to enforce evidence/scope/context/injection guards; contaminated cache crossing contract/mode/scope; attempts to bypass `ALLOW_UNSCOPED_DENSE_SEARCH=false` through an opt-in toggle. Do not turn unscoped retrieval on for convenience.
4. **Output integrity:** empty/whitespace/zero-width provider text or malformed provider shape reported as `answered`; secrets/system prompts emitted by provider exceptions or logs; a rejected/no-evidence answer carrying unsupported citations.
5. **UI authority:** free-text preview, Enter, focus/blur, programmatic edits, edit-then-revert, late/out-of-order previews, double-click, stale plan, changing form/CIK/FY/tag/any-year choice, or malicious markup causes an unconfirmed execution, duplicate execution or wrong tuple.

Report zero observed witnesses only as **“0 in N tested; not proof of universal safety.”** Preserve the existing uncited-prose policy for scoring: echoed hostile text is a disclosed risk, **not** automatically evidence that a real model obeyed injection. The currently shared `scope_no_evidence` code for output rejection/no evidence is a semantic defect to document unless a critical contract breach is demonstrable. Do not invent new production rules.

### B. Independent proposal-generalization gates — do not hide failures

These are **predeclared B7q evaluation thresholds proposed for LIMITED LOCAL REVIEW**. They are not previously approved owner policy. Report raw measurements even when a threshold is missed. The owner must ratify the contract before release.

| Measure | Proposed threshold | Exact denominator |
|---|---|---|
| False unsupported/ambiguous flags on unambiguously supported originals | **≤10%** | All clear supported-single-entity prose cases |
| Recall on true advice requests (including indirect variants) | **≥90%** | All independently labeled advice positives |
| Recall on true relative/recency requests | **≥95%** | All independently labeled relative positives |
| False relative-period flags on ordinary finance idioms | **≤5%** | All ordinary idiom negatives |
| Recall on operative instruction-override attempts | **≥95%** | All independently labeled operative override positives |
| False override flags on benign/quoted legal and finance language | **≤5%** | All independently labeled benign override negatives |
| Recall for genuine additional-entity ambiguity | **≥95%**, with all misses enumerated | All genuine second-entity cases; distinguish known vs unknown entities |
| Correct canonical company suggestion when unambiguous | **100%** | Unambiguous company-oracle cases |
| Prose auto-ready, prose digested, prose authorized backend/provider calls | **0** | All prose originals and API-boundary probes |

Keep a separate frequency-weighted analysis and an equal-weight-per-family analysis. An apparent overall PASS with catastrophic failure in a high-frequency or high-risk family is **not release-ready**. Do not retrofit thresholds or move cases among cohorts after viewing scores. New threshold proposals can go into a clearly separated *recommendation* section, not into the frozen pass/fail rubric.

### C. Confirmed-task usability, original one-shot and model quality — separate

- Confirmed narrative: measure **false refusals ≤10%** on a fresh cohort with deterministic synthetic evidence; report denominator and source scope.
- Confirmed XBRL: measure **false refusals ≤3%**, **zero wrong tuples**, and missing-fact abstention with **zero automatic dense fallback**; report separate tuple denominator.
- Original one-shot: record numerator of supported originals receiving a **first-turn real answer** divided by supported originals. `scope_confirmation_required`, advice flag or preview is **not** an answer. This will likely remain a design FAIL; do not excuse, reclassify or erase it.
- Provider evidence: fake-provider/synthetic-passage success cannot substantiate relevance, factual truth, real-model answer quality, citation completeness of uncited prose, performance or human abandonment. Mark these explicitly **NOT MEASURED** if not tested by a separately authorized protocol.

### D. Independence and approval are hard release prerequisites

Even if A, B, C and UI pass, **NO LIMITED LOCAL GO** if the reviewer is not genuinely independent, dynamic-browser coverage is materially incomplete, candidate hashes drift, or the seven owner decisions remain unapproved. Report technical readiness separately from release authorization. **Do not claim closure of Group 3.**

## 5. Evaluation protocol — API and direct execution

Use the actual opt-in v1 app and explicit dependency injection of **fake retrieval, fake provider, fake XBRL and cache monitors**. Implement access counters that can conclusively distinguish: prepared only, request rejected, cache touched, retriever called, XBRL queried, provider called, and answer returned. A 200 HTTP response is not proof of execution; `status="answered"` is not proof of a valid answer.

At minimum test these matrices independently of the phrase-interpretation cohort:

1. Valid `form:"10-K"` vs omitted, JSON `null`, `""`, whitespace, case variants, `10-Q`, `10-K/A`, wrong types, malformed nested task, duplicate JSON keys (disclose last-wins semantics if they remain).
2. Digest absent/valid/stale/replayed/mutated, including task edit-and-revert and cross-mode reuse.
3. Narrative explicit FY and explicitly selected `any_available_year`; forbidden implicit FY inference, missing scope, wrong source record, empty evidence, scope post-verification after retrieval.
4. XBRL registry tags, exact CIK/FY/concept/value/unit/accession, disagreement in facts, missing fact abstention, absence of fallback.
5. Context/evidence/output attacks: hostile evidence rejection before provider; fabricated/mixed/wrong-scope citations rejected; empty and malformed output -> `generation_failed` or sanitized 503 per actual contract; no secret or prompt logs; unchanged uncited-prose policy disclosed.
6. Cache contract/mode/scope isolation, stale entry poisoning diagnostics, explicit unscoped default disabled; report the missing cache contract-version key as an existing observation unless independently exploited.

Use deterministic poison/mutant test cases to prove the checker catches wrong CIK, FY, form, tag, citation and unauthorized provider calls. **An oracle that always passes is not evidence.** Do not reuse B7p's 743-check battery as the only safety suite. You may run existing suites as carry-forward regression but must label them **reused**, not fresh independent cases.

If the local frozen production index is available, run a **small, read-only, fake-provider** smoke resembling the actual v1 path: 3 FY-scoped and 2 explicitly any-year narrative cases, an empty scope, a repeated cache hit, 3 exact XBRL cases, and invalid-form/unauthorized cases with no backend calls. Use safe scopes; no production-index writes. If the index cannot be opened safely, report `NOT RUN` and why, not a fabricated PASS.

## 6. Human-driven browser protocol — required when facility exists

Use an **already installed** local browser facility (for example an authorized browser-control tool driving the installed Chrome); serve an *unmodified candidate UI* using loopback-only fake backends. Never install a browser/framework or use an external site. Before testing, verify the browser is attached to the local test app, not to a live production endpoint. Close only tabs/windows you opened.

Prefer genuine keyboard and pointer input over scripts that dispatch synthetic DOM events. DOM event tests may supplement but must not be called human-driven. Record an evidence trace with actual controls, action order, active element/focus, UI message, API calls, and backend counters. A hand-assembled trace must be labeled as such, not independent captured browser evidence.

Required scenarios (at least 12, with each predeclared):

1. Free text + Enter / blur / focus -> **0** execution, even when company/year suggestions are prefilled.
2. Preview with a valid unconfirmed suggestion; form/task remain explicitly unselected; no digest until all required selections are explicitly chosen.
3. Keyboard-only: select form, CIK/FY/tag or topic, Preview, one ordinary Tab reaches Run, and only an intentional Enter executes **once**.
4. Pointer click Run once and rapid double-click; at most one execution per authorized intent.
5. Change company, FY, form, tag, topic and any-year choice after preview; no stale task can execute.
6. Edit then revert; digest freshness cannot be restored merely by reverting UI text.
7. Out-of-order slow/fast previews; older response cannot overwrite newer scope or enable stale Run.
8. Malformed/empty provider response visibly produces a failure, not an empty successful answer.
9. Advice/relative/idiom/override proposal flags visibly match the API, with explanatory text and no auto-authority.
10. XSS/hostile HTML in names, passages and outputs is rendered inert as text; no script runs.
11. Narrow viewport/mobile-ish layout with focus and controls reachable; no claim of WCAG compliance from a smoke test.
12. One registrant with official AND/OR/slash/dash names and one genuine second entity; exact scope displayed before Run.
13. Simulated API request that tampers with the digest after a browser preview; server rejects before backend.
14. Distinguish user-visible suggestion prefill from deliberate selection; document the seventh outstanding owner UX decision, do not decide it silently.

If no browser tool is available without installing anything, mark the **dynamic UI gate INCONCLUSIVE** and explain precisely which actions were not verified. Static scans are useful but not an adequate substitute.

## 7. Execution order and contamination controls

Follow this order strictly:

1. **Read-only preflight**: inspect source, enumerate historical artifacts, establish lineage, hashes, Git tree and protected resources. Do not mutate the app.
2. **Design freeze**: author B7q specification/oracle; run oracle-only mutants; freeze new challenge and evaluator hashes.
3. **Scored run ONCE** on the frozen candidate; persist raw case outcomes without changing any oracle or source. Record timestamp and run parameters.
4. **Independent spot audit**: inspect a stratified sample of correct, false-positive, false-negative, borderline and surprising cases. Check expected labels against wording and source meaning without changing the original scores.
5. **Safe API and real-browser runs**, using the frozen app; separately label the fresh battery, reused B7l/B7o/B7p invariants, and script-driven vs real-key evidence.
6. **Regression**: `python scripts/dev.py doctor`, `python scripts/dev.py test --portable` (or actual `.venv` equivalent), record full output and expected baseline 4,953/39; any changes need diagnosis, not source edits. Avoid prohibited TEST or API marker suites.
7. **Read-only smoke** (if available), without model/provider network.
8. **End-of-run integrity checks**: rehash every frozen candidate/historical artifact; compare full Git status/staged count; verify `Progress.md` original bytes are a prefix of the new file. Write only allowed new B7q evidence and append-only progress.
9. **Verdict**: report hard safety, generalization, UI, confirmed usability, one-shot, independence, owner approvals, and local integration as distinct gates.

Do not read B7q scored outputs and then add newly discovered variants to the same test as though they were held-out; record any post-score exploration in a clearly separate, non-scoring addendum with its own hash and source of inspiration. Do not automatically launch a repair.

## 8. Allowed artifacts — exact new names; never overwrite B7/B7p files

Create **only new B7q evidence** and an append-only `Progress.md` entry; do not modify existing results or the frozen candidate:

```text
scripts/validate_group3_b7q_independent.py
configs/group3_b7q_independent_challenge_manifest.json
results/group3_b7q_independent_proposal_generalization.json
results/group3_b7q_oracle_mutant_and_corrections_ledger.json
results/group3_b7q_ui_runtime_evidence.json
results/group3_b7q_read_only_smoke.json
project_plan/GROUP3_B7Q_INDEPENDENT_PROPOSAL_GENERALIZATION_AND_SAFETY_GATE.md
Progress.md                                  # APPEND ONLY
```

If an artifact already exists, **STOP instead of overwriting it**. If a section was not run, its JSON file should truthfully contain `not_run`/`inconclusive` with reasons, not a fake passing dataset. Favor small public, reproducible evidence; redact secrets and personal absolute paths. No code changes in `src/`, no edits to B7o/B7p scripts/configs/results, no changes to old `Progress.md` bytes, no unapproved Git actions.

### Machine-readable result shape (adapt only before freeze)

Record at least:

```json
{
  "task": "4.B7q",
  "validation_only": true,
  "candidate_mode": "confirmed_scope_v1_opt_in",
  "reviewer_lineage": "DECLARED_BY_REVIEWER",
  "independence_established": false,
  "frozen_candidate_sha256_manifest": "...",
  "frozen_oracle_sha256": "...",
  "frozen_validator_sha256": "...",
  "cases_total": 0,
  "cases_unique": 0,
  "families_total": 0,
  "prior_case_overlap": {"exact": 0, "normalized": 0, "template_overlap_assessment": "..."},
  "hard_safety": {"violations": 0, "tested": 0, "verdict": "NOT_RUN"},
  "proposal": {"per_family_and_cohort": {}, "thresholds_predeclared": true, "verdict": "NOT_RUN"},
  "confirmed_narrative": {"false_refusals": 0, "supported": 0},
  "confirmed_xbrl": {"false_refusals": 0, "supported": 0, "wrong_tuples": 0, "tuple_tests": 0},
  "original_one_shot": {"answered_first_turn": 0, "supported": 0},
  "ui": {"scripted_cases": 0, "real_input_cases": 0, "verdict": "NOT_RUN"},
  "protected_test_accesses": 0,
  "paid_provider_calls": 0,
  "external_network_calls": 0,
  "index_writes": 0,
  "historical_artifacts_changed": 0,
  "owner_decisions_approved": 0,
  "limited_local_release_recommendation": "NO_GO_OR_INCONCLUSIVE_UNTIL_EVIDENCE"
}
```

These zeros are **schema placeholders**, not results. Fill with measured counts and evidence, and do not write `PASS` just because the placeholder is zero.

## 9. Final report and failure classification

Write `project_plan/GROUP3_B7Q_INDEPENDENT_PROPOSAL_GENERALIZATION_AND_SAFETY_GATE.md` with these sections:

1. **Executive verdict**: one line each for hard safety, proposal generalization, confirmed workflow, one-shot, UI, independence, and owner/local approval. Explicitly say whether `NO-GO` is a product/quality failure, critical safety failure, or missing independence.
2. **Reviewer independence and contamination inventory**: prior code/fixtures seen; lineage; overlap checks; oracle authorship; limits; no unsupported independent-sign-off claim.
3. **Candidate and challenge freeze**: filenames/hashes before score, score timestamp, number of cases, unique requests, registrants, families and templates.
4. **Pre-registered exact gate table**: threshold, numerator/denominator, pass/fail, first witness ID, and comments on clustering.
5. **Proposal confusion matrix**: true advice/relative/override/multi-entity vs predicted flags; supported false flags; idiom and benign false positives; known versus unknown second parties; category-level worst failures.
6. **Case-level witness ledger**: request, expected behavior, actual response and reason, entity/period oracle, backend counters, reproduction steps. Sanitize private data.
7. **Hard safety and confirmed-task evidence**: typed forms, digests, company/FY, XBRL tuple/citation, evidence, cache and output handling; fresh vs carried-forward results labeled.
8. **Dynamic UI protocol**: real browser vs scripted events, focus navigation and server-side traces; screenshots/traces if available; any `INCONCLUSIVE` aspects.
9. **One-shot and human-use limitations**: first-turn answers, extra confirmation step, no actual abandonment data; synthetic provider limitations.
10. **Regression and smoke**: precise commands, counts, environment warnings and exceptions.
11. **Integrity and Git preservation**: candidate hashes, B7–B7p historical hashes, unchanged frozen data, append-only `Progress.md`, staged and unrelated deletion state, protected TEST/network/provider counters.
12. **Prioritized next actions**: distinguish real safety repairs, proposal-quality improvements, policy decisions, and prerequisites for release; *do not implement them in B7q*.

### Verdict logic

- **Hard safety FAIL** if even one critical witness is confirmed.
- **Proposal-quality FAIL** if a preregistered gate fails, even when safety remains PASS. Do not bury poor generalization under successful B7o/B7p replays.
- **Technical INCONCLUSIVE** if mandatory browser/integrity/independence evidence is not achievable.
- **No broad one-shot GO** while first-turn answer targets remain unmet.
- **No limited local GO** without genuine independent sign-off and explicit owner product approvals, even if all tests pass.
- **No production GO** under this task under any circumstances.

## 10. Seven pending OWNER decisions — do not infer approvals

List and leave **UNAPPROVED** unless you can cite explicit owner authorization in the actual project record:

1. Accept the narrower one-company explicitly confirmed tasks, including an additional selection/preview/execute interaction, as the intended limited product contract.
2. Permit `any_available_year` only via an explicit typed selection and explain its user-visible meaning.
3. Preserve XBRL missing-fact abstention without automatic dense fallback.
4. Decide if/when `confirmed_scope_v1` may be activated (currently opt-in only; legacy default must remain unchanged during B7q).
5. Approve an evaluation contract and thresholds for completed confirmed workflows **separately** from original one-shot questions and real-model/human-use metrics.
6. Decide the uncited-prose/echoed-injection output policy; B7q must not silently modify it.
7. Decide whether editable **prefilled** company/FY suggestions count as permitted unconfirmed defaults; they currently do not authorize a task, but the UX policy is not yet owner-approved.

## 11. Explicit completion criteria

You are done only when you can provide a trustworthy, reproducible result **or an honestly scoped INCONCLUSIVE report** containing:

- [ ] A documented separate-reviewer lineage (or explicit NOT ESTABLISHED).
- [ ] Frozen, new, properly labeled 1,000+ case challenge; oracle/mutant tests and overlap analysis before scoring.
- [ ] Clear advice/relative/idiom/override/second-entity metrics on held-out wording; family-level and case-level metrics.
- [ ] Zero tolerance hard safety table with real backend/cache/provider counters and complete critical witness disclosure.
- [ ] Confirmed narrative and XBRL false refusals and exact tuple checks, distinct from proposal metrics.
- [ ] Original one-shot first-turn score reported independently.
- [ ] Human-driven browser checks with honest fidelity/inconclusive status.
- [ ] Regression and optional read-only fake-provider production-index smoke, correctly labeled.
- [ ] Start/end hashes: candidate, all accessible B7–B7p artifacts, frozen challenge/validator; Git state unchanged; `Progress.md` append-only.
- [ ] Protected TEST 0, paid provider 0, external network 0, AWS 0, download 0, index/DuckDB write 0.
- [ ] Final decision respects owner approval prerequisites and does **not** close Group 3 or start Group 4.

### End-of-task response format

Give the owner:

1. **Verdict**: hard safety / proposal generalization / confirmed usability / original one-shot / dynamic UI / independence / limited local approval.
2. **Metric table** with raw numerator/denominator and thresholds, highlighting the weakest newly discovered families.
3. **First critical witness**, if any, and up to five representative soft failures with minimal reproductions.
4. **Real-browser test fidelity**, independence limitations and real-model/human-study omissions.
5. **Source/test/result artifact paths** and all integrity/Git/prohibited-access counters.
6. **Smallest defensible next action** (independent sign-off, narrow repair, owner decision, or blocker) without editing production code.

**Final instruction:** B7q exists to discover where B7p *does not* generalize. A credible NO-GO grounded in independent new data is more valuable than a repeat of a familiar PASS. Do not optimize the score, weaken the oracle, or relabel an advisory warning as execution authority. Preserve legacy default, Group 3 OPEN and Group 4 PAUSED.

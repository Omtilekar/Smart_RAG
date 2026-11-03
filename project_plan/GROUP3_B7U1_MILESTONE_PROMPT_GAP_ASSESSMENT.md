# Group 3 B7u1 — Gap assessment of the six existing milestone prompts

**Status: assessment and PROPOSED amendments only. No existing prompt was edited, overwritten or executed.** The six prompts already exist in `prompts/` (untracked), authored by the B7u research task. The master prompt says to reconcile rather than duplicate, so this file audits them and proposes small additions. Amendments below are text for the owner to accept; none has been applied.

## 1. Inventory and hashes

| Prompt | Bytes | SHA-256 (first 16) | Depends on |
|---|---|---|---|
| `prompts/task_4.B7u1_product_contract_and_independent_pilot.md` | 2,909 | 88D6B97B12D59CF5 | Owner decisions 1–5 |
| `prompts/task_4.B7u2_catalogue_provenance_and_coverage.md` | 3,000 | 9A56CAADC5AB1C3B | u1; permission for any reference-data acquisition |
| `prompts/task_4.B7u3_execution_request_boundary.md` | 3,314 | AF915CCC063E6C84 | u1 deployment profile; separate implementation approval |
| `prompts/task_4.B7u4_explicit_task_workbench_and_answer_contract.md` | 3,369 | 330B9A53109964B7 | u1, u2; u3 before any exposure |
| `prompts/task_4.B7u5_blind_evaluation_and_browser_audit.md` | 3,258 | 84BFE85200EC4052 | frozen u1 protocol/data; completed u2–u4; independent custodian |
| `prompts/task_4.B7u6_bounded_parser_comparison.md` | 3,278 | 5122BE943CBEBD71 | complete A baseline; new data, assets, compute approved |

Naming note: `prompts/task_4.B7u1_product_contract_and_implementation_plan.md` (hash F23D8D6A8434EBD5) is the *preparation master* this task executed. It is not milestone u1. Milestone u1 is `..._and_independent_pilot.md`. The two should not be confused when approving work.

## 2. Coverage against the master prompt's per-milestone requirements

✓ present · ◐ partial · ✗ absent

| Requirement | u1 | u2 | u3 | u4 | u5 | u6 |
|---|---|---|---|---|---|---|
| States it is not authorized and needs separate approval | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Dependencies identified | ◐ (owner decisions not enumerated) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Concrete acceptance tests | ◐ (process criteria; no executable check) | ✓ unit-check list | ✓ strongest | ◐ criteria, no named tests | ◐ mutant list, no named harness files | ✓ |
| Negative cases | ◐ | ✓ | ✓ | ◐ | ✓ | ✓ |
| Rollback | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Bounded touched files | ✓ (no production code) | ◐ (integration points named, no allow-list) | ✓ areas named | ✗ "inspect callers" | ✗ none | ✓ (offline only) |
| STOP gates | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Substantively the set is sound and consistent with the ADR. The gaps below are cross-cutting or specific; most are things no prompt decides rather than errors in what they say.

## 3. Gaps

| ID | Gap | Affects | Evidence | Proposed handling |
|---|---|---|---|---|
| G1 | **Legacy `/query` exposure is undecided.** u3 says "all execution-capable routes" and "do not promote legacy defaults" but never says whether the legacy route, which is the default and takes prose straight to retrieval and the provider, gets the request boundary. | u3 | `app.py:56`, `:132`; reproduced absence of media-type/origin/replay controls only on confirmed `/query/execute` — legacy was not probed. | Owner decision 6 (product contract). u3 amendment A3. |
| G2 | **No git baseline for rollback.** Every "rollback = disable the entrypoint" assumes a known-good state, but the B7 candidate is uncommitted (`query_contract.py`, `period_intent.py`, `identity_boundary.py`, 3 test files untracked; nine tracked files modified). A bad edit has nothing to revert to except hashes. | u3, u4 (and u2 if it touches `dependencies.py`) | `git status`: 69 deleted, 14 modified, 187 untracked at start. | Owner decision 7. Amendment A0: record pre-edit SHA-256 for every touched file and keep a copy under a dated scratch/backup path. |
| G3 | **The 38 failing B7t tests are in nobody's baseline.** The portable suite is red (38 failed / 5,062 passed before this task's tests). No milestone says what "tests pass" means against that. | all | Reproduced; all 38 in `tests/test_b7t_proposal_policy.py`. | Owner decision 8. Amendment A0: acceptance = no failures beyond the 38 named; never claim all-green. |
| G4 | **u4's output policy leaves "substantive" undefined.** An uncited honest "the filing does not say" must stay an abstention, a bare `42` may be a legitimate answer to an exact-fact question, and structured facts use accession citations, not chunk IDs. The prompt lists rejections but not these preserved cases. | u4 | `minimal.py:171-176` accepts any visible character; probes show `[[ ]]`, U+1F600, `...!?`, `42` and uncited prose all `answered`. | Amendment A4: enumerate keep/reject cases as tests before changing anything; policy is decision 3. |
| G5 | **u4 has no allow-list of touched files and no named tests**; "inspect callers" can sprawl. | u4 | Prompt text. | Amendment A4: allow-list `src/api/static/{app.js,index.html,styles.css}`, `src/api/{schemas.py,service.py,query_contract.py}`, `src/generation/minimal.py`, `src/guards/output.py`, plus named new test files. |
| G6 | **UI race claims are static readings only.** `app.js:480` reads mutable `scope.source` after an `await`; the New Chat handler (`:597-607`) never touches `scope`. Neither was reproduced in a browser. | u4, u5 | Static reading in this task. | Amendment A4/A5: write a failing race test first, then fix; do not patch a timer. |
| G7 | **Duplicate-key and body-size behaviour is not established.** My probe sent `{"task": {}, "task": {"x": 1}}` and got `scope_task_invalid`, which is consistent with last-key-wins but does not prove it. A 2 MB malformed body was read fully and rejected with zero backend touches, so there is no byte bound. | u3 | `results/group3_b7u1_reproduction_probes.json`. | Amendment A3: characterise current behaviour with tests before changing it. |
| G8 | **u1 predates the validator.** It says to use the protocol schema but does not mention that an unreviewed implementation now exists, nor require that someone other than its author review the six validator additions. | u1 | `src/eval/natural_schema.py`; [pilot preparation](GROUP3_B7U1_PILOT_PREPARATION.md) section 1. | Amendment A1. |
| G9 | **Ledger format.** The protocol requires JSONL for datasets, but u5 does not say its raw/corrected ledgers must be JSONL. B7s's corrections ledger is six concatenated JSON documents in a `.json` file. | u5 | ADR section 5. | Amendment A5. |
| G10 | **No shared standing-invariants block.** Only u5 says "no commits"; only some say protected TEST 0/3, no installs or no index writes. | all | Prompt texts. | Amendment A0 below. |
| G11 | **u3's "session" is undefined for a loopback single-user profile.** Without a minimal design (for example a per-process random token delivered with the served page) an implementer may build a login system or skip the control. | u3 | Prompt text. | Owner decision 2 first; then a u3 design note before code. Not prescribed here. |
| G12 | **u2 does not carry the measured catalogue baseline** (218,166 submissions, 10,757 CIKs, 13,484 `(CIK,name)` pairs, 41 exact shared names, submission FY 2004–2025). I did not re-verify these; they are Astra's read-only measurements. | u2 | ADR section 2. | Amendment A2: re-measure and record as regression fixtures. |

## 4. Proposed amendments (text only; not applied)

**A0 — standing invariants block, for the top of every milestone prompt.**
> Before editing, record SHA-256 of every file you may touch and of the frozen artifacts (B7s/B7t manifests, ledgers and results; `.env.example`; `Progress.md`; index config). Baseline: the portable suite currently has exactly 38 failures, all in `tests/test_b7t_proposal_policy.py`; report any other failure as new, and never describe the suite as all-green while those remain. Do not commit, stage, push, reset, clean or restore. Do not install or download packages, models or data; make no paid or live-provider call; do not open protected TEST (budget 0/3); do not write the index or SQL. Use fake backends and owned loopback only. Append to `Progress.md` only if permitted, never rewriting earlier entries.

**A1 — u1.** Add: "`src/eval/natural_schema.py` and `tests/test_b7u1_natural_schema.py` exist as developer-authored, unreviewed scaffolding. A reviewer who did not write them must confirm or reject the six validator additions listed in `GROUP3_B7U1_PILOT_PREPARATION.md` section 1 before the custodian relies on the validator. Its fixtures are synthetic and never count toward the 240." Also list owner decisions 1–5 under Dependencies.

**A2 — u2.** Add: "Re-measure the catalogue baseline read-only (submissions, distinct CIKs, `(CIK,name)` pairs, exact shared names, FY range) and record it as regression fixtures before changing anything. Name the files allowed to change." 

**A3 — u3.** Add: "Decide, with the owner, whether legacy `/query` is in scope (decision 6). First write characterisation tests for current behaviour: duplicate JSON keys, oversized bodies, non-JSON media types and null/untrusted `Origin` on both modes, expecting today's results; then change behaviour. Define the loopback-profile session mechanism in a short design note before coding."

**A4 — u4.** Add: "Allow-list: `src/api/static/{app.js,index.html,styles.css}`, `src/api/{schemas.py,service.py,query_contract.py}`, `src/generation/minimal.py`, `src/guards/output.py` and new test files named in the plan. Before changing the output policy, write tests that pin the cases to *keep* (legitimate numeric exact-fact answer with accession citation, cited prose, uncited honest insufficiency as abstention) alongside those to reject (`[[ ]]`, emoji-only, punctuation-only, zero-width-only, empty). For the two UI claims in G6, add a failing race test (submit a new original question while an execute is in flight; click New Chat with a ready plan) before fixing."

**A5 — u5.** Add: "All raw and corrected ledgers are JSONL or an explicit record stream, never concatenated JSON documents. Reproduce the G6 UI claims with trusted events before relying on them."

## 5. Recommendation

Keep the six prompts as written; they are coherent with the ADR. Accept A0 as a shared preamble and A1–A5 as short addenda. G1–G3 (decisions 6–8) are the ones that can block work, because they concern what is being rolled back to and what "passing" means. Do not start u2–u6 until the owner has decided 1–5 and 7–8.
